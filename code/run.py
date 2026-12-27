"""run.py ARM SPLIT MODE   ARM: silero_default silero_tuned smart_turn atd | MODE: open closed fixed
   fixed = closed, but every block costs 142 ms (the first test's median), so load on the machine cannot change the result"""
import json, sys, time
import soundfile as sf
from common import *
import agent, detectors as D
F = json.loads((ROOT / "config/frozen.json").read_text())
def make(arm):
    t, d = F["silero_tuned"], F["silero_default"]
    if arm == "silero_tuned": return D.Silero(t["threshold"], t["min_speech_s"], t["hangover_s"], gap_s=t["gap_s"])
    if arm == "silero_default": return D.Silero(d["threshold"], d["min_speech_s"], d["hangover_s"])
    if arm == "smart_turn": return D.SmartTurn(t["threshold"], t["min_speech_s"], t["gap_s"])
    return D.ATD(D.atd_engine())
_d = {}
def main(arm, split, mode):
    det = _d.setdefault(arm, None) or _d.update({arm: make(arm)}) or _d[arm]; d = ROOT / "logs" / mode / arm; d.mkdir(parents=True, exist_ok=True); t0 = time.time()
    if mode == "fixed": feed = det.feed; det.feed = lambda x, playing: (lambda ev, _, tr: (ev, .142, tr))(*feed(x, playing))
    for c in cases(split):
        assert sha(ROOT / c["file"]) == c["sha256"], c["id"]
        if arm == "smart_turn" and c["overlap"]: r = dict(na="Smart Turn judges completion at a pause; it does not classify overlap")
        else:
            try: r = agent.run(det, c, closed=mode != "open")
            except Exception as e: r = dict(failed=f"{type(e).__name__}: {e}")
        r = dict(clip=c["id"], arm=arm, mode=mode, sha256=c["sha256"], **r)
        (d / f"{c['id']}.json").write_text(json.dumps(r, ensure_ascii=False))
        if mode != "open" and "log" in r:
            p = ROOT / "audio/calls" / (arm if mode == "closed" else f"{arm}_fixed"); p.mkdir(parents=True, exist_ok=True); sf.write(p / f"{c['id']}.flac", agent.recording(c, r), SR)
    print(arm, split, mode, f"{time.time() - t0:.0f}s")
if __name__ == "__main__":
    for split in sys.argv[2].split(","):
        main(sys.argv[1], split, sys.argv[3])
