"""Streaming detectors. feed(pcm_tick, playing) -> (events, compute_s, trace). Events: turn_start, eager, resumed, turn_end."""
import importlib.util, sys, time
import numpy as np
from common import *

class Silero:
    """Arm A. Speech presence + minimum speech + silence hangover (all fixed before the test run)."""
    first, tick, latency = 512, 512, 0.0
    def __init__(s, threshold, min_speech_s, hangover_s, min_idle_s=0.1, gap_s=0.3, probs=None):
        s.th, s.neg, s.ms, s.hang, s.idle, s.gap = threshold, max(threshold - .15, .01), min_speech_s, hangover_s, min_idle_s, min(gap_s, hangover_s)
        s.cached = probs
        if probs is None:
            from silero_vad import load_silero_vad
            s.m = load_silero_vad(onnx=True)
    def reset(s):
        if s.cached is None: s.m.reset_states()
        s.k = 0; s.speech = s.open = False; s.run = s.sil = 0.0; s.hist = []
    def prob(s, x):
        if s.cached is not None: return s.cached[s.k]
        import torch
        return float(s.m(torch.from_numpy(x), SR))
    def at_silence(s): return ["turn_end"] if s.sil - s.tick / SR >= s.hang - 1e-9 else []   # stock VADIterator counts from the end of the first silent chunk
    def feed(s, x, playing):
        t0 = time.perf_counter(); p = s.prob(x); s.hist.append(x); ev = []; d = s.tick / SR
        s.speech = p >= s.th if not s.speech else p >= s.neg
        if s.speech: s.run += d; s.sil = 0.0
        else:
            s.sil += d
            if s.sil >= s.gap and not s.open: s.run = 0.0
        if not s.open and s.speech and s.run >= (s.ms if playing else min(s.idle, s.ms)): s.open = True; ev.append("turn_start")
        elif s.open and not s.speech:
            ev += s.at_silence()
            if "turn_end" in ev: s.open = False; s.run = 0.0
        s.k += 1
        return ev, time.perf_counter() - t0, dict(p=round(p, 4))

class SmartTurn(Silero):
    """Arm C. Same tuned Silero gate; Smart Turn v3.2 decides at each pause (Pipecat: 0.2 s pause, 3 s fallback)."""
    def __init__(s, threshold, min_speech_s, gap_s):
        super().__init__(threshold, min_speech_s, 3.0, gap_s=gap_s)
        import onnxruntime as ort; from transformers import WhisperFeatureExtractor
        o = ort.SessionOptions(); o.inter_op_num_threads = 1
        s.sess = ort.InferenceSession(str(MODELS / "smart-turn/smart-turn-v3.2-cpu.onnx"), o); s.fe = WhisperFeatureExtractor(chunk_length=8)
    def reset(s): super().reset(); s.asked = False; s.t_open = 0; s.st = []
    def feed(s, x, playing):
        was = s.open; r = super().feed(x, playing)
        if s.open and not was: s.t_open = s.k
        if s.speech: s.asked = False
        if s.st and s.st[-1][0] == s.k: r[2]["smart_turn"] = s.st[-1][1]
        return r
    def at_silence(s):
        if s.sil >= 3.0: return ["turn_end"]
        if s.sil < 0.2 or s.asked: return []
        s.asked = True
        a = np.concatenate(s.hist)[max(0, int((s.t_open * 512) - (PRE_S + s.ms) * SR)):][-8 * SR:]
        a = np.pad(a, (8 * SR - len(a), 0))     # official usage: zeros first, speech ends the window
        f = s.fe(a, sampling_rate=SR, return_tensors="np", padding="max_length", max_length=8 * SR, truncation=True, do_normalize=True).input_features.astype(np.float32)
        p = float(s.sess.run(None, {"input_features": f})[0].reshape(-1)[0]); s.st.append((s.k + 1, round(p, 4)))
        return ["turn_end"] if p > .5 else []

def atd_engine(device="mps"):
    """Official engine. One change: bf16 on MPS as well as CUDA (stock code would load 19 GB of float32)."""
    d = MODELS / "atd"; sys.path.insert(0, str(d)); src = (d / "streaming_engine.py").read_text()
    a = 'torch.bfloat16 if self.device.type == "cuda" else torch.float32'; assert src.count(a) == 1
    src = src.replace(a, 'torch.bfloat16 if self.device.type in ("cuda", "mps") else torch.float32')
    spec = importlib.util.spec_from_loader("atd_engine_mps", loader=None); m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m
    exec(compile(src, "streaming_engine_mps.py", "exec"), m.__dict__)
    e = m.AtdStreamingEngine(d, device=device, preroll_chunks=4); e.warmup(); return e

class ATD:
    """Arm B. Official engine + decode chain + Fish's released event mapper (realtime/atd_server/events.py)."""
    first, tick, latency = 5360, 5120, 0.0
    def __init__(s, engine):
        s.e = engine; sp = importlib.util.spec_from_file_location("fish_events", SRC / "fish-realtime/realtime/atd_server/events.py")
        s.mod = importlib.util.module_from_spec(sp); sp.loader.exec_module(s.mod)
    def reset(s): s.e.reset(); s.t = s.mod.TurnEvents()
    def feed(s, x, playing):
        t0 = time.perf_counter(); r = s.e.step(x, playing=bool(playing)); dt = time.perf_counter() - t0
        ev = s.t.step(r.chunk, s.mod.SHORT[r.decoded_token], r.state_machine_rule, bool(playing))
        return [e["type"] for e in ev], dt, dict(raw=s.mod.SHORT[r.raw_token], agg=s.mod.SHORT[r.aggregated_token], decoded=s.mod.SHORT[r.decoded_token],
            rule=r.state_machine_rule, probs=[round(p, 4) for p in r.probs], step_ms=r.step_ms, start_ms=next((e["start_ms"] for e in ev if e["type"] == "turn_start"), None))
