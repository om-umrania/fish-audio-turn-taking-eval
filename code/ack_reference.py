
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
t=Kokoro(str(__import__("common").WORK)+"/models/kokoro-v1.0.onnx",str(__import__("common").WORK)+"/models/voices-v1.0.bin")
for v in __import__("sys").argv[1:] or "af_heart am_michael bf_emma bm_george am_puck af_bella am_fenrir bf_isabella bm_lewis".split():
    x,sr=t.create("Yeah, I was hoping to talk about the delivery that is coming this week. The driver called me earlier, and honestly I am not sure anyone will be home to open the door for him.",voice=v,lang="en-gb" if v[0]=="b" else "en-us"); sf.write(f"mm/ref_{v}.wav",x,sr)
