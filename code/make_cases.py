"""make_cases.py            -> test, calibration and extra clips
   make_cases.py confirm    -> the 45 fresh clips of the frozen second test
Everything is synthetic speech. Detectors are never consulted here."""
import json, re, sys
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
from kokoro_onnx import Kokoro
from common import *
import agent as mock

CALLER_DB, NEAR_DB, FLOOR_DB, SNR_DB, AGENT_DB = -23, -35, -65, 10, -20
LINES = {
 "offer": "Sure, I can help with that. Your delivery is currently booked for two PM today. I can see two later openings this afternoon. The first one is at five PM, and the second one is at six PM. Which of those would work better for you?",
 "ask": "Sure. What time would you like instead?",
 "book5": "Done. I've moved your delivery to five PM.",
 "book6": "Done. I've moved your delivery to six PM.",
 "incomplete": "Sure. What time would you like?",
 "unknown": "Sorry, I didn't catch that."}
OPENER = "Hi, I need to reschedule my delivery."
MMHM = "ACK"                  # Kokoro cannot say "mm-hm"; see ack_pick.py (Chatterbox Turbo in the same voice)
AFTER = "Wait, after four."
SPK = {"test": ["af_heart", "am_michael", "bf_emma", "bm_george", "am_puck"],
       "calib": ["af_bella", "am_fenrir", "bf_isabella", "bm_lewis"],
       "confirm": ["af_nova", "am_echo", "bf_lily", "am_onyx", "af_aoede"]}   # bf_lily replaced bf_alice, whose pause clip failed the transcription gate, before any detector ran
NEAR = {"test": ["am_liam", "af_sarah", "bm_fable", "af_jessica", "am_eric"],
        "calib": ["am_adam", "af_sky", "bm_daniel", "af_alloy"],
        "confirm": ["am_santa", "af_river", "am_adam", "bf_alice", "af_nicole"]}   # am_adam was a calibration bystander: only 9 unused voices were left
OFFSET = {"test": [2.0, 2.7, 3.3, 4.1, 5.0], "calib": [2.3, 3.0, 3.8, 4.6]}
PAUSE = {"test": [0.7, 1.0, 1.3, 1.6, 1.9], "calib": [0.8, 1.1, 1.5, 1.8]}
_r = np.random.default_rng(20261227)      # second test: drawn once from the first test's ranges, not chosen
OFFSET["confirm"], PAUSE["confirm"] = [round(float(t), 2) for t in _r.uniform(2, 5, 5)], [round(float(t), 2) for t in _r.uniform(.7, 1.9, 5)]
TXT = {"test": dict(back=MMHM, fix=AFTER, near="Make it six.", split=(r"can you move it to", r"after (four|4)"), ctl="Can you move it to after four?"),
       "calib": dict(back=MMHM, fix="No, before noon.", near="Try the blue one.", split=(r"could you change it to", r"thursday morning"), ctl="Could you change it to Thursday morning?")}
TXT["confirm"] = TXT["test"]
tts = Kokoro(str(MODELS / "kokoro-v1.0.onnx"), str(MODELS / "voices-v1.0.bin"))
_memo = {}

def say(text, voice, lang=None, speed=1.0):
    key = (text, voice, speed, lang)
    if text == MMHM: return load(ROOT / f"audio/source/ack_{voice}.wav")
    if key not in _memo:
        x, sr = tts.create(text, voice=voice, speed=speed,
                           lang=lang or ("en-gb" if voice[0] == "b" else "en-us"))
        x = resample_poly(x, 2, 3).astype(np.float32); assert sr == 24000
        on = np.where(np.abs(x) > 0.02 * np.abs(x).max())[0]
        _memo[key] = x[on[0]:on[-1] + 1]
    return _memo[key].copy()

HEAR = {AFTER: r"wait after (four|4)", "Make it six.": r"make it (six|6)", "No, before noon.": r"(no|know) before noon", "Try the blue one.": r"try the blue one"}
GATE = {}
def hear(x): z = np.zeros(8000, "f"); return re.sub(r"[^a-z0-9 ]", "", mock.transcribe(np.r_[z, level(x, -26), z])[0].lower()).strip()
def clear(text, voice):
    """Intelligibility gate on the dry phrase: first speaking rate whose blind transcript has the intended words."""
    for lang, sp in [(l, k) for l in (None, "en-us") for k in (1.0, .95, 1.05, .9, 1.1, .85)]:
        x = say(text, voice, lang, sp); h = hear(x)
        if re.fullmatch(HEAR[text], h): GATE[f"{voice}: {text}"] = dict(speed=sp, phonemes=lang or "voice default", heard=h); return x
    raise SystemExit(f"no intelligible take: {voice} {text!r} last heard {h!r}")
def halves(full, first, second, voice):
    """One fluent sentence cut after its 'to', so the first half keeps mid-sentence intonation."""
    import mlx_whisper; z = np.zeros(8000, "f")
    for sp in (1.0, .95, 1.05, .9):
        x = say(full, voice, speed=sp)
        w = [k for g in mlx_whisper.transcribe(np.r_[z, level(x, -26), z], path_or_hf_repo=str(MODELS / "whisper-small-en"), language="en", word_timestamps=True, temperature=0.0)["segments"] for k in g["words"]]
        t = next(k["end"] for k in w if k["word"].strip().lower() == "to") - .5
        for d in (0, .02, -.02, .04, -.04, .06, -.06, .08):
            i = int((t + d) * SR); a, b = x[:i].copy(), x[i:].copy(); f = np.linspace(0, 1, 160, dtype="f"); a[-160:] *= f[::-1]; b[:160] *= f
            if re.fullmatch(first, hear(a)) and re.fullmatch(second, hear(b)): GATE[f"{voice}: {full}"] = dict(speed=sp, cut_s=round(t + d, 3), heard=[hear(a), hear(b)]); return level(a, CALLER_DB), level(b, CALLER_DB)
    raise SystemExit(f"no clean split: {voice}")

def active_db(x):
    f = x[:len(x) // 320 * 320].reshape(-1, 320); e = 10 * np.log10((f ** 2).mean(1) + 1e-12)
    return 10 * np.log10(np.mean(10 ** (e[e > e.max() - 30] / 10)))
def level(x, db): return x * 10 ** ((db - active_db(x)) / 20)
def distant(x, rng):       # low-pass + synthetic room tail: a distance cue that must survive
    x = sosfilt(butter(4, 3800, fs=SR, output="sos"), x)
    n = int(.45 * SR); ir = rng.normal(size=n) * np.exp(-6.9 * np.arange(n) / n); ir *= .8 / np.sqrt((ir ** 2).sum()); ir[0] += 1
    return fftconvolve(x, ir).astype(np.float32)
def pink(n, rng):
    s = np.fft.rfft(rng.normal(size=n)); f = np.fft.rfftfreq(n, 1 / SR); s[1:] /= np.sqrt(f[1:]); s[f < 40] = 0
    x = np.fft.irfft(s, n); return (x / x.std()).astype(np.float32)

def clip(split, cid, case, voice, seed, noisy, line, parts, variant, near=False, event_db=None):
    """parts: [(audio, start relative to anchor)]; anchor = agent line start (overlap) or line end + 0.7 s."""
    rng = np.random.default_rng(seed); event_db = event_db or (NEAR_DB if near else CALLER_DB)
    op, ag = level(say(OPENER, voice), CALLER_DB), agent[line]
    t_op = .6; t_line = round(t_op + len(op) / SR + 1.6, 3); t_line_end = t_line + len(ag) / SR
    anchor = t_line if line == "offer" else t_line_end + .7
    ev = [(x, anchor + t) for x, t in parts]
    end = max(t_line_end, max(t + len(x) / SR for x, t in ev)) + 6
    y = np.zeros(int(end * SR), np.float32)
    for x, t in [(op, t_op)] + ev: i = int(t * SR); y[i:i + len(x)] += x
    noise_db = CALLER_DB - SNR_DB if noisy else FLOOR_DB
    y = y + pink(len(y), rng) * 10 ** (noise_db / 20)
    assert np.abs(y).max() < .99
    d = ROOT / "audio" / ("clips" if split == "test" else split); d.mkdir(parents=True, exist_ok=True)
    p = d / f"{cid}.wav"; sf.write(p, y, SR, subtype="PCM_16")
    return dict(id=cid, case=case, condition="noise" if noisy else "quiet", variant=variant, file=str(p.relative_to(ROOT)), sha256=sha(p),
        duration_s=round(len(y) / SR, 3), caller_voice=voice, seed=seed, snr_db=SNR_DB if noisy else None, noise_dbfs=noise_db,
        caller_dbfs=CALLER_DB, event_dbfs=event_db, channel="mono 16 kHz caller microphone" + (", nearby voice mixed in" if near else ""),
        event_snr_db=round(event_db - noise_db, 1), agent_line=line, agent_start_s=t_line, agent_end_s=round(t_line_end, 3),
        event_segments_s=[[round(t, 3), round(t + len(x) / SR, 3)] for x, t in ev], overlap=line == "offer")

def build(split):
    out, T = [], TXT[split]
    for i, v in enumerate(SPK[split]):
        c = lambda t: level(say(t, v), CALLER_DB); off, pz = OFFSET[split][i], PAUSE[split][i]
        nr = np.random.default_rng((900 if split != "confirm" else 700) + i); nx = level(distant(clear(T["near"], NEAR[split][i]), nr), NEAR_DB)
        p1, p2 = halves(T["ctl"], *T["split"], v); fix = level(clear(T["fix"], v), CALLER_DB)
        for noisy in (0, 1):
            q = "noise" if noisy else "quiet"; s = dict(test=1000, calib=5000, confirm=7000)[split] + 10 * i + noisy; pre = "c_" * (split == "confirm")
            mk = lambda case, line, parts, **k: out.append(clip(split, f"{pre}{case}_{q}_{i+1}", case, v, s, noisy, line, parts, i + 1, **k))
            mk("backchannel", "offer", [(c(T["back"]), off)])
            mk("correction", "offer", [(fix, off)])
            mk("nearby", "offer", [(nx, off)], near=True); out[-1]["nearby_voice"] = NEAR[split][i]; g = out[-1]["event_segments_s"][0]; out[-1]["dry_speech_end_s"] = round(g[1] - .45, 3)   # event_segments include the 0.45 s room tail
            mk("pause", "ask", [(p1, 0), (p2, len(p1) / SR + pz)]); out[-1]["pause_s"] = pz
            if not noisy or split == "calib": mk("control", "ask", [(c(T["ctl"]), 0)])
    return out

def exploratory():
    out = []
    for i, v in enumerate(["af_heart", "am_michael"]):
        c = lambda t, db=CALLER_DB: level(say(t, v), db); s = 9000 + i
        mk = lambda name, line, parts, **k: out.append(clip("exploratory", f"x_{name}_{i+1}", name, v, s, 0, line, parts, i + 1, **k))
        mk("yes_answer", "ask", [(c("Yes."), 0)])
        mk("five_instead", "offer", [(c("Five instead."), 3.0)])
        mk("soft_correction", "offer", [(level(clear(AFTER, v), -35), 3.0)], event_db=-35)
        p1, p2 = halves(TXT["test"]["ctl"], *TXT["test"]["split"], v); mk("long_pause", "ask", [(p1, 0), (p2, len(p1) / SR + 3.0)])
        h = level(say("चार बजे के बाद कर दो।", ["hf_alpha", "hm_omega"][i], "hi"), CALLER_DB); mk("hinglish", "ask", [(h, 0)])
    return out

agent = {k: level(say(t, "af_kore"), AGENT_DB) for k, t in LINES.items()}
(ROOT / "audio/agent_lines").mkdir(parents=True, exist_ok=True)
for k, x in agent.items(): sf.write(ROOT / f"audio/agent_lines/{k}.wav", x, SR)
CONFIRM = sys.argv[1:] == ["confirm"]
for split, fn in ((("confirm", lambda: build("confirm")),) if CONFIRM else (("test", lambda: build("test")), ("calib", lambda: build("calib")), ("exploratory", exploratory))):
    cl = fn(); p = ROOT / ("cases.json" if split == "test" else f"config/cases_{split}.json")
    p.write_text(json.dumps(dict(split=split, scenario=dict(initial_booking="2 PM", available=["5 PM", "6 PM"], rule="earliest available slot satisfying the request", correct_for_after_four="5 PM"),
        speech="synthetic: Kokoro-82M v1.0; mm-hm/uh-huh by Chatterbox Turbo cloned from the same Kokoro voice", agent_lines=LINES, clips=cl), indent=1, ensure_ascii=False))
    print(split, len(cl), {c["case"]: sum(d["case"] == c["case"] for d in cl) for c in cl}, "max s", max(c["duration_s"] for c in cl))
(ROOT / f"config/speech_gate{'_confirm' if CONFIRM else ''}.json").write_text(json.dumps(GATE, indent=1)); print(len(GATE), "phrases passed the intelligibility gate")
