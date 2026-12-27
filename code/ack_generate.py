import mlx.core as mx, numpy as np, soundfile as sf, time
from mlx_audio.tts.utils import load_model
m=load_model(__import__("os").environ["TT_WORK"]+"/models/chatterbox")
for v,t in [(v,"Mm-hmm.") for v in __import__("sys").argv[1:]] or [(v,"Mm-hmm.") for v in "af_heart am_michael bf_emma bm_george am_puck".split()]+[(v,"Uh-huh.") for v in "af_bella am_fenrir bf_isabella bm_lewis".split()]:
    for s in range(8):
        mx.random.seed(s); a=[np.array(r.audio) for r in m.generate(t,ref_audio=f"mm/ref_{v}.wav",max_tokens=80)]
        sf.write(f"mm/{v}_{s}.wav",np.concatenate(a),24000)
