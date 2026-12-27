# Second test: written and committed before any detector ran on these clips

**Why.** In the first test, two bugs in the baseline code were fixed and Silero was retuned after Fish's results were known. Tuned Silero moved from 41/45 to 44/45, across Fish's 43/45. That order cannot be trusted, so this test starts again on fresh clips.

**Fixed in advance**

- Settings: `config/frozen.json`, unchanged. Detector, agent and scoring code: `code/detectors.py`, `code/agent.py`, `code/run.py`, `code/score.py`, `code/tune.py`, as in this commit.
- Clips: 45, the same design and wording as the first test. Five caller voices never used before. Interruption times and pause lengths are drawn once from the first test's ranges by a fixed random seed (`code/make_cases.py`).
- Each system runs once. Failures stay. Nothing is tuned, fixed or rerun afterwards. If a run crashes, the crash is reported.
- Main count: clips handled right first time, of 45, for tuned Silero and Fish. Also reported: each case, median reply time, median time to go quiet.

**Known limits, decided in advance**

- Voices are new, but the recipe and wording are the same, so this does not test real calls.
- Pauses are at most 1.9 s, the wait that Silero was tuned to. Longer pauses would break it.
- One bystander voice (`am_adam`) also appears as a bystander in the tuning clips. The unused voices ran out.
- One planned caller (`bf_alice`) was swapped with a bystander because its pause clip failed the wording check. No detector had run.

## Amendment, committed while Fish was running and before any pass or fail result was viewed

The Mac became overloaded during the Fish run (other apps, memory swapping). At 24 of 45 clips, Fish's median block time was about 270 ms against 142 ms in the first test, and one block stalled for 32.7 s. Only block times had been viewed. The simulated clock includes compute time, so the load can change both delays and outcomes.

- The planned run continues to the end and is reported as it is.
- Fish then runs once more on the same clips with each block's compute time fixed at 142 ms, the first test's median (`run.py atd confirm fixed`). Load on the Mac cannot affect that run. The model still decides everything.
- Both results are reported, whichever is better. Delays are quoted from the fixed-time run, because the loaded delays describe the Mac's load, not Fish.
