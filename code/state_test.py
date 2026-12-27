"""Same "mm-hm" clip twice: assistant marked playing (as scripted) versus idle throughout. Fish ATD, open loop."""
import json
from common import *
import detectors as D
d = D.ATD(D.atd_engine()); out = []
for c in [c for c in cases() if c["case"] == "backchannel" and c["condition"] == "quiet"]:
    x = load(ROOT / c["file"]); on, off = c["event_segments_s"][0]; r = dict(clip=c["id"], sha256=c["sha256"])
    for name in ("playing", "idle"):
        d.reset(); n, need, L = 0, d.first, []
        while need <= len(x) and need / SR < off + 3:
            mid = (n + need) / 2 / SR; pl = name == "playing" and c["agent_start_s"] <= mid < c["agent_end_s"]
            ev, _, tr = d.feed(x[n:need], pl)
            if need / SR >= on: L.append(dict(t=round(need / SR, 3), decoded=tr["decoded"], events=ev, probs=tr["probs"]))
            n, need = need, need + d.tick
        r[name] = L; r[name + "_events"] = sorted({e["decoded"] for e in L if e["decoded"] in ("taken", "backchannel", "eager", "turn_end")}); r[name + "_opens_turn"] = any("turn_start" in e["events"] for e in L)
    out.append(r); print(r["clip"], "playing:", r["playing_events"], r["playing_opens_turn"], "| idle:", r["idle_events"], r["idle_opens_turn"])
(ROOT / "evidence/playing_vs_idle.json").write_text(json.dumps(dict(note=__doc__, results=out), indent=1))
