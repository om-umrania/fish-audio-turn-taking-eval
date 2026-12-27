"""Choose each caller's acknowledgment by blind transcription, never by detector output.
Rule: transcript is exactly mm-hmm / uh-huh; then length closest to 0.7 s."""
import json, re, sys
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
from common import *
import agent
out = {}
for v in sys.argv[1:] or "af_heart am_michael bf_emma bm_george am_puck af_bella am_fenrir bf_isabella bm_lewis".split():
    c = []
    for s in range(8):
        x, _ = sf.read(WORK / f"mm/{v}_{s}.wav", dtype="float32"); x = resample_poly(x, 2, 3).astype("f")
        on = np.where(np.abs(x) > .02 * np.abs(x).max())[0]; x = x[on[0]:on[-1] + 1]; y = x * .075 / np.sqrt((x ** 2).mean())
        t = agent.transcribe(np.r_[np.zeros(8000, "f"), y, np.zeros(8000, "f")])[0]
        c.append((s, t, round(len(x) / SR, 3), x))
    ok = [k for k in c if re.fullmatch(r"(mm ?hmm|mhm|uh ?huh)", re.sub(r"[^a-z ]", "", t := k[1].lower().replace("-", " ")).strip())]
    b = min(ok, key=lambda k: abs(k[2] - .7)); sf.write(ROOT / f"audio/source/ack_{v}.wav", b[3], SR)
    out[v] = dict(seed=b[0], transcript=b[1], seconds=b[2], candidates=[k[:3] for k in c])
(ROOT / f"config/acknowledgments{'_confirm' if sys.argv[1:] else ''}.json").write_text(json.dumps(dict(model="mlx-community/chatterbox-turbo-4bit@c63817725071d7b5269c7b558772d6e8cbf59cec", rule=__doc__, picked=out), indent=1))
print({v: (o["seed"], o["transcript"], o["seconds"]) for v, o in out.items()})
