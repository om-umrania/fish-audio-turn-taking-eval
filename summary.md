# Does a correct booking hide a bad call? Fish Audio's open turn detector against simple baselines

Run on 27 December 2026 on one MacBook Pro (M4 Pro, 24 GB), with synthetic delivery-rescheduling calls. Two tests of 45 clips, the same files for every system. Small samples: these are counts, not proof that one system is better.

## Answer

1. **Yes, a correct booking hides bad calls.** With stock Silero settings the booking ended up right in 40/45 calls in the first test and 40/45 in the second. Only 15/45 and 14/45 went right first time. In the rest, the agent stopped for a “mm-hm” or a nearby voice, or answered inside a pause.
2. **Fish and a tuned simple detector were level on accuracy.** On fresh clips with every setting locked beforehand, Fish ATD got 43/45 and tuned Silero 42/45. In the first test it was 43/45 and 44/45. The order flipped, and one or two clips is not a real difference.
3. **Fish replied about a second sooner.** Its reply began a median 1.19 s after the caller's last sound in the second test, against 2.26 s for tuned Silero (first test: 1.13 s and 2.26 s). Tuned Silero avoids answering inside a pause only by always waiting 1.9 s.
4. **Fish went quiet later when corrected.** In the second test it took 1.00 s against 0.72 s for tuned Silero (first test: 0.91 s and 0.72 s). About 0.14 s of Fish's time is this Mac's compute.

## Product decision

**Tune the simple detector now. Then trial Fish ATD to cut the wait before each reply.** A stricter speech threshold (0.9) and at least 0.7 s of speech before stopping took stock Silero from 15/45 to 44/45 without a new model or a GPU. What tuning cannot fix is the wait: more than two seconds before every reply.

Three cautions:

- Start with the simple detector because it is cheaper and simpler, not because it was better at interruptions. Across both tests Fish was never stopped by the nearby voice (0/20), and tuned Silero was, twice (2/20).
- Tuned Silero cannot react to an interruption with less than about 0.7 s of speech, such as “No” or “Stop”. The test has no clip that short.
- Using Silero to stop and Fish to decide when the caller has finished is an untested combination.

This holds for this script and these clips. Real phone calls could reverse it.

## Second test: fresh clips, settings locked first

The first test had a flaw: I fixed and retuned the baseline after seeing Fish's results (see “What changed during the test”). So I made 45 new clips with five unused caller voices, and random interruption times and pause lengths. The rules were committed before any detector ran (`config/confirm_protocol.md`).

| Right first time | Silero, stock settings | Silero, tuned | Smart Turn v3.2 | Fish ATD | Fish ATD, fixed-time repeat |
|---|---:|---:|---:|---:|---:|
| “Mm-hm”: agent keeps talking | 0/10 | 10/10 | N/A | 10/10 | 10/10 |
| “Wait, after four”: stops, books 5 PM once | 9/10 | 9/10 | N/A | 9/10 | 9/10 |
| Nearby “make it six”: ignored | 0/10 | 8/10 | N/A | 10/10 | 10/10 |
| Paused request: waits, books 5 PM once | 0/10 | 10/10 | 1/10 | 9/10 | 9/10 |
| Uninterrupted request | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| **All clips, right first time** | 14/45 | 42/45 | 6/15 | 43/45 | 43/45 |
| Final booking correct | 40/45 | 43/45 | 14/15 | 44/45 | 44/45 |
| Median reply time | 0.50 s | 2.26 s | 0.67 s | 1.31 s | 1.19 s |
| Median time to go quiet | 0.02 s | 0.72 s | n/a | 1.11 s | 1.00 s |

**Why Fish has two columns.** Other apps overloaded the Mac during Fish's planned run: its median block took 249 ms against 142 ms in the first test, and one stalled for 65 s. Before viewing any pass or fail result, I committed a second rule: repeat Fish with each block fixed at 142 ms. Both runs passed and failed the same clips. The planned run gives the official count. The repeat gives the fairer delays.

Failures of tuned Silero and Fish in the planned run:

| Clip | System | What happened | Agent heard |
|---|---|---|---|
| c_nearby_quiet_2 | Silero, tuned | cut off by a nearby voice; said “Sorry, I didn't catch that” | Make it thicker. |
| c_nearby_quiet_3 | Silero, tuned | cut off by a nearby voice; said “moved to six PM”; final slot 6 PM | Make it six. |
| c_correction_noise_4 | Silero, tuned | said “Sorry, I didn't catch that”; final slot 2 PM | Wade after Ford. |
| c_correction_noise_4 | Fish ATD | said “Sorry, I didn't catch that”; final slot 2 PM | Wade after Ford. |
| c_pause_noise_5 | Fish ATD | decided the caller had finished too early; said “What time would you like?” | When you move a chair. / after four. |

One failure is shared: in noise, the transcriber turned “Wait, after four” into nonsense for every system that heard it.

# First test in detail

The rest of this page covers the first 45 clips.

“Right first time” means the detector, the transcript, the reply and the booking were all right, with one reply and one booking. Smart Turn judges pauses only, so it is N/A when the agent is talking.

### Quiet

| | Silero, stock settings | Silero, tuned | Smart Turn v3.2 | Fish ATD |
|---|---:|---:|---:|---:|
| “Mm-hm”: agent keeps talking | 0/5 | 5/5 | N/A | 5/5 |
| “Wait, after four”: stops, books 5 PM once | 5/5 | 5/5 | N/A | 5/5 |
| Nearby “make it six”: ignored | 0/5 | 5/5 | N/A | 5/5 |
| Paused request: waits, books 5 PM once | 0/5 | 5/5 | 2/5 | 4/5 |
| Uninterrupted request (quiet only) | 5/5 | 5/5 | 5/5 | 5/5 |
| **All clips, right first time** | 10/25 | 25/25 | 7/10 | 24/25 |

### With background noise (10 dB below the caller)

| | Silero, stock settings | Silero, tuned | Smart Turn v3.2 | Fish ATD |
|---|---:|---:|---:|---:|
| “Mm-hm”: agent keeps talking | 0/5 | 4/5 | N/A | 5/5 |
| “Wait, after four”: stops, books 5 PM once | 5/5 | 5/5 | N/A | 5/5 |
| Nearby “make it six”: ignored | 0/5 | 5/5 | N/A | 5/5 |
| Paused request: waits, books 5 PM once | 0/5 | 5/5 | 0/5 | 4/5 |
| Uninterrupted request (quiet only) | N/A | N/A | N/A | N/A |
| **All clips, right first time** | 5/20 | 19/20 | 0/5 | 19/20 |

### What went wrong (quiet and noise together)

| | Silero, stock settings | Silero, tuned | Smart Turn v3.2 | Fish ATD |
|---|---:|---:|---:|---:|
| Agent cut off by “mm-hm” | 10/10 | 1/10 | N/A | 0/10 |
| Agent cut off by the nearby voice | 10/10 | 0/10 | N/A | 0/10 |
| Booking changed by the nearby voice | 5/10 | 0/10 | N/A | 0/10 |
| Replied inside the pause | 10/10 | 0/10 | 8/10 | 2/10 |
| Final booking correct | 40/45 | 45/45 | 12/15 | 45/45 |
| **Correct booking, but the call went wrong** | 25/45 | 1/45 | 5/15 | 2/45 |

The nearby-voice rule is strict: any cut or reply is a failure. Stock Silero stopped for the nearby voice every time. It changed the booking only in the quiet clips; in noise the transcriber misheard or missed “make it six”, which is luck, not good turn-taking.

### Speed: median / slowest tenth, calls that went right only

| | Silero, stock settings | Silero, tuned | Smart Turn v3.2 | Fish ATD |
|---|---:|---:|---:|---:|
| Stops talking after a correction | 0.03 s / 0.05 s (n=10) | 0.72 s / 0.91 s (n=10) | n/a | 0.91 s / 0.97 s (n=10) |
| Replies after a correction | 0.48 s / 0.52 s (n=10) | 2.25 s / 2.28 s (n=10) | n/a | 1.14 s / 1.37 s (n=10) |
| Replies after a clear request | 0.47 s / 0.52 s (n=5) | 2.27 s / 2.28 s (n=5) | 0.56 s / 0.60 s (n=5) | 1.16 s / 1.28 s (n=5) |
| Replies after a paused request | n/a | 2.26 s / 2.27 s (n=10) | 0.54 s / 0.54 s (n=2) | 1.11 s / 1.19 s (n=8) |

Reply times include a fixed 0.3 s allowance for transcription, reasoning and first audio, the same for every system. It is an assumption, not a measurement: local Whisper on this Mac took longer for most of the turns the baselines sent it. Fish starts that work early, on its “probably finished” signal, as Fish's own server does. Without that head start its reply would come about 0.3 s later.

## Where the time goes (median, ms)

| | Silero, tuned | Fish ATD |
|---|---:|---:|
| Correction: until speech is noticed | 38 | 392 |
| Correction: until it decides to stop | 672 | 320 |
| Correction: model compute | 0 | 143 |
| Any reply: last sound until “finished” | 1961 | 962 |
| Any reply: model compute | 0 | 144 |
| Any reply: reply generation left to wait for | 300 | 0 |

Fish hears audio in 320 ms blocks, so it notices speech later. Tuned Silero spends its time counting 0.7 s of speech, then 1.9 s of silence. After each clip's first block, Fish took a median 142 ms per block on this Mac (slowest tenth 195 ms); 6 of 2929 blocks ran over 320 ms, the longest 1349 ms. The simulated clock adds each block's compute but does not model a backlog after a slow block.

## The fair comparison: same speed

The tuned baseline looks as good as Fish because it waits much longer. So I scored a grid of Silero settings on the test clips themselves and kept the best for each waiting time, in 0.2 s steps. Silero sees the answers here, so this is generous to it.

- At 1.28 s to reply, just slower than Fish's 1.14 s, the best Silero setting handled 2/10 paused requests. Fish handled **8/10**. But Fish has a 0.3 s head start here, because it begins preparing its reply early.
- On equal terms, Silero handled **4/10**. That is true with no head start for either (1.46 s against 1.44 s) and with one for both (1.16 s against 1.14 s, 4/10).
- With no speed limit, the best Silero setting got 45/45 by waiting 1.9 s.

These times are averages over paused and uninterrupted requests handled correctly.

## Inside Fish's detector

- **It treats “mm-hm” differently depending on who is talking.** The same five “mm-hm” recordings were played with the agent marked as talking, then as silent. While talking, it opened a turn 0/5 times. While silent, 5/5. That is the intended behaviour: “mm-hm” means “go on” in one case and is an answer in the other. Tuned Silero gets the same result here (0/5 and 5/5), but by length alone: it needs 0.7 s of speech while the agent talks and 0.1 s when it is silent. A longer “mm-hm” gets past that rule, as its one failure shows.
- **It labelled the nearby voice “not the caller” in 10/10 clips**, without being told there was a second speaker.
- **Both first-test failures came from a fixed timer, not the model.** On the two clips with a 1.9 s pause, the model's own top choice stayed “silent”. The decoder's 1.92 s silence rule ended the turn just after the caller had started speaking again. A longer timer may gain little: in the extra 3 s pause clips the model itself ended the turn (2/2), at about the same moment the timer would have. And in the second test's one pause failure (`c_pause_noise_5`, a 1.8 s pause in noise), the model ended the turn itself after about 1.2 s.
- **Decoder comparison, same probabilities.** Taking the model's top choice directly, against Fish's two-block sum plus state machine:

| | Top choice | Fish's decoder |
|---|---:|---:|
| Corrections caught | 10/10 | 10/10 |
| Median delay, before compute | 760 ms | 760 ms |
| False stops on “mm-hm” | 0/10 | 0/10 |
| False stops on the nearby voice | 0/10 | 0/10 |
| Turn ended inside a pause | 0/10 | 2/10 |
| “Probably finished” signalled after a correction | 8/10 | 10/10 |

The extra decoding did not improve the first five rows, and its timer caused the two pause failures. It did catch the “probably finished” signal more often, which is what gives Fish its head start.

## Every failure of the tuned and learned systems

| Clip | System | What happened | Agent heard |
|---|---|---|---|
| backchannel_noise_4 | Silero, tuned | cut off by an acknowledgment; said “Sorry, I didn't catch that” | Mm-hmm. |
| pause_quiet_1 | Smart Turn v3.2 | decided the caller had finished too early; said “What time would you like?”; final slot 2 PM | Can you move it to... |
| pause_noise_1 | Smart Turn v3.2 | decided the caller had finished too early; said “What time would you like?”; final slot 2 PM | Can you move it to... |
| pause_noise_2 | Smart Turn v3.2 | decided the caller had finished too early; said “What time would you like?”; final slot 2 PM | Can you move it to... |
| pause_quiet_3 | Smart Turn v3.2 | decided the caller had finished too early; said “What time would you like?” | Can you move it to / After four. |
| pause_noise_3 | Smart Turn v3.2 | decided the caller had finished too early; said “What time would you like?” | Can you move it up? / after four |
| pause_noise_4 | Smart Turn v3.2 | decided the caller had finished too early; said “What time would you like?” | Can you move it too? / after four |
| pause_quiet_5 | Smart Turn v3.2 | decided the caller had finished too early; said “What time would you like?” | Can you move it to... / After 4. |
| pause_noise_5 | Smart Turn v3.2 | decided the caller had finished too early; said “What time would you like?” | and you move it down. / after four. |
| pause_quiet_5 | Fish ATD | decided the caller had finished too early; said “What time would you like?” | Can you move it to... ...after... / after 4. |
| pause_noise_5 | Fish ATD | decided the caller had finished too early; said “What time would you like?” | And you move it up / after four. |

Stock Silero's 30 failures are in `runs.csv`. `evidence/mismatch.png` shows one real clip where stock Silero and Fish acted differently; the dashboard plays every call.

## Extra checks (2 clips each, not part of the score)

Counts are correct detector actions.

| | Silero, stock settings | Silero, tuned | Smart Turn v3.2 | Fish ATD |
|---|---:|---:|---:|---:|
| “Yes” after the agent's question | 2/2 | 2/2 | 2/2 | 2/2 |
| “Five instead” | 2/2 | 2/2 | N/A | 2/2 |
| Quiet “wait, after four” (−35 dBFS) | 2/2 | 1/2 | N/A | 1/2 |
| 3 s pause mid-sentence | 0/2 | 0/2 | 0/2 | 0/2 |
| Casual Hindi request | 2/2, booked 0/2 | 2/2, booked 0/2 | 2/2, booked 0/2 | 2/2, booked 0/2 |

All systems answered inside a 3 s pause. Fish and tuned Silero each missed one of two quiet corrections. In plain Hindi, turn-taking worked but no system booked 5 PM, because the English-only transcriber could not read the request. Hindi is not on Fish ATD's supported list. This is no evidence about multilingual quality.

## What this cannot tell you

- **Synthetic voices.** Five voices with one take each. Quiet and noisy clips share the same recordings, so there are 5 independent examples per case in each test, not 10. The audio was checked by measurement and transcription; no person has listened to every clip.
- **The tuned baseline was tuned on similar clips.** Voices and phrases differ between tuning and test, but the recipe is the same. The second test has new caller voices and the same wording and recipe. One of its bystander voices (`am_adam`, clips `c_nearby_quiet_3` and `c_nearby_noise_3`) is also a bystander in the tuning clips; tuned Silero failed one of those two clips. Fish was not tuned at all, so it may hold up better on unfamiliar audio. This was not tested.
- **Its wait time suits this test.** The longest test pause equals the tuned 1.9 s wait. Longer pauses break it, as the 3 s check shows.
- **Pause clips were spliced.** The silence sits inside one fluent sentence, so the voice does not trail off as a hesitating person's would. That may hurt systems that listen to intonation, such as Smart Turn and Fish.
- **One microphone channel.** The nearby voice is a mixed-in quieter voice (−35 against −23 dBFS). This tests rejecting quiet background speech, not recognising who is speaking.
- **No phone conditions.** No 8 kHz audio, codec, packet loss, echo or crosstalk, and no Indian English.
- **Not Fish's full agent.** This is the open 320 ms detector with my mock agent: Whisper, fixed rules, recorded voice lines, a mock booking log. No real tool was called. Fish's hosted 160 ms service and its full speaking model were not run.
- **Unofficial setup.** Fish documents NVIDIA GPUs only. On this Mac I enabled half precision on Apple's GPU with a one-line change. The output matched Fish's published reference decisions on 159/159 blocks across 3 reference runs (2 audio files).

## What changed during the test

- **Clips:** an early set had unclear words, and its pause clip sounded like a finished question. I replaced it after seeing baseline results on it, and before any Fish result.
- **Baselines:** a review after the first run found two bugs in my code, both hurting the baselines. Smart Turn's audio was padded on the wrong side, and Silero's silence timer ended 32 ms early. I also added Silero's gap setting to the tuning. I fixed these, retuned on the tuning clips only and reran the baselines. Tuned Silero rose from 37/40 to 39/40 on the tuning clips. On the first test's clips it rose from 41/45 to 44/45, and Smart Turn from 5/15 to 7/15. **Fish's 43/45 was already known, and the fix moved tuned Silero from below Fish to above it.** That is why I ran the second test. Fish was not rerun; its code did not change. The old logs are in `evidence/superseded_v1`.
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
