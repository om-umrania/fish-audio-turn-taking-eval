"""Same test as state_test.py for tuned Silero: the frozen setting needs 0.7 s of speech while the agent plays and 0.1 s while it is silent."""
import json
from common import *
import run
d = run.make("silero_tuned"); out = []
for c in [c for c in cases() if c["case"] == "backchannel" and c["condition"] == "quiet"]:
    x = load(ROOT / c["file"]); on, off = c["event_segments_s"][0]; r = dict(clip=c["id"])
    for name in ("playing", "idle"):
        d.reset(); hit = False
        for i in range(0, int((off + 3) * SR), 512):
            t = (i + 256) / SR; ev, _, _ = d.feed(x[i:i + 512], name == "playing" and c["agent_start_s"] <= t < c["agent_end_s"]); hit |= t >= on and "turn_start" in ev
        r[name + "_opens_turn"] = hit
    out.append(r)
(ROOT / "evidence/playing_vs_idle_silero.json").write_text(json.dumps(dict(note=__doc__, results=out), indent=1)); print(out)
