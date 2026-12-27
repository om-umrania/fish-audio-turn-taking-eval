"""Tune Silero on the calibration set only, then freeze. Objective: most correct detector actions; tie -> least delay."""
import itertools, json, sys
from multiprocessing import Pool
import numpy as np
from common import *
from detectors import Silero
import agent

def judge(clip, log):
    """Detector-only verdict (no ASR, no booking): same rule for calibration and the open-loop test."""
    ev = [(e["t"], e["event"]) for e in log if e["event"] in ("turn_start", "turn_end")]; s = clip["event_segments_s"]; on, off = s[0][0], s[-1][1]
    if clip["overlap"]:
        hit = [t for t, e in ev if e == "turn_start" and clip["agent_start_s"] <= t < clip["agent_end_s"]]
        spurious = [t for t in hit if t < on]; cut = next((t for t in hit if t >= on), None)
        ok = (cut is not None and not spurious) if clip["case"] in ("correction", "five_instead", "soft_correction") else not hit
        return dict(ok=ok, cut_s=cut, delay_s=None if cut is None else round(cut - on, 3))
    ends = [t for t, e in ev if e == "turn_end" and t >= on]; early = [t for t in ends if t < off]; done = next((t for t in ends if t >= off), None)
    return dict(ok=not early and done is not None, premature_s=early[0] if early else None, delay_s=None if done is None else round(done - off, 3))

def probs(clip):
    d = Silero(.5, .1, .5); d.reset(); x = load(ROOT / clip["file"]); return [d.prob(x[i:i + 512]) for i in range(0, len(x) - 511, 512)]
C = cases("calib"); P = None
def init(p): global P; P = p
def one(g):
    r = [judge(c, agent.run(Silero(*g[:3], gap_s=g[3], probs=P[i]), c, closed=False)["log"]) for i, c in enumerate(C)]
    lat = lambda ov: float(np.mean([a["delay_s"] for a, c in zip(r, C) if a["ok"] and a["delay_s"] is not None and c["overlap"] == ov] or [9]))
    return g, sum(a["ok"] for a in r), lat(True), lat(False), {k: sum(a["ok"] for a, c in zip(r, C) if c["case"] == k) for k in dict.fromkeys(c["case"] for c in C)}

if __name__ == "__main__":
    p = [probs(c) for c in C]; grid = list(itertools.product([.3, .5, .6, .7, .8, .9], [.1, .2, .3, .4, .5, .6, .7, .8, .9], [.3, .5, .7, .9, 1.1, 1.3, 1.5, 1.7, 1.9, 2.1, 2.3], [.1, .2, .3]))
    with Pool(8, init, (p,)) as pool: R = pool.map(one, grid, chunksize=8)
    R.sort(key=lambda r: (-r[1], r[2] + r[3])); b = R[0]
    show = lambda r: dict(threshold=r[0][0], min_speech_s=r[0][1], hangover_s=r[0][2], gap_s=r[0][3], correct=r[1], of=len(C), mean_barge_delay_s=round(r[2], 3), mean_commit_delay_s=round(r[3], 3), per_case=r[4])
    out = dict(calibration_clips=len(C), grid=len(grid), objective="max correct actions, then least mean delay", silero_tuned=show(b), top5=[show(r) for r in R[:5]],
        silero_default=dict(threshold=.5, min_speech_s=0.0, hangover_s=.1, source="silero-vad 6.3 VADIterator defaults: threshold 0.5, min_silence_duration_ms 100, no minimum speech"),
        smart_turn=dict(model="pipecat-ai/smart-turn-v3 smart-turn-v3.2-cpu.onnx", revision="f766f81d3cfdf7737ac64aad813d91bbfd56bf93", complete_if_above=.5, pause_s=.2, fallback_s=3.0, gate="silero_tuned threshold and min speech"),
        atd=dict(model="fishaudio/realtime1-mini-atd", revision="b7cab5a63786c04922603a924af77d9888cb0bed", code="fishaudio/fish-realtime@1fc6fb57a3d67ac55423e769ca99df3e19705880", decode="official defaults, untouched", preroll_chunks=4),
        downstream_s=DOWNSTREAM_S)
    (ROOT / "config/frozen.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out["top5"], indent=0)[:1500])
