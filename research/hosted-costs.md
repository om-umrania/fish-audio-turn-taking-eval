# Hosted full-system comparators: existence, settings, price

Checked 2026-12-27 against public official pages. No sign-up, login, API call or connected account was used. Prices are USD list prices before tax. Nothing here was tested by calling a service.

**Second check, 2026-12-27:** the 15 main claims were re-read against their cited pages and the arithmetic rerun. Provider list prices and headline totals held. Changes are marked **[CORRECTED]** or **[ADDED]**: ElevenLabs token cost is probably understated, and more of Bolna's model tiers are public than first stated.

## Answer first

All five exist and are documented today. Two names need care:

- "Eleven Realtime v1 Mini" is a real product, ID `eleven_realtime_v1_mini`. It is a tuned cascade, not a single audio model, and is still rolling out per workspace.
- "Qwen-Audio-3.1-Realtime" is a family. The callable IDs are `qwen-audio-3.1-realtime-flash` and `qwen-audio-3.1-realtime-plus`.

No 1-minute billing minimum was found on any provider. The published granularity is per second (Fish; OpenAI GPT-Live, with a 15 s charge at start), per token (OpenAI Realtime, Qwen Realtime) or a 30 s pulse (Bolna). ElevenLabs' rounding rule was not found. The "1-min minimum" column is therefore a hypothetical ceiling.

| Option | 45 calls x 0.5 min (22.5 min) | If a 1-min minimum applied (45 min) | Basis |
|---|---:|---:|---|
| Fish Realtime WebSocket | $0.45 | $0.90 | duration |
| Fish Agents, realtime mode, to 31 Dec 2026 | $0.79 | $1.58 | duration, web call |
| Fish Agents, from 1 Jan 2027 | $1.58 | $3.15 | duration, web call |
| ElevenLabs Realtime v1 Mini | about $1.83; **[ADDED]** about $1.89 at vendor-implied token use | about $3.63; $3.78 | duration + modelled tokens |
| ElevenLabs Realtime v1 Max | about $1.97; **[ADDED]** about $2.29 at vendor-implied token use | about $3.77; $4.59 | duration + modelled tokens |
| OpenAI gpt-realtime-2.1 | about $2.11 | not applicable | modelled tokens |
| OpenAI gpt-realtime-2.1-mini | about $0.59 | not applicable | modelled tokens |
| OpenAI gpt-live-1.2 | $1.13 + backend | $2.25 + backend | duration |
| Qwen 3.1 realtime flash (Singapore) | about $0.05 | not applicable | modelled tokens |
| Qwen 3.1 realtime plus (Singapore) | about $0.38 | not applicable | modelled tokens |
| Bolna Value | $0.90 | $1.80 | duration, 30 s pulse |
| Bolna Standard | $1.35 | $2.70 | duration, 30 s pulse |

**Budget trap:** on a 30 s pulse, a Bolna call of 31 s bills as 60 s. If every nominal half-minute call overruns slightly, the realistic Bolna cost is the right-hand column. Cap calls below 30 s or budget $1.80 / $2.70.

## 1. Fish Audio hosted Realtime1-Mini

- **Exists:** yes. Model `realtime-1-mini`, WebSocket `wss://api.fish.audio/v1/realtime?model=realtime-1-mini`, plus Chat Completions. [F1]
- **Audio:** realtime input is raw PCM16 at 8 to 48 kHz, or G.711 mu-law / A-law at 8 kHz. [F1] Default input and output are PCM 24 kHz. [F2]
- **Tools:** JSON-schema function calling; a forced `tool_choice` behaves as `auto`. [F1]
- **Turn-taking:** the model decides by default. Only `eagerness`, `create_response` and `interrupt_response` apply. `threshold` and `silence_duration_ms` are ignored, whatever VAD `type` is sent. `auto`, `medium` and `high` eagerness are documented as the same behaviour; only `low` waits longer. `turn_detection: null` gives manual turns. [F1][F2]
- **Evaluation relevance:** the hosted API has an error code `atd_unavailable`, described as turn detection being unavailable. [F2] This suggests a separate ATD component behind the service. It does not prove that component is the same build or configuration as the open Realtime1-Mini-ATD weights: not verified.
- **Language caveat:** Fish says the model has been evaluated on English calls only. [F2]
- **Price:** $1.20 per session hour, from `session.created` to close, silence included, rounded up to the next second. [F2][F3]
- **Alternative, Fish Agents realtime mode:** $0.035/min through 31 Dec 2026, then $0.07/min, billed per second; phone adds $0.01/min. The agent's turn-taking settings are kept but not used in realtime mode, so the raw WebSocket is the better comparator. [F4][F5]

## 2. ElevenLabs agents and Eleven Realtime v1 Mini

- **Exists:** yes, under that exact name. ID `eleven_realtime_v1_mini`; sibling `eleven_realtime_v1_max`. Available in ElevenAgents and through an OpenAI-compatible Realtime API over WebSocket. [E1]
- **Availability caveat:** rollout is gradual. A workspace without it gets an error when setting `realtime_model`. [E2] Whether any particular workspace has it was not checked.
- **Architecture:** ElevenLabs describes it as cascaded, with distinct models tuned together. [E1]
- **Audio, Realtime API:** `audio/pcm` at 24000 Hz only, or `audio/pcmu` (8 kHz), for input and output. [E3]
- **Audio, ElevenAgents WebSocket:** listed formats include PCM 8, 16, 22.05, 24, 44.1 and 48 kHz and mu-law 8 kHz. [E4]
- **Tools:** supported on both models; Max is recommended for multi-step tool use. [E1]
- **Turn-taking, Realtime API schema:** `type` (`semantic_vad` default, or `server_vad`), `eagerness` (`low`/`medium`/`high`, default `medium`), `create_response`, `interrupt_response`, `threshold`, `prefix_padding_ms`, `silence_duration_ms`, `turn_timeout`. [E3] The schema lists them; whether each changes behaviour is not verified.
- **Turn-taking, ElevenAgents:** `turn_eagerness` (`patient`/`normal`/`eager`), `turn_timeout` (1 to 30 s), soft timeout, interruptions, interruption ignore terms. [E5] These still apply in Realtime mode. [E2]
- **Price:** $0.08/min connected audio plus tokens: Mini $0.20 in / $6.00 out per 1M; Max $1.80 / $9.00. Above the concurrency limit, $0.16/min. [E6] ElevenAgents uses the same $0.08/min plus tokens. [E1][E7] Telephony is billed at cost. [E7]
- **Included minutes:** the ElevenAgents free plan lists 15 min and 4 concurrent calls [E7], less than the 22.5 min needed.
- **Silence:** ElevenAgents silent periods are billed at 5% of the per-minute rate. [E8] The trigger length was not verified, so no discount is applied here.

## 3. OpenAI Realtime, current models

- **Exists:** `gpt-realtime-2.1` and `gpt-realtime-2.1-mini` are the current speech-to-speech Realtime models with reasoning and tools. [O1][O2] `gpt-realtime-1.5` is also still in the catalogue. [O1]
- **Do not build on:** `gpt-realtime` and `gpt-realtime-mini` (shutdown 20 Jan 2027) or `gpt-realtime-2` (1 Jun 2027). [O3]
- **Separate full-duplex line:** `gpt-live-1.2` and `gpt-live-1.1`, on a different endpoint (`v1/live/sessions`). [O1][O4]
- **Audio:** PCM16 mono 24 kHz, or G.711 `audio/pcmu` / `audio/pcma`. [O5][O6]
- **Tools:** function calling on both lines. [O2][O4]
- **Turn-taking, Realtime:** `server_vad` (default) with `threshold`, `prefix_padding_ms`, `silence_duration_ms`; the documented example uses 0.5 / 300 / 500. `semantic_vad` with `eagerness` `low`/`medium`/`high`/`auto`. Both take `create_response` and `interrupt_response`. VAD can be turned off. [O7] This is the broadest documented set of turn controls among the native speech models here.
- **Turn-taking, GPT-Live:** `speech_eagerness` `low`/`medium`/`high`, fixed at session start. [O8]
- **Price per 1M tokens:** [O9]

| Model | Audio in | Audio cached | Audio out | Text in | Text out |
|---|---:|---:|---:|---:|---:|
| gpt-realtime-2.1 | $32 | $0.40 | $64 | $4 | $24 |
| gpt-realtime-2.1-mini | $10 | $0.30 | $20 | $0.60 | $2.40 |

- **Token rule:** user audio is 1 token per 100 ms, assistant audio 1 per 50 ms. The whole conversation is resent each response, and VAD filters out empty audio. Input transcription is billed separately. [O10]
- **GPT-Live price:** $0.05/min active, $0.02/min standby, per second, plus backend model and tools. [O9] A WebRTC session bills 15 s at initialisation, credited against its running time. [O10]

## 4. Qwen-Audio-3.1-Realtime

- **Exists:** yes, as `-flash` and `-plus`, with prices listed for Singapore and China (Beijing). [Q1][Q2] No other region was listed on those two pages.
- **Audio:** in PCM 16 kHz 16-bit mono; out PCM 24 kHz 16-bit mono. [Q3] No G.711 option was found, so phone audio would need conversion.
- **Tools:** function calling on both. [Q1][Q2] Search summaries of an OpenRouter listing say Flash takes no tools; Alibaba's own page says it does, and is followed here.
- **Turn-taking:** `server_vad`, `smart_turn`, `smart_turn_v2` (recommended), or push-to-talk. [Q1][Q3] `threshold` (-1.0 to 1.0, default 0.5) applies to all three automatic modes; `silence_duration_ms` (200 to 6000, default 800) only to `server_vad`. [Q3]
- **Name clash:** Qwen `smart_turn` is Alibaba's own mode name. No link to Pipecat Smart Turn was found; do not merge them in results.
- **Languages:** the guide's list for 3.1 does not include Hindi. [Q3]
- **Price per 1M tokens, Singapore:** flash $0.23 text in, $0.93 audio in, $0.70 text out, $1.87 audio out; plus $0.80 / $6.40 / $6.40 / $24. When audio is output, its accompanying text is not charged. [Q1][Q2]
- **Token rule:** 12.5 tokens per second of audio. **[ADDED]** Audio under 1 second is counted as 1 second. User audio is rebilled as context each turn; model audio is billed once, and only its text is carried forward. [Q4]
- **Free quota:** 1M tokens for each 3.1 model, Singapore only, 90 days. [Q4]

## 5. Bolna hosted platform

- **Exists:** yes. The transcriber, LLM and voice together set one rate per agent. [B1]
- **Rates:** Value $0.04/min (1.5c voice agent + 0.5c telephony + 2c platform). Standard $0.06/min (3.5c + 0.5c + 2c). One Standard model moves the whole agent to Standard. Any model on neither list, or your own provider key, makes the whole agent usage-based. [B1]
- **Telephony:** included for calls in India on Bolna's Plivo and Vobiz numbers; other calls cost extra. [B1]
- **Billing:** per pulse, "such as 30 seconds", with a started pulse billed in full. **[ADDED]** A docs screenshot of the agent cost panel also shows a 30 s pulse for both the voice/telephony and platform parts. [B12] Busy and no-answer calls are free. [B1]
- **Credit:** $5 on signup; pay-as-you-go top-ups start at $10. [B2]
- **Internal conflict:** the pricing page lists telephony and platform as included, while its FAQ says they are added per minute. [B2] The docs' cent-by-cent split [B1] supports "included" and is used here.

| Transcriber option | Rate evidence | Turn controls |
|---|---|---|
| Deepgram `nova-3`, `nova-2` | Shown as Value in a docs screenshot [B3] | Endpointing slider + linear delay |
| Deepgram Flux | Rate tier not public | `eot_threshold`, `eot_timeout_ms`, `eager_eot_threshold` [B4] |
| Syl (Bolna's own) | Rate tier not public | `vad_threshold` 0.3 to 0.7 (default 0.5), `silence_duration_ms` 200 to 700 (default 500) [B5] |
| ElevenLabs, Gladia, OpenAI, Gemini | Rate tier not public | Endpointing slider + linear delay |
| Azure, AssemblyAI, Sarvam, Smallest, Soniox | Rate tier not public | Provider decides the end of turn; linear delay still applies |

Transcriber list: [B6]. Endpointing and linear delay behaviour: [B7]. The engine tab also sets how many words count as an interruption. [B7]

- The screenshot is a snapshot; Bolna says the lists change and the dashboard holds the current ones. [B1] It pairs Nova with `gpt-6-luna` or `gpt-4o-mini`, and `bulbul:v3` or `eleven_flash_v2_5`, all as Value. [B3]
- A separate "preferred models" list (Nova, Azure, Sarvam, Scribe, `stt-rt-v5`) applies only to accounts on a preferred price, not to Value/Standard accounts. [B8] Do not use it to infer tiers.
- **Tools:** supported on both the standard pipeline and speech-to-speech agents. [B9]
- **Speech-to-speech:** OpenAI Realtime (default `gpt-realtime-2.1`, semantic or server VAD exposed) and Gemini Live. [B9][B10] The flat-rate tier for these was not found. A speech-to-speech model makes a preferred-price account usage-based. [B1]
- **Audio:** examples show `wav` for telephony input/output [B9] and `linear16` for the Deepgram transcriber [B11]. A full format list was not found.

## Arithmetic

Duration: 45 x 0.5 = 22.5 min = 1,350 s. With a 1-minute minimum: 45 x 1 = 45 min = 2,700 s.

| Item | 22.5 min | 45 min |
|---|---|---|
| Fish WebSocket | 22.5/60 x 1.20 = 0.45 | 45/60 x 1.20 = 0.90 |
| Fish Agents, promo | 22.5 x 0.035 = 0.7875 | 45 x 0.035 = 1.575 |
| Fish Agents, standard | 22.5 x 0.07 = 1.575 | 45 x 0.07 = 3.15 |
| ElevenLabs connection | 22.5 x 0.08 = 1.80 | 45 x 0.08 = 3.60 |
| GPT-Live active | 22.5 x 0.05 = 1.125 | 45 x 0.05 = 2.25 |
| Bolna Value | 45 x 1 pulse x 0.02 = 0.90 | 45 x 2 pulses x 0.02 = 1.80 |
| Bolna Standard | 45 x 1 pulse x 0.03 = 1.35 | 45 x 2 pulses x 0.03 = 2.70 |

### Token model (my assumption, not a vendor figure)

Each 30 s call has 3 exchanges of 5 s caller + 5 s agent; 600 tokens of instructions and tool definitions; 15 text tokens per utterance; no caching, reasoning tokens, tool calls or separate transcription.

**OpenAI**, per call:
- Audio in: caller 50 tokens and agent 100 tokens per exchange, history resent: 50 + 200 + 350 = 600
- Text in: 600 + 615 + 630 = 1,845
- Audio out: 3 x 100 = 300. Text out: 3 x 15 = 45
- 2.1: (600x32 + 1,845x4 + 300x64 + 45x24) / 1M = $0.04686; x 45 = **$2.11**
- 2.1-mini: (600x10 + 1,845x0.60 + 300x20 + 45x2.40) / 1M = $0.013215; x 45 = **$0.59**

**Qwen, Singapore**, per call:
- Audio in: 62.5 + 125 + 187.5 = 375. Text in: 1,845. Audio out: 3 x 62.5 = 187.5
- flash: (375x0.93 + 1,845x0.23 + 187.5x1.87) / 1M = $0.001124; x 45 = **$0.05**
- plus: (375x6.40 + 1,845x0.80 + 187.5x24) / 1M = $0.008376; x 45 = **$0.38**

**ElevenLabs**, per call (text tokens only, since the system is cascaded):
- In: 615 + 645 + 675 = 1,935. Out: 45
- Mini: (1,935x0.20 + 45x6) / 1M = $0.000657; x 45 = $0.03; + 1.80 = **$1.83**; + 3.60 = $3.63
- Max: (1,935x1.80 + 45x9) / 1M = $0.003888; x 45 = $0.17; + 1.80 = **$1.97**; + 3.60 = $3.77
- **[ADDED] Cross-check against ElevenLabs' own estimates [E6]:** the top plan lists 12,375 min of Speech Engine ($0.08/min, no token charge), about 11,794 min of Mini and about 9,714 min of Max. If all three draw on the same credit (12,375 x 0.08 = $990; an inference, not stated), tokens add about $0.0039/min (Mini) and $0.0219/min (Max). Over 22.5 min that is $0.09 and $0.49, against $0.03 and $0.17 modelled here. Prefer $1.89 and $2.29 for budgeting. The page says these minutes assume typical token usage.

Longer prompts, tool calls and reasoning raise the token figures; caching lowers them. A per-call minimum does not apply to purely token-billed services.

## Not verified

- **ElevenLabs rounding or minimum per call.** Checked API pricing, agents pricing, the Realtime docs, the cost guide and the agents overview. The cached-input token rate, which the docs mention, was also not captured.
- **Bolna's current full Value and Standard lists.** The docs point to the dashboard, which needs a login. **[CORRECTED]** The first version said only the Value list was public. Other docs screenshots also show LLM tiers: `gpt-4.1-mini` is Standard, while `gpt-4.1` and `gpt-5` are usage-based. [B12][B13] No screenshot checked shows a Standard transcriber or voice.
- **Bolna usage-based price per transcriber.** Not found on the pricing pages.
- **Bolna web-call billing.** Docs offer a browser web call, but the pages checked do not say whether the 0.5c telephony part is dropped or whether the pulse is the same.
- **Bolna pulse length for a given pay-as-you-go account.** Docs use 30 s as an example; only the Pilot plan states 30 s outright. [B2] **[ADDED]** The cost-panel screenshot shows 30 s, but not which plan that account was on. [B12]
- **Whether Fish's hosted turn detector matches the open ATD weights.**
- **Actual access, latency and behaviour of any service.** Nothing was called.

## Sources

Fish
- [F1] https://docs.fish.audio/features/fish-realtime.md
- [F2] https://docs.fish.audio/api-reference/endpoint/websocket/realtime.md
- [F3] https://docs.fish.audio/developer-guide/models-pricing/pricing-and-rate-limits.md
- [F4] https://docs.fish.audio/agents/pricing.md
- [F5] https://docs.fish.audio/agents/build/realtime-mode.md

ElevenLabs
- [E1] https://elevenlabs.io/docs/overview/capabilities/eleven-realtime.md
- [E2] https://elevenlabs.io/docs/eleven-agents/customization/realtime-models.md
- [E3] https://elevenlabs.io/docs/eleven-agents/api-reference/conversations/create-client-secret.md
- [E4] https://elevenlabs.io/docs/eleven-agents/api-reference/eleven-agents/websocket.md
- [E5] https://elevenlabs.io/docs/eleven-agents/customization/conversation-flow.md
- [E6] https://elevenlabs.io/pricing/api
- [E7] https://elevenlabs.io/pricing/agents
- [E8] https://elevenlabs.io/docs/eleven-agents/customization/llm/optimizing-costs.md

OpenAI
- [O1] https://developers.openai.com/api/docs/models.md
- [O2] https://developers.openai.com/api/docs/models/gpt-realtime-2.1.md and https://developers.openai.com/api/docs/models/gpt-realtime-2.1-mini.md
- [O3] https://developers.openai.com/api/docs/deprecations.md
- [O4] https://developers.openai.com/api/docs/models/gpt-live-1.2.md
- [O5] https://developers.openai.com/api/docs/guides/realtime-conversations.md
- [O6] https://developers.openai.com/api/reference/resources/realtime/client-events.md
- [O7] https://developers.openai.com/api/docs/guides/realtime-vad.md
- [O8] https://developers.openai.com/api/docs/guides/live-conversations.md
- [O9] https://developers.openai.com/api/docs/pricing.md
- [O10] https://developers.openai.com/api/docs/guides/voice-latency-cost.md

Alibaba Cloud
- [Q1] https://www.alibabacloud.com/help/en/model-studio/qwen-audio-3-1-realtime-flash (updated 7 Dec 2026)
- [Q2] https://www.alibabacloud.com/help/en/model-studio/qwen-audio-3-1-realtime-plus (updated 4 Dec 2026)
- [Q3] https://www.alibabacloud.com/help/en/model-studio/qwen-audio-realtime-user-guides
- [Q4] https://www.alibabacloud.com/help/en/model-studio/model-pricing

Bolna
- [B1] https://www.bolna.ai/docs/pricing/call-pricing.md
- [B2] https://www.bolna.ai/pricing
- [B3] https://mintcdn.com/bolna-54a2d4fe/A6qFV2hQDGgoI4ta/images/pricing/account-pricing.png (screenshot embedded in B1)
- [B4] https://www.bolna.ai/docs/deepgram-flux.md
- [B5] https://www.bolna.ai/docs/syl-transcriber.md
- [B6] https://www.bolna.ai/docs/speech-to-text.md
- [B7] https://www.bolna.ai/docs/agent-setup/engine-tab.md
- [B8] https://www.bolna.ai/docs/pricing/preferred-models.md
- [B9] https://www.bolna.ai/docs/speech-to-speech.md
- [B10] https://www.bolna.ai/docs/openai-realtime.md
- [B11] https://www.bolna.ai/docs/deepgram-transcriber.md
- [B12] https://mintcdn.com/bolna-54a2d4fe/A6qFV2hQDGgoI4ta/images/pricing/agent-cost-breakdown.png (screenshot embedded in https://www.bolna.ai/docs/agent-setup/overview.md)
- [B13] https://mintcdn.com/bolna-54a2d4fe/A6qFV2hQDGgoI4ta/images/pricing/llm-picker.png (same page)

