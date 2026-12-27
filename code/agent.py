"""One mock delivery agent for every arm: same controller, ASR, rule-based reasoning, voice lines and booking log.
Clock = caller-audio time + measured detector compute. Nothing here is Fish's Thinker; it isolates the detector."""
import re, time
import numpy as np
from common import *

LINES = None
def lines():
    global LINES
    if LINES is None: LINES = {p.stem: load(p) for p in (ROOT / "audio/agent_lines").glob("*.wav")}
    return LINES

_asr = {}
def transcribe(x):
    import mlx_whisper
    t0 = time.perf_counter(); x = np.asarray(x, np.float32); k = x.tobytes()
    if k not in _asr: _asr[k] = mlx_whisper.transcribe(x, path_or_hf_repo=str(MODELS / "whisper-small-en"), language="en", temperature=0.0, condition_on_previous_text=False)["text"].strip()
    return _asr[k], time.perf_counter() - t0

def decide(text):
    """Transcript -> (agent line, slot). Earliest available slot that satisfies the request."""
    t = text.lower().replace("-", " ")
    if re.search(r"\bafter (four|4|for)\b", t): return "book5", "5 PM"
    if re.search(r"\b(six|6)\b", t): return "book6", "6 PM"
    if re.search(r"\b(five|5)\b", t): return "book5", "5 PM"
    if re.search(r"\b(move|change|reschedule)\b", t): return "incomplete", None
    return "unknown", None

def run(det, clip, closed=True):
    """closed=True: the agent reacts. closed=False: fixed playing interval, detector events only."""
    x = load(ROOT / clip["file"]); L = lines(); det.reset()
    log, said = [], [dict(line=clip["agent_line"], start=clip["agent_start_s"], end=clip["agent_end_s"], cut=None)]
    slot, bookings, draft_at, turn_t, pending = "2 PM", [], None, None, None
    live = lambda t: said[-1]["start"] <= t < (said[-1]["cut"] or said[-1]["end"])
    n, need, comp = 0, det.first, []
    def add(t, kind, **k): log.append(dict(t=round(t, 3), event=kind, **k))
    def flush(t):          # a reply that is due starts playing; the booking happens at that moment
        nonlocal pending, slot
        if pending and pending["at"] <= t:
            p, pending = pending, None
            said.append(dict(line=p["line"], start=p["at"], end=p["at"] + len(L[p["line"]]) / SR, cut=None)); add(p["at"], "agent_starts", line=p["line"])
            if p["slot"]: slot = p["slot"]; bookings.append(dict(t=round(p["at"], 3), slot=slot, heard=p["heard"])); add(p["at"], "mock_booking", slot=slot, heard=p["heard"])
    while need <= len(x):
        t_audio = need / SR; mid = (n + need) / 2 / SR; flush(mid)
        playing = bool(live(mid) or (closed and pending is not None))
        ev, dt, tr = det.feed(x[n:need], playing); comp.append(dt); t = t_audio + dt
        add(t_audio, "tick", playing=playing, compute_ms=round(dt * 1e3, 1), **tr)
        for e in ev:
            add(t, e)
            if e == "turn_start":
                turn_t = tr["start_ms"] / 1000 if tr.get("start_ms") is not None else t_audio - getattr(det, "ms", 0); draft_at = None
                if closed and t >= clip["agent_start_s"]:
                    if pending: add(t, "reply_cancelled", line=pending["line"]); pending = None
                    if live(t): said[-1]["cut"] = t; add(t, "agent_stops", line=said[-1]["line"], unsaid_s=round(said[-1]["end"] - t, 2))
            elif e == "eager": draft_at = t + DOWNSTREAM_S
            elif e == "resumed": draft_at = None
            elif e == "turn_end" and closed and turn_t is not None and turn_t >= clip["agent_start_s"] - .1:
                heard, asr_s = transcribe(x[int(max(0, turn_t - PRE_S) * SR):need]); line, sl = decide(heard)
                pending = dict(at=max(t, draft_at or t + DOWNSTREAM_S), line=line, slot=sl, heard=heard)
                add(t, "turn_committed", heard=heard, reply=line, asr_ms=round(asr_s * 1e3))
        n, need = need, need + det.tick
    flush(len(x) / SR)
    return dict(log=log, said=said, bookings=bookings, final_slot=slot, compute_ms=dict(p50=float(np.percentile(comp, 50)) * 1e3, p90=float(np.percentile(comp, 90)) * 1e3, max=max(comp) * 1e3))

def recording(clip, res):
    """Stereo evidence file: left = caller mic, right = what the agent actually played."""
    x = load(ROOT / clip["file"]); a = np.zeros_like(x)
    for s in res["said"]:
        i = int(s["start"] * SR); y = lines()[s["line"]]; m = min(len(y), len(x) - i, int(((s["cut"] or 1e9) - s["start"]) * SR)); 
        if m > 0: a[i:i + m] = y[:m]
    return np.stack([x, a], 1)

if __name__ == "__main__":      # self-check of the reasoning rules
    for t, w in {"Wait, after four.": "5 PM", "after 4?": "5 PM", "Make it six.": "6 PM", "Can you move it to": None, "Mm-hmm.": None, "Can you move it to after 4?": "5 PM"}.items(): assert decide(t)[1] == w, t
    print("ok")
