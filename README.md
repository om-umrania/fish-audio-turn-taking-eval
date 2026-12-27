# Fish Audio turn-taking evaluation

Does a correct booking hide a bad call? This folder tests Fish Audio's open turn detector (Realtime1-Mini-ATD) against Silero VAD and Pipecat Smart Turn on two sets of 45 synthetic delivery-rescheduling clips. Everything ran locally on one Mac on 27 December 2026, with synthetic voices and no paid service. This is an independent test, not affiliated with Fish Audio, Silero or Pipecat.

**Start here:** [`summary.md`](summary.md) has the counts, limits and product decision. See and hear every call on the [live dashboard](https://fish-turn-taking-eval.vercel.app), or open `site/index.html` in a browser. The short interactive version is [on my website](https://www.omumrania.com/blog/voice-agent-turn-taking).

## What is here

| Path | Contents |
|---|---|
| `summary.md` | Findings and limits |
| `DECISIONS.md` | Every key decision in order: why, the alternatives, the impact |
| `site/` | The dashboard: every trial, playable, with timelines |
| `runs.csv`, `confirm_runs.csv` | First test: 180 rows (45 clips × 4 systems). Second test: 225, because Fish's fixed-time repeat adds 45 (`atd_fixed`). Failures kept, N/A marked |
| `pairs.csv` | One row per clip, stock Silero, tuned Silero and Fish side by side |
| `results.json`, `confirm.json` | All counts, delays and extra checks |
| `cases.json` | 45 test clips: timings, pause lengths, levels, noise, seeds, voices, SHA-256 |
| `config/` | Frozen settings, the second test's rules, tuning and extra clips, package versions, model hashes |
| `audio/clips`, `audio/confirm` | The 45 inputs of each test (mono, 16 kHz). `calib` and `exploratory` are kept apart |
| `logs/closed/<system>` | Timestamped event logs of the calls (`c_` marks the second test; `logs/fixed` is Fish's fixed-time repeat). Fish logs hold all 8 token probabilities per 320 ms block |
| `logs/open/<system>` | Detector only, with a fixed “agent is talking” interval. Used to compare decoders |
| `evidence/` | Match with Fish's reference outputs, playing-versus-silent test, best-possible Silero, case audit, one captured mismatch, superseded logs |
| `research/` | Bolna code trace, LiveKit check, hosted and GPU costs, Fish paper notes, all with sources |
| `code/` | Everything needed to rebuild the above |

## Setup used

| Item | Version |
|---|---|
| Machine | MacBook Pro, M4 Pro, 24 GB (Mac16,7), macOS 27.3 |
| Python | 3.12.11; torch 2.16.0, transformers 5.19.0, onnxruntime 1.32.0, silero-vad 6.3, mlx-whisper 0.4.3. Full list in `config/requirements.txt` |
| Fish detector | `fishaudio/realtime1-mini-atd` at `b7cab5a63786c04922603a924af77d9888cb0bed`, 4.86B parameters, 9.75 GB download |
| Fish event code | `fishaudio/fish-realtime` at `1fc6fb57a3d67ac55423e769ca99df3e19705880` (`realtime/atd_server/events.py`, unchanged) |
| Smart Turn | `pipecat-ai/smart-turn-v3` at `f766f81d3cfdf7737ac64aad813d91bbfd56bf93`, `smart-turn-v3.2-cpu.onnx`; reference code `pipecat-ai/smart-turn` at `4e12f2bbef04e47c348836f57100885f6973a5ae` |
| Transcriber | `mlx-community/whisper-small.en-mlx` |
| Voices | Kokoro-82M v1.0; “mm-hm” from `mlx-community/chatterbox-turbo-4bit` at `c63817725071d7b5269c7b558772d6e8cbf59cec`, cloned from the same Kokoro voices |
| Audio | Mono, 16 kHz, raw level (caller −23 dBFS, nearby voice −35, quiet floor −65, noise 10 dB below the caller). No loudness normalisation before the detectors |

**Can this Mac run Fish?** The detector, yes: about 9.3 GB of GPU memory and about 0.14 s per 0.32 s block. Fish documents NVIDIA GPUs only, so this is unofficial. `code/detectors.py` changes one line in memory to use half precision on Apple's GPU; the weights and the file on disk are untouched. The full talking agent, no: its weights are 66 GB and need a 96 GB GPU plus a second card for speech. See `research/gpu-environment.md`.

## Run it again

Models are not stored in this folder. Pick a work folder with about 15 GB free:

```bash
export TT_WORK=/path/to/work HF_HUB_OFFLINE=0
```

```bash
uv venv -p 3.12 "$TT_WORK/env/.venv" && uv pip install -p "$TT_WORK/env/.venv/bin/python" -r config/requirements.txt && mkdir -p "$TT_WORK/models/smart-turn" "$TT_WORK/src"
```

```bash
"$TT_WORK/env/.venv/bin/hf" download fishaudio/realtime1-mini-atd --revision b7cab5a63786c04922603a924af77d9888cb0bed --local-dir "$TT_WORK/models/atd" && "$TT_WORK/env/.venv/bin/hf" download pipecat-ai/smart-turn-v3 smart-turn-v3.2-cpu.onnx --revision f766f81d3cfdf7737ac64aad813d91bbfd56bf93 --local-dir "$TT_WORK/models/smart-turn" && "$TT_WORK/env/.venv/bin/hf" download mlx-community/whisper-small.en-mlx --local-dir "$TT_WORK/models/whisper-small-en"
```

```bash
git clone https://github.com/fishaudio/fish-realtime "$TT_WORK/src/fish-realtime" && git -C "$TT_WORK/src/fish-realtime" checkout 1fc6fb57a3d67ac55423e769ca99df3e19705880
```

If a download stalls, as it did here, `code/fetch.sh URL OUT SIZE SHA256 PARTS` downloads in pieces and checks the hash. Check all model files against `config/model_hashes.sha256`:

```bash
(cd "$TT_WORK" && shasum -a 256 --ignore-missing -c -) < config/model_hashes.sha256
```

Then, from `code/`, with `PY="$TT_WORK/env/.venv/bin/python"` and `HF_HUB_OFFLINE=1`:

| Step | Command | Time here |
|---|---|---|
| Match Fish's reference outputs | `$PY atd_parity.py` | 1 min |
| Tune Silero on the tuning clips, freeze | `$PY tune.py` | 25 s |
| Run a system | `$PY run.py ARM test,exploratory closed` (`silero_default`, `silero_tuned`, `smart_turn`, `atd`) | 20 to 30 s; Fish 10 min |
| Detector-only runs | same, with `open` (not Smart Turn) | 5 s; Fish 10 min |
| “Mm-hm” with agent talking or silent | `$PY state_test.py`, `$PY state_silero.py` | 2 min |
| Silero settings scored on the test clips | `$PY oracle.py` | 1 min |
| Score and write | `$PY score.py`, then `$PY report.py`, then `$PY page.py backchannel_quiet_1 silero_default atd` | 10 s |
| Second test | `$PY run.py ARM confirm closed`, `$PY run.py atd confirm fixed`, then `$PY confirm.py` | 20 min for Fish's planned run on the overloaded Mac, 14 min for the repeat |
| **Check the scored results against the logs** | `$PY score.py --check` and `$PY confirm.py --check` | 10 s each |
| Rebuild the dashboard | `$PY page.py --site` (needs `ffmpeg` and your own runs, which write the call recordings) | 1 min |

The two checks rebuild the result tables from the logs. They do not recompute four saved files: the Silero grid, the match with Fish's reference outputs, the “mm-hm” check and the tuning scores. Rerun their scripts for those. Prices in `summary.md` are typed in from `research/`.

Reruns can differ slightly, because the simulated clock includes measured compute time. In 7 repeats, one Smart Turn call (`pause_noise_3`) ended without a booking 3 times. Its pass or fail did not change.

**About the hash files.** `evidence/confirm_frozen_before_run.sha256` lists the files locked before the second test, and the first two commits show the order. Two of them changed after that, both in the second commit: `code/run.py` gained the fixed-time mode, and the rules file gained its amendment. The two older hash files are from the first test. Several files they list changed later: Silero was retuned, which changed `config/frozen.json`, clip details were corrected in the JSON files, and scripts were edited. The test audio did not change.

The clips are included, so they do not need rebuilding. To rebuild them, also download the [Kokoro model and voices](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) into `$TT_WORK/models` and run `$PY make_cases.py` (or `$PY make_cases.py confirm`). A rebuild gave identical hashes for all 95 clips of the first test. The “mm-hm” recordings in `audio/source` came from a second environment (`config/requirements-ack.txt`, `ack_*.py`); that step was not rerun to check it repeats exactly.

## How a simulated call works

1. The clip is fed to the detector in its own block size, with a flag saying whether the agent is talking.
2. When the detector says the caller has taken the turn, the agent goes silent. When it says the turn is over, Whisper transcribes that turn, fixed rules choose a reply, and a recorded line plays 0.3 s later.
3. A booking is written to a mock log when the confirmation starts. There is no real tool and no real customer.
4. The clock is audio time plus the detector's measured compute time.

Every system shares the agent, transcriber, rules, voice lines and 0.3 s allowance. Fish may start that 0.3 s on its “probably finished” signal, as its released server does.

## Licences

| Item | Licence |
|---|---|
| Fish ATD weights | [Fish Audio Community License v1.1](https://huggingface.co/fishaudio/realtime1-mini-atd/blob/main/LICENSE): free for research and evaluation; commercial use is free under USD 500,000 yearly revenue; offering a hosted service needs a separate licence. The model card lists the inference code as Apache-2.0 |
| This repository | Code: [MIT](LICENSE). Audio, logs and findings: [CC BY 4.0](DATA_LICENSE.md) |
| Silero VAD, Chatterbox Turbo | MIT (the MLX conversion of Chatterbox says Apache-2.0) |
| Kokoro-82M, Whisper small.en | Apache-2.0 (the MLX conversion of Whisper states no licence) |
| Smart Turn | BSD-2-Clause |

No model weights are included. All voices are synthetic. No recording of a real person was used.

## Sources

[Fish ATD model](https://huggingface.co/fishaudio/realtime1-mini-atd) · [Fish code](https://github.com/fishaudio/fish-realtime) · [ATD paper](https://arxiv.org/abs/2612.21921) · [Silero VAD](https://github.com/snakers4/silero-vad) · [Smart Turn](https://github.com/pipecat-ai/smart-turn) · [LiveKit Agents](https://github.com/livekit/agents) · [Bolna](https://github.com/bolna-ai/bolna). Price sources are in `research/`.
