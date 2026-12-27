# LiveKit Agents: adaptive interruption and turn detector

Checked 2026-12-27 by reading docs and source. No model was loaded or run, and no LiveKit endpoint was called.

Source: https://github.com/livekit/agents, commit `a1e3c415fa81fb5f2dee61e68ea5eca2fa58fe61` (main, 2026-12-24, version 1.9.7). Unless noted, paths are relative to `livekit-agents/livekit/agents/`. Permalink pattern: `https://github.com/livekit/agents/blob/a1e3c415fa81fb5f2dee61e68ea5eca2fa58fe61/livekit-agents/livekit/agents/<path>#L<n>`.

The release tag `livekit-agents@1.9.7` points to `44e070327a8064664f8abdfeb1150505781f44c7`. At that tag, `inference/interruption.py`, `inference/_utils.py`, `inference/eot/detector.py`, `inference/eot/transports.py`, `inference/vad.py`, `voice/turn.py`, `voice/agent_session.py` and `utils/misc.py` are byte-identical to main. `voice/agent_activity.py` differs, but its adaptive gate function is identical and sits one line earlier.

**Second check, 2026-12-27.** Every headline claim was re-read against the source at this commit, the live docs, PyPI, Hugging Face and the raw blog and forum pages. No number or line reference was found wrong. Changes are marked **[Corrected]** (the earlier text was incomplete or misleading) or **[Checked]** (previously unverified or second-hand, now read directly).

## Verdict

| Component | Mac, no account, no spend? | Why |
|---|---|---|
| Adaptive interruption (overlap classifier) | **No** | Hosted only. The built-in client needs a LiveKit key and secret and streams audio to LiveKit's gateway. No local path in the class. |
| Turn detector `v1` | **No** | Hosted on LiveKit Inference; needs key and secret. |
| Turn detector `v1-mini` | **Yes by source and docs; not run** | Runs in-process on CPU; Mac arm64 wheels exist. License limits use to LiveKit Agents. |
| Text turn detector (deprecated) | **Yes by docs; not run** | Open weights on Hugging Face, ungated, CPU. Needs a transcript. Same license limit. |
| Bundled Silero VAD | **Yes by source; not run** | In the same local package. |

With a free account, adaptive interruption can be used from a Mac at no charge, up to 40,000 requests a month. That needs a sign-up, so it is outside this evaluation's rules.

## The decisive check

1. `inference/interruption.py:395-413`: `AdaptiveInterruptionDetector.__init__` raises `ValueError` if there is no API key or no API secret, unless a worker token (`LIVEKIT_TOKEN`) is present. It reads `LIVEKIT_INFERENCE_API_KEY` / `LIVEKIT_API_KEY` and the matching secrets.
2. `inference/_utils.py:35`: the default base URL is `https://agent-gateway.livekit.cloud/v1`.
3. `inference/interruption.py:1117-1123`: it opens a WebSocket to `{base_url}/bargein` with a signed bearer token.
4. `inference/interruption.py:476-481`: `stream()` always returns the WebSocket stream. Compare `inference/eot/detector.py:194-204`, where the turn detector can choose a local transport.
5. `voice/agent_activity.py:6497` (line 6496 at the 1.9.7 tag): the session builds the detector here. Main lines 6498-6504 catch the `ValueError`, log a warning and return `None`, so without keys the session becomes VAD-only with only a log line to show it.
   **[Corrected]** That warning path is reached only in dev mode, when hosted, or when `mode` is explicitly `"adaptive"`. A keyless run outside dev mode with `mode` unset never tries to build the detector: main lines 6487-6494 log an info message and return `None`. Both paths end in VAD-only, so do not rely on finding the warning in the logs. Two exceptions to "keyless means VAD-only": a worker token (`LIVEKIT_TOKEN`) or a custom detector instance.

Consequence for the evaluation: a LiveKit session run without credentials is **not** a test of adaptive interruption. It is a test of VAD. A non-recoverable detector error does the same mid-session (`voice/agent_activity.py:6367-6398`), and the default is no retry (`inference/interruption.py:59-61`).

`base_url` can be overridden, but no server or weights for `/bargein` were found, so this does not make it local.

LiveKit staff on open weights: no current plans to open-source it (2026-03-20, https://community.livekit.io/t/any-plan-to-open-source-the-adaptive-interrupt-handling-model/629), and no current plans to release it for self-hosted agents (2026-05-19, https://community.livekit.io/t/roadmap-for-adaptive-interruption-handling-in-self-hosted-livekit-workers/1172). The second reply also says production use must be hosted on LiveKit Cloud, **[Corrected]** and that the model is available for local development and testing outside LiveKit Cloud (through the hosted service, not as weights). Current docs differ: they describe a self-hosted setting and metered billing. Treat the docs as newer.

**[Checked]** The public `livekit` organization on Hugging Face lists four models: `turn-detector`, `opt-125m-endpoint-detector`, `opt-125m-endpoint-detector-2` and `eou-experiment`. None is named as an interruption or barge-in model (https://huggingface.co/api/models?author=livekit&limit=100). This is absence of evidence, not proof.

LiveKit's blog says the model is too large and GPU-optimized to bundle into agent containers: https://livekit.com/blog/adaptive-interruption-handling (**[Checked]** in the raw page).

## When adaptive mode switches on

- Default on only when the agent is deployed to LiveKit Cloud, or runs in dev mode with LiveKit Cloud credentials. It also needs a VAD, and either an STT or a realtime model with server-side turn detection off. https://docs.livekit.io/agents/logic/turns/adaptive-interruption-handling.md
- In source: `voice/agent_activity.py:6436-6506`. Hosted means `LIVEKIT_REMOTE_EOT_URL` is set (`utils/misc.py:58-60`). Dev mode means `LIVEKIT_DEV_MODE == "1"` (`utils/misc.py:49-55`), which the `console` and `dev` commands set (`cli/_legacy.py:1664-1665`), **[Corrected]** as do `console` and `start` with the dev flag in the newer entry point (`__main__.py:141-146`).
- Dev mode only changes the default. It does not remove the key requirement.
- Self-hosted outside dev mode: set `interruption.mode` to `"adaptive"`; keys are still required (same docs page).
- Minimum SDK: Python 1.5.0, Node.js 1.2.0 (same docs page).

## Turn detector

- `v1` runs on LiveKit Inference. `v1-mini` runs locally on CPU and the docs call it free to use in any context. https://docs.livekit.io/agents/logic/turns/turn-detector.md
- Version choice: `v1` if hosted or dev mode, otherwise `v1-mini` (`inference/eot/detector.py:59-63`). If auto-selected `v1` has no credentials, it logs a warning and uses `v1-mini` (lines 92-98). An explicit `version="v1"` without credentials raises (lines 99-103).
- **Pin `TurnDetector(version="v1-mini")`** for a no-network run. Leaving it unset on a machine that has LiveKit keys in dev mode selects the hosted model.
- The local model is called in-process (`inference/eot/transports.py:426-460`).
- `v1-mini` uses audio and turn length only. `v1` also reads the agent's last message. (turn detector docs)
- `v1-mini` gives no backchannel probability (`inference/eot/languages.py:46-47`). It is an end-of-turn model, not a substitute for the overlap classifier.
- Documented memory: about 310-340 MB per loaded copy of the `v1-mini` weights. (turn detector docs) **[Corrected]** The source docstring says about 450 MB RSS (`inference/eot/detector.py:54-55`), so measure it rather than quoting either.
- A user VAD must have `min_silence_duration` of at least 0.25 s with this detector, or it raises (`voice/audio_recognition.py:1005-1010`; `inference/eot/base.py:33`).

## Languages

- Adaptive interruption: documented for any spoken language, possibly better in English in some cases. No per-language list or numbers in the docs. (adaptive docs)
- Turn detector (`v1`, `v1-mini`), 14: English, Arabic, German, Spanish, French, **Hindi**, Indonesian, Italian, Japanese, Korean, Dutch, Portuguese, Turkish, Chinese. (turn detector docs)
- Text turn detector, 14: English, Spanish, French, German, Italian, Portuguese, Dutch, Chinese, Japanese, Korean, Indonesian, Turkish, Russian, **Hindi**. It has Russian and not Arabic. (turn detector docs)
- With no STT, the turn detector uses English thresholds. A Hindi test without STT must set the threshold itself. (turn detector docs; `inference/eot/languages.py:79-81`)

## Versions to pin

| Package | Version | Evidence |
|---|---|---|
| `livekit-agents` | 1.9.7 (uploaded 2026-12-22; Python >=3.10, <3.16) | https://pypi.org/pypi/livekit-agents/json |
| `livekit-local-inference` | 0.3.2 (uploaded 2026-11-17); agents requires `>=0.3.0,<0.4` | https://pypi.org/pypi/livekit-local-inference/json; `livekit-agents/pyproject.toml:33` |
| `livekit-plugins-turn-detector` (deprecated text model) | 1.9.7 (Python >=3.10, <3.15) | https://pypi.org/pypi/livekit-plugins-turn-detector/json |
| `livekit-plugins-silero` | 1.9.7 | `livekit-agents/pyproject.toml:135`; **[Checked]** PyPI shows 1.9.7, uploaded 2026-12-22: https://pypi.org/pypi/livekit-plugins-silero/json |
| Text model revisions | `v0.4.1-intl` = `87e35fcb1e60a569bea70346191c4886ea92e281`; `v1.2.2-en` = `ebcab0c09c2b62d926e92180d364df3aaae68a09` | `livekit-plugins/livekit-plugins-turn-detector/livekit/plugins/turn_detector/models.py:4-9`; https://huggingface.co/api/models/livekit/turn-detector/refs |

`livekit-local-inference` 0.3.2 has macOS arm64 wheels for CPython 3.10 to 3.15, about 95 MB each. The 3.13 wheel is SHA-256 `c3a0443a78c0cc9f7d5a941b6ab2f46244d9cb09074c17a5b00caaa42ccf5765`. Its one large file is a 95,130,128-byte native library, and no separate weight file is listed, so the weights appear to be compiled in (an inference from the file list).

## Defaults

### Session

| Parameter | Default | Source |
|---|---|---|
| Interruptions enabled | True | `voice/turn.py:212` |
| Minimum interruption duration | 0.5 s | `voice/turn.py:214` |
| Minimum interruption words | 0 (STT only) | `voice/turn.py:215` |
| Resume after false interruption | True | `voice/turn.py:216` |
| False-interruption timeout | 2.0 s | `voice/turn.py:217` |
| Backchannel boundary | 1.0 s at start, 1.0 s at end | `voice/turn.py:218` |
| Drop audio while uninterruptible | True | `voice/turn.py:213` |
| Endpointing, general | fixed, 0.5 s min, 3.0 s max | `voice/turn.py:155-160` |
| Endpointing, with `TurnDetector` | fixed, **0.3 s min, 2.5 s max** | `voice/turn.py:162-167`, `329-333` |
| Dynamic endpointing alpha | 0.9 | `voice/turn.py:159` |

The docs list the same interruption and endpointing values: https://docs.livekit.io/reference/agents/turn-handling-options.md and the turn detector page. `TurnDetector` is the session default, so 0.3 / 2.5 s are the effective defaults for a normal pipeline.

### Adaptive detector client (`inference/interruption.py:52-61`)

| Parameter | Default |
|---|---|
| Sample rate | 16 kHz |
| Model minimum interruption | 0.05 s (two 25 ms frames) |
| Maximum audio window | 3 s (**[Corrected]** includes the audio prefix, line 380) |
| Audio before the overlap | 1.0 s |
| Check interval | 0.1 s |
| Inference timeout | 0.7 s |
| Threshold | set by the server unless overridden |

The class docstring says 0.5 s prefix and 1 s timeout (lines 381, 383). The constants used as defaults are 1.0 s and 0.7 s. Use the constants.

### VAD: two Silero defaults, and they differ

| Parameter | Bundled `inference.VAD` (session default) | `livekit-plugins-silero` |
|---|---|---|
| Minimum speech | 0.05 s | 0.05 s |
| **Minimum silence** | **0.25 s** | **0.55 s** |
| Prefix padding | 0.5 s | 0.5 s |
| Maximum buffered speech | 60 s | 60 s |
| Activation threshold | 0.5 | 0.5 |
| Deactivation threshold | activation - 0.15 (0.35), floor 0.01 | same |
| Source | `inference/vad.py:59-87` | `livekit-plugins/livekit-plugins-silero/livekit/plugins/silero/vad.py:63-71, 138` |

The session creates the bundled VAD when none is passed (`voice/agent_session.py:665-667`). The docs page https://docs.livekit.io/agents/logic/turns/vad.md gives the plugin's 0.55 s. State which one is used in any "LiveKit default" comparison.

## Cost and free quota

From https://docs.livekit.io/deploy/admin/quotas-and-limits.md and https://livekit.com/pricing.md:

| | Free allowance per project per month (self-hosted or local dev) | Beyond it, Ship and Scale | Beyond it, free Build plan |
|---|---|---|---|
| Adaptive interruption | 40,000 requests | $1.20 per 1,000 | requests rejected; session uses VAD |
| Turn detector `v1` | 7,500 requests | $0.50 per 1,000 | requests rejected; falls back to `v1-mini` by default |

- Build is $0/month; Ship starts at $50/month. Both models are included at no extra cost for agents deployed to LiveKit Cloud.
- One adaptive request is one overlap check, sent every 100 ms by default. So 40,000 requests is 4,000 s, about 66.7 minutes of *checked* overlap (calculated: 40,000 x 0.1 s / 60). **[Corrected]** The client stops sending for an overlap once it is judged an interruption (`inference/interruption.py:732-733, 1019`), so the allowance can cover more total overlap than that.
- One `v1` request is one prediction, made each time the user pauses for 200 ms or longer.

## License

- Framework code: Apache-2.0 (`LICENSE`; `README.md:335`).
- Turn detection models: LiveKit Model License (`MODEL_LICENSE`; `README.md:335`). The docs say it covers both the text detector and `v1-mini`. The `livekit-local-inference` wheel declares `Apache-2.0 AND LicenseRef-LiveKit-Model` and ships the same `MODEL_LICENSE` text.
- **Two terms matter here** (`MODEL_LICENSE:46-53`):
  1. The models may not be used standalone or with a framework other than LiveKit Agents. Calling `livekit.local_inference.EOT` directly from a benchmark script, or placing it in Pipecat, looks like a breach. Running it inside a LiveKit Agents session fits the wording better.
  2. The models' outputs and results may not be used to improve or develop other models. Do not use them as training labels or to tune another detector.
- This is a reading of the text, not legal advice. The license does not mention benchmarking explicitly.
- Adaptive interruption model: no published weights, and no separate license found.

## What this means for the evaluation

- Leave adaptive interruption out of the local results and record it as "hosted only, not tested". Do not label a VAD-only LiveKit run as adaptive.
- `v1-mini` is a possible extra end-of-turn baseline alongside Smart Turn, if run inside LiveKit Agents and if the license terms are acceptable. It does not compare with an overlap classifier.
- LiveKit accepts a custom `InterruptionDetector` through `turn_handling={"interruption": {"mode": detector}}` (`inference/interruption.py:307-330`). A local overlap detector could be tested in LiveKit's own logic this way. This is a source reading only. **[Corrected]** Conditions: the session still needs a VAD and an STT (or a realtime model with server-side turn detection off), otherwise the instance is ignored with a warning. By default the first 1.0 s of each agent turn uses VAD, not the detector (`backchannel_boundary`; adaptive docs), so set that option deliberately in a test. The options reference lists only `adaptive` and `vad` for `mode`; the instance form is in the source.

LiveKit's own claims for adaptive interruption, not independently checked: 86% precision and 100% recall at 500 ms of overlap, inference in 30 ms or less, and a median of 216 ms of audio to trigger (LiveKit blog, **[Checked]** in the raw page).

## Not verified

- That `v1-mini`, the text model or the bundled VAD run correctly on this Mac, or with networking off. Nothing was run.
- Whether the free Build plan asks for a payment card at sign-up. Searched the pricing page's markdown for card terms; the only match was a billing-method row. No sign-up was attempted.
- Concurrency and requests-per-minute limits for the two hosted models on the Build plan. The quotas page says they exist but gives no numbers in its markdown version.
- The adaptive model's server threshold, size and architecture. The threshold arrives from the server at session start.
- Hindi or Hinglish quality for any of these models. No per-language results were looked up.
- `v1-mini` per-language threshold values. They are inside the compiled library, which was not loaded.
- ~~The PyPI page for `livekit-plugins-silero` 1.9.7.~~ **[Checked]** Now verified; see Versions to pin.
