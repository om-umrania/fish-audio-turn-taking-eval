"""Writes summary.md and the dashboard text. Scored results come from the logs through score.py and confirm.py; the Silero grid, parity, "mm-hm" and tuning results are read from saved files; prices are typed in from research/."""
import json
import numpy as np
from common import *
A = {"silero_default": "Silero, stock settings", "silero_tuned": "Silero, tuned", "smart_turn": "Smart Turn v3.2", "atd": "Fish ATD"}
J = lambda p: json.loads((ROOT / p).read_text())
s1 = lambda ms: "n/a" if ms is None else f"{ms / 1000:.2f} s"

def trade(rows, res):
    """Reply wait vs paused requests handled. Silero: best setting per hangover, chosen on the test clips, so it sees the answers."""
    o = J("evidence/silero_oracle.json")["best_per_hangover"]; out = []
    for h, v in o.items(): out.append(dict(k="s", name=f"Silero waiting {float(h):.1f} s of silence", x=round(v["commit_delay_s"] + DOWNSTREAM_S, 2), x0=v["commit_delay_s"], y=v["per_case"]["pause"]))
    out[-2] |= dict(label="Silero: longer wait, fewer mistakes", dy=-18, a="end", dx=30)
    for a, k in (("smart_turn", "t"), ("atd", "f")):
        R = [r for r in rows if r["arm"] == a and r["case"] in ("pause", "control") and r["first_time_pass"]]; y = sum(r["case"] == "pause" for r in R)
        out.append(dict(k=k, name=A[a], label=A[a], x=round(float(np.mean([r["reply_onset_ms"] for r in R])) / 1000, 2), y=y, dy=-18))
    out.append(dict(k="f0", name="Fish ATD without its head start", label="without head start", x=round(out[-1]["x"] + DOWNSTREAM_S, 2), y=out[-1]["y"], dy=28, dx=20))
    return out

def facts(rows, res):
    import score
    T = res["table"]; t = trade(rows, res); f = next(p for p in t if p["k"] == "f"); si = [p for p in t if p["k"] == "s"]
    nohead = f["x"] + DOWNSTREAM_S; near = lambda x: next(p for p in si if p["x"] >= x)
    g = lambda a, k, q="all": T[f"{a}/{q}"][k]
    tp = sum(any(e["event"] == "tick" and e["decoded"] == "third_party" for e in J(f"logs/open/atd/{c['id']}.json")["log"]) for c in cases() if c["case"] == "nearby")
    eager = {n: sum(any(e["event"] == "tick" and e[n] == "eager" and e["t"] >= c["event_segments_s"][0][1] for e in J(f"logs/open/atd/{c['id']}.json")["log"]) for c in cases() if c["case"] == "correction") for n in ("raw", "decoded")}
    lp = [any(e["event"] == "tick" and e["raw"] == "turn_end" and c["event_segments_s"][0][1] <= e["t"] < c["event_segments_s"][1][0] for e in J(f"logs/closed/atd/{c['id']}.json")["log"]) for c in cases("exploratory") if c["case"] == "long_pause"]
    return dict(eager=eager, near3=next(p for p in si if p["x0"] >= f["x"]), C=J("confirm.json"), old={a: score.frac([score.row(c, J(f"evidence/superseded_v1/{a}/{c['id']}.json")) for c in cases()], "first_time_pass") for a in ("silero_tuned", "smart_turn")}, lp=f"{sum(lp)}/{len(lp)}", T=T, g=g, fish=f, near=near(f["x"]), near2=near(nohead), nohead=round(nohead, 2), D=res["delays_ms"], S=res["atd_steps"], ab=res["ablation_open_loop"], ps=J("evidence/playing_vs_idle.json")["results"], psi=J("evidence/playing_vs_idle_silero.json")["results"], tp=tp, par=J("evidence/atd_parity.json"), orc=J("evidence/silero_oracle.json")["best"], fz=J("config/frozen.json"), v1=J("evidence/frozen_v1_superseded.json"))

def summary(rows, res):
    F = facts(rows, res); g, D, S, ab, ps = F["g"], F["D"], F["S"], F["ab"], F["ps"]; med = lambda a, k, q="all": s1(g(a, k, q)["median"]); p90 = lambda a, k: s1(g(a, k)["p90"])
    tab = lambda keys, q: "\n".join("| " + lab + " | " + " | ".join(str(g(a, k, q)) for a in A) + " |" for lab, k in keys)
    head = "| | " + " | ".join(A.values()) + " |\n|---|" + "---:|" * 4
    K = [("“Mm-hm”: agent keeps talking", "pass_backchannel"), ("“Wait, after four”: stops, books 5 PM once", "pass_correction"), ("Nearby “make it six”: ignored", "pass_nearby"), ("Paused request: waits, books 5 PM once", "pass_pause"), ("Uninterrupted request (quiet only)", "pass_control"), ("**All clips, right first time**", "pass_total")]
    M = [("Agent cut off by “mm-hm”", "unnecessary_cuts_on_mmhm"), ("Agent cut off by the nearby voice", "cuts_by_nearby_voice"), ("Booking changed by the nearby voice", "background_slot_changes"), ("Replied inside the pause", "premature_replies"), ("Final booking correct", "final_slot_correct"), ("**Correct booking, but the call went wrong**", "correct_slot_but_friction")]
    LK = [("Stops talking after a correction", "cut_latency_ms"), ("Replies after a correction", "reply_onset_ms_after_correction"), ("Replies after a clear request", "reply_onset_ms_control"), ("Replies after a paused request", "reply_onset_ms_pause")]
    cell = lambda a, k: "n/a" if not g(a, k)["n"] else f"{med(a, k)} / {p90(a, k)} (n={g(a, k)['n']})"
    fails = "\n".join(f"| {r['clip']} | {A[r['arm']]} | {r['cause']} | {(r['heard'] or '(nothing)').replace(' | ', ' / ')} |" for r in rows if r["status"] == "ok" and not r["first_time_pass"] and r["arm"] in ("silero_tuned", "smart_turn", "atd"))
    X = res["exploratory"]; names = {"x_yes_answer": "“Yes” after the agent's question", "x_five_instead": "“Five instead”", "x_soft_correction": "Quiet “wait, after four” (−35 dBFS)", "x_long_pause": "3 s pause mid-sentence", "x_hinglish": "Casual Hindi request"}
    def xc(a, k):
        r = [X[a][f"{k}_{i}"] for i in (1, 2)]
        if r[0]["detector_ok"] is None: return "N/A"
        n = f"{sum(q['detector_ok'] for q in r)}/2"; return n + (f", booked {sum(q['final_slot'] == '5 PM' for q in r)}/2" if k == "x_hinglish" else "")
    ex = "\n".join(f"| {n} | " + " | ".join(xc(a, k) for a in A) + " |" for k, n in names.items())
    C2 = F["C"]; X2 = C2["fish_fixed_time"]; c = lambda a, k: C2["table"][f"{a}/all"][k]; cm = lambda a, k: c(a, k)["median"]; dis = C2["fish_runs_disagree_on"]
    import confirm; fails2 = "\n".join(f"| {r['clip']} | {A[r['arm']]} | {r['cause']} | {(r['heard'] or '(nothing)').replace(' | ', ' / ')} |" for r in confirm.build()[0] if r["arm"] in ("silero_tuned", "atd") and r["status"] == "ok" and not r["first_time_pass"])
    agree = "Both runs passed and failed the same clips." if not dis else f"The two runs disagreed on {len(dis)} of 45 clips ({', '.join(dis)})."
    st, sd = D["silero_tuned"], D["atd"]; f = F["fish"]; pc = F["par"]["runs"]; tn = F["fz"]["silero_tuned"]
    return f"""# Does a correct booking hide a bad call? Fish Audio's open turn detector against simple baselines

Run on 27 December 2026 on one MacBook Pro (M4 Pro, 24 GB), with synthetic delivery-rescheduling calls. Two tests of 45 clips, the same files for every system. Small samples: these are counts, not proof that one system is better.

## Answer

1. **Yes, a correct booking hides bad calls.** With stock Silero settings the booking ended up right in {g('silero_default', 'final_slot_correct')} calls in the first test and {c('silero_default', 'final_slot_correct')} in the second. Only {g('silero_default', 'pass_total')} and {c('silero_default', 'pass_total')} went right first time. In the rest, the agent stopped for a “mm-hm” or a nearby voice, or answered inside a pause.
2. **Fish and a tuned simple detector were level on accuracy.** On fresh clips with every setting locked beforehand, Fish ATD got {c('atd', 'pass_total')} and tuned Silero {c('silero_tuned', 'pass_total')}. In the first test it was {g('atd', 'pass_total')} and {g('silero_tuned', 'pass_total')}. The order flipped, and one or two clips is not a real difference.
3. **Fish replied about a second sooner.** Its reply began a median {s1(X2['reply_onset_ms_all']['median'])} after the caller's last sound in the second test, against {s1(cm('silero_tuned', 'reply_onset_ms_all'))} for tuned Silero (first test: {med('atd', 'reply_onset_ms_all')} and {med('silero_tuned', 'reply_onset_ms_all')}). Tuned Silero avoids answering inside a pause only by always waiting {tn['hangover_s']} s.
4. **Fish went quiet later when corrected.** In the second test it took {s1(X2['cut_latency_ms']['median'])} against {s1(cm('silero_tuned', 'cut_latency_ms'))} for tuned Silero (first test: {med('atd', 'cut_latency_ms')} and {med('silero_tuned', 'cut_latency_ms')}). About {S['median_ms'] / 1000:.2f} s of Fish's time is this Mac's compute.

## Product decision

**Tune the simple detector now. Then trial Fish ATD to cut the wait before each reply.** A stricter speech threshold ({tn['threshold']}) and at least {tn['min_speech_s']} s of speech before stopping took stock Silero from {g('silero_default', 'pass_total')} to {g('silero_tuned', 'pass_total')} without a new model or a GPU. What tuning cannot fix is the wait: more than two seconds before every reply.

Three cautions:

- Start with the simple detector because it is cheaper and simpler, not because it was better at interruptions. Across both tests Fish was never stopped by the nearby voice (0/20), and tuned Silero was, twice (2/20).
- Tuned Silero cannot react to an interruption with less than about {tn['min_speech_s']} s of speech, such as “No” or “Stop”. The test has no clip that short.
- Using Silero to stop and Fish to decide when the caller has finished is an untested combination.

This holds for this script and these clips. Real phone calls could reverse it.

## Second test: fresh clips, settings locked first

The first test had a flaw: I fixed and retuned the baseline after seeing Fish's results (see “What changed during the test”). So I made 45 new clips with five unused caller voices, and random interruption times and pause lengths. The rules were committed before any detector ran (`config/confirm_protocol.md`).

| Right first time | Silero, stock settings | Silero, tuned | Smart Turn v3.2 | Fish ATD | Fish ATD, fixed-time repeat |
|---|---:|---:|---:|---:|---:|
{chr(10).join('| ' + lab.replace(' (quiet only)', '') + ' | ' + ' | '.join(str(c(a, k)) for a in A) + ' | ' + X2[k] + ' |' for lab, k in K)}
| Final booking correct | {' | '.join(str(c(a, 'final_slot_correct')) for a in A)} | {X2['final_slot_correct']} |
| Median reply time | {' | '.join(s1(cm(a, 'reply_onset_ms_all')) for a in A)} | {s1(X2['reply_onset_ms_all']['median'])} |
| Median time to go quiet | {' | '.join(s1(cm(a, 'cut_latency_ms')) for a in A)} | {s1(X2['cut_latency_ms']['median'])} |

**Why Fish has two columns.** Other apps overloaded the Mac during Fish's planned run: its median block took {C2['fish_steps_loaded_run']['median_ms']} ms against {S['median_ms']} ms in the first test, and one stalled for {C2['fish_steps_loaded_run']['max_ms'] / 1000:.0f} s. Before viewing any pass or fail result, I committed a second rule: repeat Fish with each block fixed at {S['median_ms']} ms. {agree} The planned run gives the official count. The repeat gives the fairer delays.

Failures of tuned Silero and Fish in the planned run:

| Clip | System | What happened | Agent heard |
|---|---|---|---|
{fails2}

One failure is shared: in noise, the transcriber turned “Wait, after four” into nonsense for every system that heard it.

# First test in detail

The rest of this page covers the first 45 clips.

“Right first time” means the detector, the transcript, the reply and the booking were all right, with one reply and one booking. Smart Turn judges pauses only, so it is N/A when the agent is talking.

### Quiet

{head}
{tab(K, 'quiet')}

### With background noise (10 dB below the caller)

{head}
{tab(K, 'noise')}

### What went wrong (quiet and noise together)

{head}
{tab(M, 'all')}

The nearby-voice rule is strict: any cut or reply is a failure. Stock Silero stopped for the nearby voice every time. It changed the booking only in the quiet clips; in noise the transcriber misheard or missed “make it six”, which is luck, not good turn-taking.

### Speed: median / slowest tenth, calls that went right only

{head}
{chr(10).join('| ' + lab + ' | ' + ' | '.join(cell(a, k) for a in A) + ' |' for lab, k in LK)}

Reply times include a fixed {DOWNSTREAM_S:.1f} s allowance for transcription, reasoning and first audio, the same for every system. It is an assumption, not a measurement: local Whisper on this Mac took longer for most of the turns the baselines sent it. Fish starts that work early, on its “probably finished” signal, as Fish's own server does. Without that head start its reply would come about {DOWNSTREAM_S:.1f} s later.

## Where the time goes (median, ms)

| | Silero, tuned | Fish ATD |
|---|---:|---:|
| Correction: until speech is noticed | {st['cut']['until_speech_is_noticed']} | {sd['cut']['until_speech_is_noticed']} |
| Correction: until it decides to stop | {st['cut']['until_decision']} | {sd['cut']['until_decision']} |
| Correction: model compute | {st['cut']['compute']} | {sd['cut']['compute']} |
| Any reply: last sound until “finished” | {st['reply']['until_decision']} | {sd['reply']['until_decision']} |
| Any reply: model compute | {st['reply']['compute']} | {sd['reply']['compute']} |
| Any reply: reply generation left to wait for | {st['reply']['reply_generation']} | {sd['reply']['reply_generation']} |

Fish hears audio in 320 ms blocks, so it notices speech later. Tuned Silero spends its time counting {tn['min_speech_s']} s of speech, then {tn['hangover_s']} s of silence. After each clip's first block, Fish took a median {S['median_ms']} ms per block on this Mac (slowest tenth {S['p90_ms']} ms); {S['over_320ms']} of {S['steps']} blocks ran over 320 ms, the longest {S['max_ms']} ms. The simulated clock adds each block's compute but does not model a backlog after a slow block.

## The fair comparison: same speed

The tuned baseline looks as good as Fish because it waits much longer. So I scored a grid of Silero settings on the test clips themselves and kept the best for each waiting time, in 0.2 s steps. Silero sees the answers here, so this is generous to it.

- At {F['near']['x']:.2f} s to reply, just slower than Fish's {f['x']:.2f} s, the best Silero setting handled {F['near']['y']}/10 paused requests. Fish handled **{f['y']}/10**. But Fish has a {DOWNSTREAM_S:.1f} s head start here, because it begins preparing its reply early.
- On equal terms, Silero handled **{F['near2']['y']}/10**. That is true with no head start for either ({F['near2']['x']:.2f} s against {F['nohead']:.2f} s) and with one for both ({F['near3']['x0']:.2f} s against {f['x']:.2f} s, {F['near3']['y']}/10).
- With no speed limit, the best Silero setting got {F['orc']['correct']}/{F['orc']['of']} by waiting {F['orc']['hangover_s']} s.

These times are averages over paused and uninterrupted requests handled correctly.

## Inside Fish's detector

- **It treats “mm-hm” differently depending on who is talking.** The same five “mm-hm” recordings were played with the agent marked as talking, then as silent. While talking, it opened a turn {sum(r['playing_opens_turn'] for r in ps)}/{len(ps)} times. While silent, {sum(r['idle_opens_turn'] for r in ps)}/{len(ps)}. That is the intended behaviour: “mm-hm” means “go on” in one case and is an answer in the other. Tuned Silero gets the same result here ({sum(r['playing_opens_turn'] for r in F['psi'])}/{len(F['psi'])} and {sum(r['idle_opens_turn'] for r in F['psi'])}/{len(F['psi'])}), but by length alone: it needs {tn['min_speech_s']} s of speech while the agent talks and 0.1 s when it is silent. A longer “mm-hm” gets past that rule, as its one failure shows.
- **It labelled the nearby voice “not the caller” in {F['tp']}/10 clips**, without being told there was a second speaker.
- **Both first-test failures came from a fixed timer, not the model.** On the two clips with a 1.9 s pause, the model's own top choice stayed “silent”. The decoder's 1.92 s silence rule ended the turn just after the caller had started speaking again. A longer timer may gain little: in the extra 3 s pause clips the model itself ended the turn ({F['lp']}), at about the same moment the timer would have. And in the second test's one pause failure (`c_pause_noise_5`, a 1.8 s pause in noise), the model ended the turn itself after about 1.2 s.
- **Decoder comparison, same probabilities.** Taking the model's top choice directly, against Fish's two-block sum plus state machine:

| | Top choice | Fish's decoder |
|---|---:|---:|
| Corrections caught | {ab['raw']['correction']['fired']}/{ab['raw']['correction']['of']} | {ab['decoded']['correction']['fired']}/{ab['decoded']['correction']['of']} |
| Median delay, before compute | {ab['raw']['correction']['median_ms']} ms | {ab['decoded']['correction']['median_ms']} ms |
| False stops on “mm-hm” | {ab['raw']['backchannel']['fired']}/{ab['raw']['backchannel']['of']} | {ab['decoded']['backchannel']['fired']}/{ab['decoded']['backchannel']['of']} |
| False stops on the nearby voice | {ab['raw']['nearby']['fired']}/{ab['raw']['nearby']['of']} | {ab['decoded']['nearby']['fired']}/{ab['decoded']['nearby']['of']} |
| Turn ended inside a pause | {ab['raw_ended_turn_inside_pause']} | {ab['decoded_ended_turn_inside_pause']} |
| “Probably finished” signalled after a correction | {F['eager']['raw']}/10 | {F['eager']['decoded']}/10 |

The extra decoding did not improve the first five rows, and its timer caused the two pause failures. It did catch the “probably finished” signal more often, which is what gives Fish its head start.

## Every failure of the tuned and learned systems

| Clip | System | What happened | Agent heard |
|---|---|---|---|
{fails}

Stock Silero's 30 failures are in `runs.csv`. `evidence/mismatch.png` shows one real clip where stock Silero and Fish acted differently; the dashboard plays every call.

## Extra checks (2 clips each, not part of the score)

Counts are correct detector actions.

{head}
{ex}

All systems answered inside a 3 s pause. Fish and tuned Silero each missed one of two quiet corrections. In plain Hindi, turn-taking worked but no system booked 5 PM, because the English-only transcriber could not read the request. Hindi is not on Fish ATD's supported list. This is no evidence about multilingual quality.

## What this cannot tell you

- **Synthetic voices.** Five voices with one take each. Quiet and noisy clips share the same recordings, so there are 5 independent examples per case in each test, not 10. The audio was checked by measurement and transcription; no person has listened to every clip.
- **The tuned baseline was tuned on similar clips.** Voices and phrases differ between tuning and test, but the recipe is the same. The second test has new caller voices and the same wording and recipe. One of its bystander voices (`am_adam`, clips `c_nearby_quiet_3` and `c_nearby_noise_3`) is also a bystander in the tuning clips; tuned Silero failed one of those two clips. Fish was not tuned at all, so it may hold up better on unfamiliar audio. This was not tested.
- **Its wait time suits this test.** The longest test pause equals the tuned 1.9 s wait. Longer pauses break it, as the 3 s check shows.
- **Pause clips were spliced.** The silence sits inside one fluent sentence, so the voice does not trail off as a hesitating person's would. That may hurt systems that listen to intonation, such as Smart Turn and Fish.
- **One microphone channel.** The nearby voice is a mixed-in quieter voice (−35 against −23 dBFS). This tests rejecting quiet background speech, not recognising who is speaking.
- **No phone conditions.** No 8 kHz audio, codec, packet loss, echo or crosstalk, and no Indian English.
- **Not Fish's full agent.** This is the open 320 ms detector with my mock agent: Whisper, fixed rules, recorded voice lines, a mock booking log. No real tool was called. Fish's hosted 160 ms service and its full speaking model were not run.
- **Unofficial setup.** Fish documents NVIDIA GPUs only. On this Mac I enabled half precision on Apple's GPU with a one-line change. The output matched Fish's published reference decisions on {sum(r['chunks'] for r in pc)}/{sum(r['chunks'] for r in pc)} blocks across {len(pc)} reference runs (2 audio files).

## What changed during the test

- **Clips:** an early set had unclear words, and its pause clip sounded like a finished question. I replaced it after seeing baseline results on it, and before any Fish result.
- **Baselines:** a review after the first run found two bugs in my code, both hurting the baselines. Smart Turn's audio was padded on the wrong side, and Silero's silence timer ended 32 ms early. I also added Silero's gap setting to the tuning. I fixed these, retuned on the tuning clips only and reran the baselines. Tuned Silero rose from {F['v1']['silero_tuned']['correct']}/{F['v1']['silero_tuned']['of']} to {tn['correct']}/{tn['of']} on the tuning clips. On the first test's clips it rose from {F['old']['silero_tuned']} to {g('silero_tuned', 'pass_total')}, and Smart Turn from {F['old']['smart_turn']} to {g('smart_turn', 'pass_total')}. **Fish's {g('atd', 'pass_total')} was already known, and the fix moved tuned Silero from below Fish to above it.** That is why I ran the second test. Fish was not rerun; its code did not change. The old logs are in `evidence/superseded_v1`.
- **Run-to-run changes:** the simulated clock includes measured compute time, so borderline calls can change. In 7 repeats, one Smart Turn call (`pause_noise_3`) ended without a booking 3 times, so its 12/15 correct bookings could be 11/15. Its pass or fail did not change.
- **Audit:** five separate AI reviewers, one per case, rebuilt all 180 rows of the first test from the raw logs without my scorer. No pass or fail verdict differed (`evidence/case_audit.json`).

## Not run

| System | Why | Cost to run 45 half-minute calls |
|---|---|---|
| Fish hosted Realtime1-Mini | needs approval | about $0.45 |
| Fish full open agent | needs a 96 GB GPU plus a second one | about $21 rented, for 45 five-minute calls |
| ElevenLabs Realtime v1 Mini | needs approval | about $1.83 to $1.89 |
| LiveKit adaptive interruption | hosted only, needs an account | free tier covers it |
| Bolna hosted | needs approval | $0.90 to $1.35; up to $2.70 if calls pass 30 s |

List prices on 27 December 2026, sources in `research/`. Nothing was spent.

**Bolna, from reading its open code only (not a test):** while the agent is talking, whether to stop depends on a word count and a list of exact phrases in the transcript, not on who is speaking. A nearby “make it six” has enough words to interrupt at the default threshold of 1 in its server code. See `research/bolna-code-trace.md` for commit and lines.

## What to test next

1. Consented recordings of real phone calls at 8 kHz, with natural hesitations and Indian English. This decides whether the baseline's result survives.
2. More pauses of 1.5 to 3 s, which is where Fish failed and where the tuned baseline runs out.
3. A hybrid: tuned Silero to stop, Fish to decide when the caller has finished.
4. Fish's hosted 160 ms service on these same files (about $0.45), if approved.
"""

def findings():
    import score; rows, res = score.build(); F = facts(rows, res); g = F["g"]; f = F["fish"]; ps = F["ps"]; C2 = F["C"]; X2 = C2["fish_fixed_time"]; c = lambda a, k: C2["table"][f"{a}/all"][k]
    return dict(title="The booking was right. The call often wasn't.",
        lead=[f"Stock Silero ended with the right booking in {c('silero_default', 'final_slot_correct')} calls, but only {c('silero_default', 'pass_total')} went right first time.",
              f"On fresh clips with settings locked first, Fish Audio's open turn detector got {c('atd', 'pass_total')} and a tuned Silero {c('silero_tuned', 'pass_total')}: level. Fish's edge was speed. It replied in {s1(X2['reply_onset_ms_all']['median'])}, tuned Silero in {s1(c('silero_tuned', 'reply_onset_ms_all')['median'])}.",
              "Two tests of 45 synthetic clips on one Mac, with a mock booking agent. Counts, not proof of superiority."],
        means=["Decision: tune the simple detector now, then trial Fish to cut the wait before each reply.",
               f"A stricter threshold plus {F['fz']['silero_tuned']['min_speech_s']} s of speech before stopping fixed most of stock Silero's false stops, without a new model. It will also ignore a very short “No” or “Stop”.",
               f"At about Fish's speed, the best Silero setting I tried handled {F['near']['y']} of 10 paused requests, or {F['near2']['y']} of 10 with equal head starts. Fish handled {f['y']}.",
               "Fish still answers too early on some long pauses: in both tests its misses came on pauses close to 2 s. Its silence timer caused two and the model itself one.",
               f"The same “mm-hm” opened a turn {sum(r['idle_opens_turn'] for r in ps)} of {len(ps)} times when the agent was silent, and {sum(r['playing_opens_turn'] for r in ps)} of {len(ps)} while it was talking."],
        limits=["Five synthetic callers per test; quiet and noisy clips share recordings. No real callers, phone audio, echo or Indian English.",
                "The baseline was tuned on clips built the same way as the test. Fish was not tuned.",
                f"In the first test I fixed and retuned the baseline after seeing Fish's results, which moved tuned Silero from {F['old']['silero_tuned']} to {g('silero_tuned', 'pass_total')}. The second test, with everything locked first, replaces that comparison.",
                f"Other apps slowed the Mac during Fish's planned second run, so its delays and recordings here come from a repeat with fixed compute time. Counts are from the planned run; the repeat got {X2['pass_total']}.",
                "Reply times include an assumed 0.3 s for transcription and speech. Fish starts that work early; without that, add about 0.3 s.",
                "This is Fish's open 320 ms detector, not its hosted agent. Full counts and method are in summary.md."],
        open=["silero_tuned", "c_nearby_quiet_3", "atd"])

if __name__ == "__main__":
    import score; (ROOT / "summary.md").write_text(summary(*score.build())); print("summary.md")
