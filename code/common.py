"""Shared paths, constants and audio helpers. Every arm imports the same values."""
import hashlib, json, os
from pathlib import Path
import numpy as np, soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
WORK = Path(os.environ.get("TT_WORK", ROOT / ".work"))
MODELS, SRC = WORK / "models", WORK / "src"
SR = 16000
DOWNSTREAM_S = 0.30      # same fixed ASR + reasoning + first-audio budget for every arm
PRE_S = 0.5              # audio kept from before a detected turn start

def load(path):
    x, sr = sf.read(str(path), dtype="float32")
    assert sr == SR, (path, sr)
    return x

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def dbfs(x): return 20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-12)
def cases(split="test"): return json.loads((ROOT / ("cases.json" if split == "test" else f"config/cases_{split}.json")).read_text())["clips"]
