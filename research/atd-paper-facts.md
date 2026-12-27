# Fish Audio ATD technical report: facts for a local turn-taking test

Read 2026-12-27. Everything is paraphrased. No model was loaded or run.

## Sources

| Key | Source |
|---|---|
| P | ATD report, arXiv 2612.21921v1, submitted 14 Dec 2026: https://arxiv.org/abs/2612.21921. Read from the repo PDF (20 pages), https://github.com/fishaudio/fish-realtime/blob/1fc6fb57a3d67ac55423e769ca99df3e19705880/docs/Fish_Audio_ATD_Technical_Report.pdf. Its extracted text matches the arXiv v1 PDF exactly, apart from the arXiv stamp. |
| D | Released decode chain, HF commit b7cab5a: https://huggingface.co/fishaudio/realtime1-mini-atd/blob/b7cab5a63786c04922603a924af77d9888cb0bed/decode_chain.py. The local copy's SHA-256 (26b78a89...) matches the repo's SHA256SUMS. |
| E | https://huggingface.co/fishaudio/realtime1-mini-atd/blob/b7cab5a63786c04922603a924af77d9888cb0bed/streaming_engine.py (hash matches SHA256SUMS) |
| Q | https://huggingface.co/fishaudio/realtime1-mini-atd/blob/b7cab5a63786c04922603a924af77d9888cb0bed/quickstart.py (hash matches SHA256SUMS) |
| C | https://huggingface.co/fishaudio/realtime1-mini-atd/blob/b7cab5a63786c04922603a924af77d9888cb0bed/config.json, key `turn_detection` (hash matches SHA256SUMS) |
| H | Model card: https://huggingface.co/fishaudio/realtime1-mini-atd/blob/b7cab5a63786c04922603a924af77d9888cb0bed/README.md |
| R | https://github.com/fishaudio/fish-realtime/blob/1fc6fb57a3d67ac55423e769ca99df3e19705880/evals/duplex_interaction/RESULTS.md |

## Main points

1. **The paper has no head-to-head result against Silero VAD, Smart Turn or LiveKit.** They appear only in the introduction (P §1) and the references. Every baseline table compares whole voice agents.
2. **The paper names the decode constants but gives almost none of their values.** The threshold, cooldown, confirmation window and silence timeout come only from the released code and config.
3. **Training data for backchannel and third-party speech is not described**: no hours, languages, mixing levels, distances or SNRs.
4. **The benchmark numbers from §5.3 and §5.4 belong to a cascade**, which adds a second model's check on whether the utterance is complete. They are not detector-only numbers.

## 1. Clock and input

- Chunk: 320 ms; one 8-way decision per chunk, in a single forward pass (P §2, §2.3).
- Audio: user channel only, 16 kHz, 128-band log-mel, 25 ms window, 10 ms hop (P §2.1).
- No gain normalization, so absolute loudness is kept as a cue separating the user from silence and distant sound (P §2.1). The model card says to feed raw mic-level float audio without peak normalization (H, Notes).
- Encoder window: 3.0 s, made of 2.68 s of context plus the new 0.32 s. Four 80 ms embeddings per chunk reach the backbone, which keeps the longer history (P §2.1).
- Features are ready 15 ms after the chunk ends (P §4.1). In samples, chunk k needs `5120 * (k + 1) + 240` (H, Streaming Python API; Q lines 17-19). The first call therefore takes 5,360 samples and later calls 5,120 (E, `step` docstring).
- The engine's `t_end_s` is `(k + 1) * 0.32` and **leaves out the 15 ms overhang and compute time** (E, `ChunkResult` in `step`). Add both for real latency.
- Preroll: the paper says only a brief silence (P §4.1). The release uses 4 chunks, 1.28 s of digital zeros, with the idle token (C; E `run_preroll_head`).

## 2. Assistant-state token

- Input only, one per chunk: `asst_playing` or `asst_idle` (P §2.3). The model never hears the assistant's audio.
- "Playing" runs from the first played audio to the last, including short pauses inside the reply (P Table 9).
- After acting on chunk k, the bridge sends the new state for chunk k+1 (P §4.2), so state feedback lags by one chunk.
- It changes what a short acknowledgment means: backchannel while playing, turn taken while idle. Speech with content is turn taken in either state (P §2.3, Table 9).
- The quickstart marks a chunk as playing when a reply span covers at least 160 ms of it (Q lines 68-72). That is a replay convention, not a rule from the paper.

## 3. Decode chain: paper against released code

I read D and ran only its pure-Python classes on synthetic tokens to confirm the timings.

| Item | Paper | Released code | Verdict |
|---|---|---|---|
| Two-chunk sum | p(k-1) + p(k) per event, fires at or above θ (§4.2, Eq. 4) | Same (D 116-128) | Match |
| θ | Symbol only | 0.6 on a 0-2 scale (D 56; C) | Value missing from paper |
| Cooldown | "Short", no value | `tol` 2 chunks, extended while the event's probability is at least 0.2 (D 57-58, 101-123; C) | Value and extension rule missing |
| Eager re-arm | Not mentioned | User speech re-arms eager end of turn during cooldown (D 45, 106, 129-132) | Missing from paper |
| No event fires | Background argmax passes; an event argmax maps to its background class (§4.2) | Same (D 38-44, 114) | Match |
| Confirmation window | "Short", no value | `k_confirm` 2 + `confirm_extra_chunks` 1 = 3 chunks (D 145-147, 206-208; C) | Value missing |
| Silence timeout | "Longer"/"sustained", no value | 6 chunks (D 146, 224-226; C) | Value missing |
| States and transitions | No turn, in turn, eager pending (§4.2) | Same grammar (D 172-227) | Match |
| Soft reset | Past 906 chunks, about 290 s, at a quiet pause with no turn or draft active (§4.1) | More than 906 chunks, no open turn, 6 quiet chunks (D 47-49, 277) | Match; the 6 is missing from paper |
| Hard reset | 2,000 chunks, about 10.7 min (§4.1) | 2,000 (D 48, 275) | Match |
| Previous probability after a context reset | Zero on the first chunk of a context (§4.2) | Aggregator is cleared only if no turn is open (E `reset_context`), so a hard reset mid-turn keeps the previous chunk's probabilities | **Small difference**; needs a turn open at the 640 s cap |
| Backchannel while idle | Bridge treats it as turn taken (§4.2, Table 9) | State machine passes it through and opens no turn (D 178-192). **[Corrected after check]** D, E and Q have no bridge, but Fish released one in GitHub: realtime/atd_server/events.py lines 39-45 at 1fc6fb5 | **Our harness imports that file unchanged** |

No numeric constant stated in the paper conflicts with the code.

**Timing these constants produce** (code-derived, checked with synthetic tokens):

- Eager end of turn on chunk E: a forced end of turn on chunk E+3, **0.96 s later**. The model can commit sooner by emitting end of turn itself.
- No eager: a forced end of turn on the sixth non-speech chunk in a row, **1.92 s**.
- Third-party chunks count as silence for both timers (D 37, 174, 204-205, 223-226; H token table). A real user mislabelled as third party mid-turn can therefore have their turn closed.
- If the user speaks but no turn opens, silence alone never produces an end of turn (D 178-192).
- An event with probability 0.55 on a single chunk and nothing on its neighbours is dropped. Two adjacent chunks at 0.35 and 0.30 fire, even though neither is the top token.

## 4. Results

### Detector only (relevant to our test)

**English, 13.7 h internal set, open loop, deployed chain (P Table 2)**

| Event | Precision | Recall | F1 | Raw argmax F1 |
|---|---|---|---|---|
| End of turn | 91.3 | 93.8 | 92.5 | 86.8 |
| Eager end of turn | 91.1 | 90.3 | 90.7 | 86.9 |
| Resumed | 80.3 | 80.3 | 80.3 | 85.9 |
| Turn taken | 90.6 | 82.5 | 86.4 | 85.6 |
| Backchannel | 96.2 | 88.6 | 92.3 | 91.5 |

**Ten languages, 85.8 h internal set, F1 % (P Table 3)**

| Language | End | Eager | Resumed | Taken | Backchannel |
|---|---|---|---|---|---|
| Chinese | 90.6 | 90.6 | 75.0 | 86.7 | 79.5 |
| English | 92.8 | 92.2 | 79.8 | 89.1 | 85.8 |
| French | 87.9 | 89.0 | 75.3 | 85.5 | 75.0 |
| German | 91.3 | 90.1 | 77.4 | 87.5 | 75.1 |
| Italian | 85.3 | 86.4 | 72.9 | 83.1 | 71.3 |
| Japanese | 90.8 | 89.1 | 74.4 | 82.2 | 84.4 |
| Korean | 90.7 | 89.2 | 73.8 | 86.9 | 84.8 |
| Portuguese | 88.6 | 88.8 | 75.7 | 86.6 | 67.2 |
| Russian | 89.4 | 88.7 | 74.1 | 86.9 | 82.8 |
| Spanish | 88.7 | 88.7 | 75.2 | 85.2 | 79.2 |

Hindi and other Indian languages are not in this table or in the model card's language list.

**Missed turn ends under added sound, %, closed loop, 3.1 h internal set (P Table 8)**

| Background | Clean | +20 dB | +10 | +5 | 0 | -5 | -10 | -20 dBFS | -15 dBFS |
|---|---|---|---|---|---|---|---|---|---|
| CHiME-3, 4 scenes | 11.7 | 13.1 | 13.3 | 14.8 | 18.1 | 26.7 | 44.7 | 26.9 | 41.6 |
| EigenScape, 8 scenes | 11.7 | 12.4 | 13.1 | 14.0 | 16.8 | 23.4 | 38.9 | 23.7 | 35.7 |
| Continuous talker | 11.7 | 12.4 | 13.1 | 12.7 | 13.6 | 15.1 | 17.6 | 14.8 | 17.5 |
| Music | 11.7 | 13.2 | 12.8 | 13.3 | 16.3 | 20.5 | 30.8 | 21.0 | 33.0 |

### Cascade: ATD + Realtime1-Mini-Thinker + Drama 3 TTS

- Full-Duplex-Bench v1.5 (P Table 4), Respond / Resume: interruption 0.81 / 0.13; backchannel 0.04 / 0.94; third person 0.01 / 0.95; background speech 0.11 / 0.86.
- Full-Duplex-Bench v1.0 (P Table 5): takes over on 0.036 of synthetic pauses, 0.111 of real pauses and 0.018 of backchannels. Turn-taking 0.992 at 1.133 s; interruption 0.995 at 0.939 s.
- Cekura turn-bench, quiet (P Table 6): pause handling 78.6%, turn taking 100%, overall 89.3%, median reply onset 1,068 ms.
- Cekura, six line conditions (P Table 7): overall 86.3-91.7%, mean 88.5%. Telephone 91.7%; dropouts are lowest at 86.3%.
- Serving latency, 7.5 ms median for one session, is Fish's internal engine on an H200 over loopback with precomputed features (P §4.3, Table 1). Their unoptimized reference took 55.3 ms on the same GPU. Neither figure predicts speed on a Mac.

## 5. Backchannel and third-party speech: what is documented

**Training**
- Three stages. The last trains encoder, projection and backbone together on dual-channel conversational data with a per-chunk cross-entropy loss (P §3, §3.1).
- Not stated: dataset names or size, languages, real or synthetic, how backchannel and third-party labels were made, third-party level or distance, augmentation, training SNRs.
- Nearest thing to a distance cue: loudness is left unnormalized so distant sound can be told apart (P §2.1). There is no ablation of it.

**Definitions**
- Backchannel: a brief contentless sound (acknowledgment, filler, laugh) while the assistant is playing (P Table 9).
- Third party: non-user voice or interfering sound **while the user is silent** (P §2.3, Table 9). User and bystander talking at once has no label of its own.

**Evaluation**
- Backchannel: detector F1 in ten languages (Tables 2 and 3), plus cascade scores on Full-Duplex-Bench.
- Third party: **no detector-level precision, recall or F1 in any language.** §5.1 scores only the five event tokens. The evidence is the cascade's third-person and background subsets, plus the continuous-talker row of Table 8.
- The continuous talker is held-out single-speaker speech, mixed at +20 to -10 dB SNR and at -20 and -15 dBFS (P §5.5, App. B). Its language is not stated.
- Table 8 counts **missed turn ends only**. How often a competing talker falsely stops the assistant is not reported.

## 6. Weak or negative results for ATD

- The decode chain lowers resumed F1 from 85.9 to 80.3; a wrong eager decision also costs a resumed one (P §5.2).
- Turn-taken recall is 82.5% in English, and the chain lowers it slightly from 83.4. Backchannel recall drops from 90.4 to 88.6 (Table 2).
- Backchannel F1 falls to 67.2 in Portuguese and 71.3 in Italian (Table 3).
- 11.7% of turn ends are missed with no added noise in closed loop, rising to 44.7% at -10 dB in CHiME-3 scenes (Table 8).
- On barge-in, ATD often outputs plain user speaking for the first one or two chunks before turn taken (P App. B). That is 320-640 ms before the stop signal.
- The cascade still talks over about a fifth of Cekura pauses (78.6% handled). Under the strict rule, handling averages 73.4%, and is 67.9% with reverb (Table 7).
- Cekura overall trails Synthesia Express-Live (94.1) and GPT-Live 1 (89.6) (Table 6).
- Interruption Respond (0.81) is below five of the eight other systems in Table 4. Background-speech Respond (0.11) is worse than MOSS-Live-1.1 (0.04).
- GPT-Realtime 2.1 has lower take-over on synthetic pauses, real pauses and backchannels (Table 5).

## 7. Evaluation caveats

- The internal test sets were labelled under the same criteria used for training (P §5.1). I found no public release of them.
- Tolerance is wide: -0.32 to +1.92 s for turn taken, backchannel and end of turn; -0.32 to +0.64 s for eager and resumed (P §5.1). A high F1 does not mean fast detection.
- Tables 2 and 3 replay the recorded assistant state (open loop). Only Table 8 is both detector-only and closed loop, with simulated reply timing.
- In the cascade, the Thinker model separately judges whether the caller is finished and can hold the reply (P §5.1, App. B). Pause results cannot be credited to ATD alone.
- Commercial APIs were measured over the public internet, while the cascade had no wide-area latency (P App. B). Latency comparisons favour the cascade.
- Full-Duplex-Bench v1.5 is scored by an LLM judge, gpt-4o-2024-08-06 (P App. B).
- Repo tables are one run per model (R, Scoring notes under Parts A and B). The report gives no confidence intervals that I found.
- Baselines move between Fish's own documents. Higgs Realtime 1.5 was re-run after a client bug: interruption Respond is 0.86 in P Table 4 and 0.91 in R Table B2. GPT-Realtime 2.1 on Cekura is 70.9 overall in P Table 6 (Cekura's published score) and 66.7 in R Table B3 (Fish's run).

## 8. Open 320 ms model against hosted 160 ms version

**All numbers in the ATD report belong to the 320 ms ATD**; it does not mention a 160 ms version. Its cascade numbers also depend on the Thinker, Drama 3 and a serving engine described as internal.

The hosted API uses a different detector that ticks every 160 ms, measured by Fish from event timestamps (R line 127). Fish says the two are different systems and should not be compared (R lines 3-4). They are side by side here only to stop the numbers being mixed up:

| Metric | 320 ms ATD cascade (R Part A, quoting P) | Hosted API, 160 ms (R Part B: lines 102, 112, 124) |
|---|---|---|
| Real-pause take-over, lower is better | 0.111 | 0.292 |
| Backchannel take-over, lower is better | 0.018 | 0.291 |
| Interruption Respond | 0.81 | 0.85 |
| Third-person Respond / Resume | 0.01 / 0.95 | 0.24 / 0.74 |
| Background Respond / Resume | 0.11 / 0.86 | 0.27 / 0.69 |
| Cekura pause handling / overall | 78.6 / 89.3 | 22.6 / 61.3 |
| Cekura median reply onset | 1,068 ms | 837 ms (includes network) |

Trying the hosted product therefore does not test the open model's claims, or the reverse.

## 9. What a small independent test could contradict

A small test can produce counterexamples and check timing. It cannot overturn the F1 figures, which come from hours of private audio.

| Claim | Check | What would count against it |
|---|---|---|
| Backchannels leave playback running (§2.3) | "mm-hmm", "haan", "okay" during playing | Turn taken fires |
| The state token changes the meaning (§2.3) | Same clip, playing and idle | Same decoded result in both |
| Third-party speech leaves playback running (§1, §2.3) | Bystander clip at several levels, user silent | Turn taken fires, especially at near-user loudness |
| Loudness helps separate distant sound (§2.1) | Same bystander clip, gain changed only | No change with level, or a quiet real user labelled third party |
| Incomplete utterances get no eager (§2.4) | Mid-sentence pauses of 0.5, 1.0, 1.5 and 2.5 s | Eager on an unfinished phrase. Commitment near 1.92 s is expected from the code, not a contradiction |
| Barge-in stops playback (§2.3) | "Wait, actually..." during playing | No turn taken, or a delay well beyond two chunks |
| Miss rates stay near clean down to 0 dB (§5.5) | Same clips, quiet and noisy | Many turn ends lost at +10 or 0 dB |

Fair-comparison notes:
- Hindi or Hinglish failures would show a coverage gap, not contradict the paper.
- The paper says a VAD must trade cutting in against waiting (§1). Tune the VAD's silence setting before comparing, because ATD's own fallbacks are also fixed timers (0.96 s and 1.92 s).
- Report false stops under a bystander voice. The paper leaves that number out.

## Not verified

- Paper results against Silero, Smart Turn or LiveKit: none found (searched the full text for each name).
- Training data, languages, SNRs, and level or distance cues for backchannel and third-party speech: read §3, §5 and both appendices; not stated.
- Whether Fish's reported runs used exactly the released constants. The paper gives no values for θ, cooldown, confirmation or timeout.
- Design, weights or constants of the hosted 160 ms detector: only its tick rate and benchmark scores were found.
- Any reported score: nothing was reproduced here.
