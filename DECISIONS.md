# Decision log

How this project was decided, from the first brief to close-out. Times are India time, 2026. “About” marks a time taken from nearby steps. Compiled on 28 December 2026 from the commit history, the test records and the working notes.

| # | When | Decision |
|---:|---|---|
| 1 | 27 Dec, 21:36 | Test Fish’s open turn detector inside one shared mock agent |
| 2 | 27 Dec, 21:38 | Spend nothing; price the hosted options instead of running them |
| 3 | 27 Dec, about 21:40 | Four hard moments plus a clear request: 45 clips per test |
| 4 | 27 Dec, about 21:40 | Compare against simple detectors, including a tuned one |
| 5 | 27 Dec, about 21:40 | Count a call only if it goes right the first time |
| 6 | 27 Dec, about 22:07 | Replace the first set of clips |
| 7 | 27 Dec, 22:14 | Run Fish on a Mac, but only after matching its own reference outputs |
| 8 | 27 Dec, 22:34 | Fix two baseline bugs, even though it helped Fish’s rival |
| 9 | 27 Dec, 22:56 | Publish nothing until an independent check passes |
| 10 | 27 Dec, 23:11 | Run a second test on 45 fresh clips, with everything locked first |
| 11 | 27 Dec, 23:25 | Repeat Fish with a fixed compute time, and report both runs |
| 12 | 27 Dec, about 23:35 | Call accuracy level; name no winner |
| 13 | 27 Dec, about 23:35 | Recommend tuning the simple detector now, then trialling Fish |
| 14 | 27 Dec, 23:50 | Publish code, clips and raw logs, but not the model weights |
| 15 | 28 Dec, 00:06 | Put the dashboard on a personal Vercel account |
| 16 | 28 Dec, 00:57 | Tell the story as a post on omumrania.com |
| 17 | 28 Dec, 01:00 | Open with the answer: 26 right bookings hid a bad call |
| 18 | 28 Dec, 01:05 | Let one post draw its own page, and keep a text version in the database |
| 19 | 28 Dec, 01:16 | Name stock Silero beside “26 of 40”, and explain Fish’s head start |
| 20 | 28 Dec, 01:20 | Publish the text first, then the code |
| 21 | 28 Dec, about 02:20 | Draw the social images from the data, in proven poster formats |
| 22 | 28 Dec, about 02:20 | Remove the downloaded models, keep the evidence |

## 1. Test Fish’s open turn detector inside one shared mock agent

*27 Dec, 21:36 · Scope*

- **Why:** The question was whether a correct booking hides a bad call. Swapping only the detector shows its effect.
- **Alternatives:** Run Fish’s full 35B voice agent: needs a 96 GB GPU and a second one, about $21 rented.
- **Impact:** Every system shares the same agent, transcriber, rules and voice lines. The result covers the detector, not Fish’s whole product.

## 2. Spend nothing; price the hosted options instead of running them

*27 Dec, 21:38 · Scope*

- **Why:** The brief ruled out paid APIs and cloud machines without approval.
- **Alternatives:** Fish hosted (about $0.45), ElevenLabs ($1.83 to $1.89), LiveKit (free tier, needs an account), Bolna ($0.90 to $2.70).
- **Impact:** Total spend was $0. Hosted products are listed under “Not run”, with costs.

## 3. Four hard moments plus a clear request: 45 clips per test

*27 Dec, about 21:40 · Test design*

- **Why:** “Mm-hm”, a correction, a nearby voice and a long pause are where turn-taking breaks. Quiet and noise doubles each one.
- **Alternatives:** Real customer calls: ruled out by the brief.
- **Impact:** Small, controlled counts. Every system hears identical files. It cannot rank systems for real calls.

## 4. Compare against simple detectors, including a tuned one

*27 Dec, about 21:40 · Test design*

- **Why:** A new model should beat a cheap one that has been set up well, not only its default settings.
- **Alternatives:** Compare with stock Silero alone, which would have flattered Fish.
- **Impact:** This changed the conclusion. Stock Silero got 14 of 45; tuned, it got 42.

## 5. Count a call only if it goes right the first time

*27 Dec, about 21:40 · Test design*

- **Why:** Final booking accuracy was the measure under suspicion, so it could not be the main score.
- **Alternatives:** Score the final booking only.
- **Impact:** Exposed the main finding: 40 right bookings, 14 good calls.

## 6. Replace the first set of clips

*27 Dec, about 22:07 · Test design*

- **Why:** Some words were unclear, and the paused request sounded like a finished question. A transcription check now gates every phrase.
- **Alternatives:** Keep them and explain the failures away.
- **Impact:** Cleaner clips. Baseline results had been seen by then; no Fish result had.

## 7. Run Fish on a Mac, but only after matching its own reference outputs

*27 Dec, 22:14 · Test design*

- **Why:** Fish documents NVIDIA GPUs only, so an unofficial setup needed proof.
- **Alternatives:** Rent a GPU: ruled out by the no-spend rule.
- **Impact:** All 159 reference blocks matched. One line of code enabled half precision on Apple’s GPU.

## 8. Fix two baseline bugs, even though it helped Fish’s rival

*27 Dec, 22:34 · Fairness*

- **Why:** Both bugs unfairly hurt the simple detectors: padding on the wrong side, and a timer ending 32 ms early.
- **Alternatives:** Leave the first scores as they were.
- **Impact:** Tuned Silero rose from 41 to 44 of 45, passing Fish’s 43. The old logs were kept.

## 9. Publish nothing until an independent check passes

*27 Dec, 22:56 · Release*

- **Why:** A mistake is hard to take back once it is public.
- **Alternatives:** Publish first and correct later.
- **Impact:** The check failed three times and caught real errors before anyone saw them. It passed on the fourth.

## 10. Run a second test on 45 fresh clips, with everything locked first

*27 Dec, 23:11 · Fairness*

- **Why:** An independent check failed the first test: the baseline had been retuned after Fish’s score was known.
- **Alternatives:** Publish the first test with a warning.
- **Impact:** The order flipped, 42 against 43, so this test cannot tell the two apart on accuracy.

## 11. Repeat Fish with a fixed compute time, and report both runs

*27 Dec, 23:25 · Fairness*

- **Why:** Other apps overloaded the Mac mid-run. The rule was committed before any pass or fail was viewed.
- **Alternatives:** Quote the slowed timings, or drop the planned run.
- **Impact:** Both runs passed and failed the same 45 clips. The median reply moved from 1.31 s to 1.19 s.

## 12. Call accuracy level; name no winner

*27 Dec, about 23:35 · Findings*

- **Why:** One or two clips out of 45 is not a real difference, and the lead changed between tests.
- **Alternatives:** Lead with “Fish wins 43 to 42”.
- **Impact:** The story became the trade-off: similar accuracy, about a second less waiting.

## 13. Recommend tuning the simple detector now, then trialling Fish

*27 Dec, about 23:35 · Findings*

- **Why:** Tuning needs no new model and no GPU. What it cannot fix is a wait of more than two seconds.
- **Alternatives:** Switch to Fish at once, or use Silero to stop and Fish to finish. That mix is untested.
- **Impact:** A decision a team can act on the same day, with a clear reason for the next step.

## 14. Publish code, clips and raw logs, but not the model weights

*27 Dec, 23:50 · Release*

- **Why:** Synthetic clips are safe to share. The weights belong to their makers, so the README links to them.
- **Alternatives:** Publish a summary only.
- **Impact:** Anyone can recompute the scores from the saved logs.

## 15. Put the dashboard on a personal Vercel account

*28 Dec, 00:06 · Release*

- **Why:** It is a personal project. Om confirmed the account and approved the deploy.
- **Alternatives:** Leave it as a local file in the repo.
- **Impact:** Live, with all 300 clips loading.

## 16. Tell the story as a post on omumrania.com

*28 Dec, 00:57 · Website post*

- **Why:** The dashboard listed evidence; readers needed the conclusion first.
- **Alternatives:** Restyle the old dashboard in place.
- **Impact:** A new interactive post. The old dashboard stays as the archive of recordings.

## 17. Open with the answer: 26 right bookings hid a bad call

*28 Dec, 01:00 · Website post*

- **Why:** Om asked for widgets that tell the end story at once.
- **Alternatives:** Open with the method or the league table.
- **Impact:** Finding, accuracy, speed and decision all fit on the first phone screen.

## 18. Let one post draw its own page, and keep a text version in the database

*28 Dec, 01:05 · Website post*

- **Why:** The blog list, search, sitemap and reading time all read the database.
- **Alternatives:** A separate static page outside the blog system.
- **Impact:** It works like any other post. The cost: wording changes must be made in two places.

## 19. Name stock Silero beside “26 of 40”, and explain Fish’s head start

*28 Dec, 01:16 · Website post*

- **Why:** The check found that both could mislead: the number looked like a result for all four systems, and 0.3 s of the speed gain comes from preparing the reply early.
- **Alternatives:** Leave the detail in the method section.
- **Impact:** Four wording fixes before publishing. The second check passed.

## 20. Publish the text first, then the code

*28 Dec, 01:20 · Website post*

- **Why:** The site build reads the database, so the post had to exist before the build.
- **Alternatives:** Code first, then the text.
- **Impact:** Live at 01:24, listed on the blog and in the sitemap, with the other posts untouched.

## 21. Draw the social images from the data, in proven poster formats

*28 Dec, about 02:20 · Close-out*

- **Why:** Generated art cannot serve as test evidence. Each image now carries one idea, and its numbers come from the logs.
- **Alternatives:** Generate the images with an AI model.
- **Impact:** Five images that build one argument, from hidden problem to decision.

## 22. Remove the downloaded models, keep the evidence

*28 Dec, about 02:20 · Close-out*

- **Why:** Every model can be downloaded again. The logs and scores are the evidence, so they stay.
- **Alternatives:** Keep about 13 GB for a possible rerun.
- **Impact:** A rerun starts with the downloads listed in the README.

## What to carry forward

- **Keep:** Lock the settings before looking at results. It is what made the final numbers trustworthy.
- **Keep:** Have someone else check the work. Five failed checks caught errors that the builder had missed.
- **Change:** Tune the baseline properly before running the new system, so that no second test is needed.
- **Change:** Name whose result a number is every time it appears.
- **Open:** Real phone calls, longer pauses and Indian English were not tested. They could reverse the result.
