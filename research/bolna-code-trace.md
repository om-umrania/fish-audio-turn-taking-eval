# Bolna turn-taking: code trace

Accessed 2026-12-27. Read-only. Nothing was run against Bolna, no model was loaded, no account or MCP tool was used. Everything about behaviour below is **code reading, not a test result**.

## Short answer

- The open repo has no local turn detector. Barge-in is a **word-count and exact-phrase test on ASR text**, not an audio or intent decision.
  - **[Correction, checker pass 2026-12-27]** Two limits on that line. (1) It covers the transcriber, LLM and TTS pipeline only. Speech-to-speech agents (`bolna/s2s`) are cut by the **provider's audio VAD**, and the word gate is not consulted: [task_manager.py:10604-10618](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L10604-L10618), [openai_realtime_s2s.py:321-328](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/s2s/openai_realtime_s2s.py#L321-L328). (2) There is a small in-process **energy-based voice tracker**. It never triggers barge-in, but it helps decide when to force-close a stuck turn (section 3).
- The gate has **two different defaults**, depending on how the agent is built: interrupt on **2 or more words** (threshold 1) through the server's config model, or **4 or more words** (threshold 3) when `task_config` is omitted, as in the Python `Assistant` class. The hosted API documents a third: threshold 2, so 3 or more words.
- Nothing in the gate knows who is speaking or whether the words answer the agent. A nearby person saying "make it six" goes through the same test as the caller.
- When a short utterance is rejected, it is dropped completely: no pause, no history entry, no LLM call. At threshold 2 or above, "Five instead" is lost this way.
- Deepgram Flux support is present. A client for Syl (Bolna's in-house ASR with server-side Silero VAD) is present; the Syl server, its model and the VAD itself are not in this repo.

## 1. Source and pin

- Repo: https://github.com/bolna-ai/bolna, `master`, commit `7378438b6d82353883565b56942066b409d6ee42` (2026-12-25), shallow clone. Latest release at access time: 0.11.140 (https://api.github.com/repos/bolna-ai/bolna/releases/latest). `pyproject.toml` at this commit still says 0.11.101, so identify the code by SHA, not version.
- Official: Bolna's own docs link this repo under "Open source" (https://www.bolna.ai/docs/developer-resources/overview.md). The repo's homepage field is https://www.bolna.ai and it is not a fork (https://api.github.com/repos/bolna-ai/bolna). GitHub's `is_verified` flag for the org is false (https://api.github.com/orgs/bolna-ai), so the evidence is the docs link, not a GitHub badge.
- The README says the hosted APIs and dashboard are built on this repo but are closed source: [README.md:42-52](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/README.md?plain=1#L42-L52).

## 2. Path of one utterance

1. Transcriber adapter puts packets on a queue: `speech_started`, `interim_transcript_received`, `eager_end_of_turn`, `turn_resumed`, `transcript` (final), `speech_ended`.
2. `TaskManager._listen_transcriber` consumes them: [task_manager.py:6945-7320](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L6945-L7320).
3. `InterruptionManager` answers the two gate questions: [interruption_manager.py:114-149](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/interruption_manager.py#L114-L149).
4. On barge-in, `__cleanup_downstream_tasks` clears playback, TTS and the LLM task: [task_manager.py:3663-3753](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L3663-L3753).
5. An accepted final reaches `_handle_transcriber_output`, is added to history and starts the LLM: [task_manager.py:6685-6788](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L6685-L6788).
6. `__process_output_loop` holds, sends or discards reply audio: [task_manager.py:9588-9700](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L9588-L9700).

`speech_started` alone never interrupts. It only maintains a flag about the welcome message: [task_manager.py:6969-6975](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L6969-L6975). **Words must arrive before anything stops.**

## 3. Transcriber adapters

Registry of 14 providers: [providers.py:114-129](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/providers.py#L114-L129). Default is Deepgram `nova-2` with `endpointing` 500: [models.py:436-447](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/models.py#L436-L447).

### Deepgram Nova (default)

- Connection asks for `vad_events`, `endpointing`, `interim_results=true` and `utterance_end_ms`: [deepgram_transcriber.py:166-175](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/deepgram_transcriber.py#L166-L175). `utterance_end_ms` is 1000 when `endpointing` is under 1000: [deepgram_transcriber.py:60](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/deepgram_transcriber.py#L60).
- `filler_words=true` is sent for English: [deepgram_transcriber.py:209-210](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/deepgram_transcriber.py#L209-L210). `punctuate` and `smart_format` are not sent; diarization is commented out: [deepgram_transcriber.py:169](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/deepgram_transcriber.py#L169).
- Interim text is the current Deepgram segment only: [deepgram_transcriber.py:846-847](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/deepgram_transcriber.py#L846-L847). Final text accumulates all finalised segments: [deepgram_transcriber.py:849-851](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/deepgram_transcriber.py#L849-L851). So the interim word count can restart within one long utterance, while the final count covers all of it.
- A final is emitted on `speech_final` ([deepgram_transcriber.py:864-920](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/deepgram_transcriber.py#L864-L920)) or, failing that, `UtteranceEnd` ([deepgram_transcriber.py:931-990](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/deepgram_transcriber.py#L931-L990)). A 1.2 s interim timeout is the backstop (**[Correction, checker pass 2026-12-27]** not a fixed 1.2 s: it is polled once a second and also needs 0.6 s without voiced frames, or 3 s past the timeout, [base_transcriber.py:229-237](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/base_transcriber.py#L229-L237)): [deepgram_transcriber.py:136](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/deepgram_transcriber.py#L136), [deepgram_transcriber.py:457-477](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/deepgram_transcriber.py#L457-L477).

### Deepgram Flux: PRESENT

- Any model name starting `flux-` uses the v2 endpoint and its own receiver: [deepgram_transcriber.py:141-142](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/deepgram_transcriber.py#L141-L142), [deepgram_transcriber.py:235-240](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/deepgram_transcriber.py#L235-L240), [deepgram_transcriber.py:286](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/deepgram_transcriber.py#L286), [deepgram_transcriber.py:1023](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/deepgram_transcriber.py#L1023).
- Defaults: `eot_threshold` 0.7, `eot_timeout_ms` 500: [constants.py:111-113](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/constants.py#L111-L113). **Eager end-of-turn is off unless `eager_eot_threshold` is set**: [deepgram_transcriber.py:145-147](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/deepgram_transcriber.py#L145-L147). The constant 0.5 for it exists but is not applied by the adapter constructor.
- `StartOfTurn` text is passed on immediately as an interim, so it can trip the gate: [deepgram_transcriber.py:1043-1071](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/deepgram_transcriber.py#L1043-L1071). `EndOfTurn` becomes the final: [deepgram_transcriber.py:1134-1195](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/deepgram_transcriber.py#L1134-L1195).
- Trailing punctuation is stripped from the text; internal punctuation and capitals are kept: [deepgram_transcriber.py:1034](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/deepgram_transcriber.py#L1034). This matters for the phrase rule in section 4.
- `endpointing` is not sent to Flux: [deepgram_transcriber.py:235-243](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/deepgram_transcriber.py#L235-L243).

### Syl / Silero-style VAD: CLIENT PRESENT, SERVER AND VAD ABSENT

- Provider `bolna` maps to `RealtimeTranscriber`: [providers.py:127](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/providers.py#L127), [enums.py:99-100](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/enums.py#L99-L100). Bolna's docs name the model `syl` under that provider: https://www.bolna.ai/docs/syl-transcriber.md.
- A config comment says Syl's threshold is a Silero speech probability, range 0.3 to 0.7, with end-of-turn silence 200 to 700 ms and a server default of 500: [models.py:422-433](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/models.py#L422-L433).
- The adapter only sends `server_vad` settings over a websocket at `REALTIME_TRANSCRIBER_URL`: [realtime_transcriber.py:59](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/realtime_transcriber.py#L59), [realtime_transcriber.py:85-99](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/realtime_transcriber.py#L85-L99). It turns eager end-of-turn on: [realtime_transcriber.py:36-37](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/realtime_transcriber.py#L36-L37).
- A case-insensitive search of the package for `silero`, `onnx` and `smart turn` found **no in-process neural VAD or turn model** (**[Correction, checker pass 2026-12-27]** was "no in-process VAD"; see the next bullet); the one Silero hit is the comment above. `onnxruntime` is listed at [requirements.txt:16](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/requirements.txt#L16) but no package file mentions it.
- **[Correction, checker pass 2026-12-27]** The search terms missed an energy detector. The base transcriber marks each caller frame voiced or not from its level against a noise floor: [base_transcriber.py:191-227](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/base_transcriber.py#L191-L227). It is used to force-finalise a stuck turn and to timestamp speech for latency records: [base_transcriber.py:229-237](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/base_transcriber.py#L229-L237), [base_transcriber.py:269-283](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/base_transcriber.py#L269-L283). No use of it was found in the interruption gate.
- The agent's generic `endpointing` never changes Syl's silence window: [realtime_transcriber.py:88-89](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/realtime_transcriber.py#L88-L89).
- Consequence for barge-in: Syl can only interrupt mid-speech if its server sends partial-text events ([realtime_transcriber.py:258-268](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/realtime_transcriber.py#L258-L268)). Whether the server sends them during speech is **not verified**. If it does not, a barge-in waits for the final.

Other adapters rely on the provider's own endpointing too: for example ElevenLabs ([elevenlabs_transcriber.py:46-49](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/elevenlabs_transcriber.py#L46-L49)) and OpenAI server VAD ([openai_transcriber.py:47-48](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/openai_transcriber.py#L47-L48)).

## 4. The interruption gate

### Rule

While agent audio is playing and the welcome message has finished:

- **Interrupt** if `word_count > threshold` **or** the whole stripped transcript is in the phrase set: [interruption_manager.py:122-132](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/interruption_manager.py#L122-L132).
- **Drop a final** if `word_count <= threshold` **and** it is not in the phrase set: [interruption_manager.py:142-149](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/interruption_manager.py#L142-L149).

It is strictly *greater than*: threshold 1 needs two words.

Words are counted by splitting on single spaces (each Chinese character counts as a word): [utils.py:73-78](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/helpers/utils.py#L73-L78). "mm-hm" is one word; "mm hm" is two.

For interims the gate also counts as "playing" when a reply is still being prepared: [task_manager.py:7027-7033](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L7027-L7033). For finals it does not: [task_manager.py:7188-7195](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L7188-L7195).

### Defaults

| Route | Words threshold | Needs to interrupt | `incremental_delay` | Evidence |
|---|---|---|---|---|
| Agent built with a `task_config` object, e.g. `POST /agent` in the quickstart server | 1 | 2+ words | 900 ms | [models.py:1248-1251](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/models.py#L1248-L1251), [quickstart_server.py:59-62](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/local_setup/quickstart_server.py#L59-L62) |
| `task_config` omitted, e.g. the `Assistant` class | 3 | 4+ words | 100 ms | [task_manager.py:1155-1157](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L1155-L1157), [task_manager.py:1046](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L1046), [assistant.py:42-43](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/assistant.py#L42-L43), [models.py:1284](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/models.py#L1284) |
| Hosted API schema (documentation only) | 2 | 3+ words | 400 ms | https://www.bolna.ai/docs/api-reference/agent/v3/create.md |

Why omission differs: the field's default is a bare `dict()`, which Pydantic does not validate. A six-line Pydantic 2.13.3 replica of that pattern gave `{}` when omitted and filled defaults when `{}` was passed. This checked the library behaviour, not Bolna itself. The sample payload in API.md does pass a `task_config` ([API.md:61-63](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/API.md?plain=1#L61-L63)), so it lands on the first row.

Graph agents can override the threshold per node: [models.py:922-923](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/models.py#L922-L923), [task_manager.py:1732-1740](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L1732-L1740).

### Phrase list

26 entries, hardcoded and English only: [constants.py:267-294](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/constants.py#L267-L294)

`stop, quit, bye, wait, no, wrong, incorrect, hold, pause, break, cease, halt, silence, enough, excuse, hold on, hang on, cut it, that's enough, shush, listen, excuse me, hold up, not now, stop there, stop speaking`

Despite the name `ACCIDENTAL_INTERRUPTION_PHRASES`, these are phrases that **do** interrupt. There is no list of backchannels such as "mm-hm" or "okay"; those are filtered by length alone.

The match is whole-string and **case-sensitive**: only `.strip()` is applied ([interruption_manager.py:128-131](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/interruption_manager.py#L128-L131)). So:

- "wait" matches. "Wait", "wait," and "wait after four" do not.
- The hosted docs say stop words always pause the agent whatever the threshold (https://www.bolna.ai/docs/agent-setup/engine-tab.md). This open code does not do that for a capitalised or longer phrase that stays under the threshold.

### Threshold 0

Interims never interrupt ([interruption_manager.py:125-126](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/interruption_manager.py#L125-L126)), and a repo test describes this as disabling barge-in. But the final-side rule has no such exemption: any non-empty final has more than 0 words, so it is accepted, and `_handle_transcriber_output` then clears playback because audio is in flight ([task_manager.py:6732-6753](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L6732-L6753)). By reading, 0 delays the cut to the end of the caller's turn rather than preventing it. Not tested.

**[Correction, checker pass 2026-12-27]** Interims at 0 are not inert. While audio plays they reach the last branch, which marks the caller as speaking, so reply audio **not yet sent** is held (`WAIT`); audio already sent keeps playing: [task_manager.py:7080-7091](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L7080-L7091), [interruption_manager.py:95-99](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/interruption_manager.py#L95-L99). And if a reply is pending but not yet playing, any interim word inside the `incremental_delay` window cancels it, because the word count is above 0: [task_manager.py:7049-7079](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L7049-L7079). By reading, not tested.

### What happens to rejected speech

- Interim: logged and skipped; `callee_speaking` is not set, so audio is not even paused: [task_manager.py:7080-7088](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L7080-L7088).
  - **[Correction, checker pass 2026-12-27]** True while audio is playing. If a reply is only being prepared, a below-threshold interim takes the earlier branch, marks the caller as speaking and holds that reply: [task_manager.py:7049-7053](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L7049-L7053).
- Final: skipped before history or the LLM: [task_manager.py:7190-7201](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L7190-L7201).
- **Timing edge:** the final's check uses the playing flag at that moment. The flag clears when the last audio chunk is acknowledged ([default.py:261-273](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/input_handlers/default.py#L261-L273)). If the agent finishes before the final arrives, the same short utterance becomes a normal user turn.

### Other guards

- The welcome message cannot be interrupted: [task_manager.py:6992-6996](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L6992-L6996), [task_manager.py:6697-6705](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L6697-L6705).
- Barge-in is deferred while a tool call is in flight, and ignored during a transfer: [task_manager.py:7023-7025](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L7023-L7025), [task_manager.py:7206-7209](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L7206-L7209), [task_manager.py:5729-5735](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L5729-L5735).
- A repeat of the last user turn within 2 s of its end is treated as an ASR re-delivery: [task_manager.py:7004-7019](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L7004-L7019), [constants.py:117](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/constants.py#L117).

## 5. Delay and endpointing

| Setting | Default | What it does in code |
|---|---|---|
| `transcriber.endpointing` | 500 ms ([models.py:442](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/models.py#L442)) | Sent to Nova: [deepgram_transcriber.py:172](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/deepgram_transcriber.py#L172). The Nova class's own fallback is 400: [deepgram_transcriber.py:49](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/deepgram_transcriber.py#L49) |
| `incremental_delay` | 900 or 100 ms (table above) | After an accepted final, reply audio waits until this long has passed, once history has more than 2 messages: [interruption_manager.py:101-110](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/interruption_manager.py#L101-L110) |
| Extra delay after a final | `max(endpointing - incremental_delay, 0)` = 0 at 500/900 | [interruption_manager.py:505-511](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/interruption_manager.py#L505-L511). That call also clears the interim timer, so by reading this value has no effect until another interim resets it: [interruption_manager.py:487-496](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/interruption_manager.py#L487-L496) |
| Settle window | 0.7 s | One regeneration for finals that overlap an active reply; skipped for Deepgram: [constants.py:161-168](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/constants.py#L161-L168), [task_manager.py:6784-6788](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L6784-L6788) |
| Stuck gate release | 2.0 s | Held audio ships if the caller is marked speaking but no new words arrive: [constants.py:170-172](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/constants.py#L170-L172), [task_manager.py:9684-9694](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L9684-L9694) |
| `interruption_backoff_period` | 100 | Declared at [models.py:1252](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/models.py#L1252); the only other mention is a commented-out line, [task_manager.py:1163](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L1163). **No effect** |

At the config-model defaults on Nova, once history has more than 2 messages, the earliest reply audio is about 500 ms (endpointing) + 900 ms (delay, measured from arrival of the final) after speech stops. LLM and TTS work runs inside that 900 ms. This is arithmetic from the settings, excluding network and ASR time.

**[Correction, checker pass 2026-12-27]** This said "after the opening turns". The count includes the system prompt and the welcome message ([conversation_history.py:25-43](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/helpers/conversation_history.py#L25-L43), [task_manager.py:9615-9620](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L9615-L9620)), so with both present the caller's **first** turn already makes 3 and the hold applies from the first reply.

If the caller resumes inside the `incremental_delay` window before audio plays, and says more words than the threshold, the pending reply is cancelled: [task_manager.py:7049-7079](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L7049-L7079).

## 6. Playback cancellation

Order in `__cleanup_downstream_tasks`: stop the in-flight LLM response → `output.handle_interruption()` → `synthesizer.handle_interruption()` → trim history to what was heard → invalidate all pending sequence ids → cancel output, LLM, eager and synthesizer tasks → empty the output queue → start a new output loop. [task_manager.py:3663-3753](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L3663-L3753)

| Output handler | Message sent | Evidence |
|---|---|---|
| Twilio | `{"event":"clear","streamSid":...}` | [twilio.py:25-30](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/output_handlers/telephony_providers/twilio.py#L25-L30) |
| Plivo | `{"event":"clearAudio","streamId":...}` | [plivo.py:23-28](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/output_handlers/telephony_providers/plivo.py#L23-L28) |
| Vobiz | `{"event":"clearAudio","streamId":...}` | [vobiz.py:23-28](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/output_handlers/telephony_providers/vobiz.py#L23-L28) |
| Exotel | `{"event":"clear","stream_sid":...}` | [exotel.py:24-29](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/output_handlers/telephony_providers/exotel.py#L24-L29) |
| SIP trunk (Asterisk) | `FLUSH_MEDIA`, local queue emptied | [sip_trunk.py:307-329](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/output_handlers/telephony_providers/sip_trunk.py#L307-L329) |
| FreeSWITCH | `{"type":"killAudio"}` | [freeswitch.py:120-136](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/output_handlers/telephony_providers/freeswitch.py#L120-L136) |
| Default websocket | `{"data":null,"type":"clear"}` | [default.py:55-61](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/output_handlers/default.py#L55-L61) |

- TTS cancellation varies: Cartesia sends a context cancel ([cartesia_synthesizer.py:125-134](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/synthesizer/cartesia_synthesizer.py#L125-L134)), Deepgram sends `Clear` ([deepgram_synthesizer.py:109-114](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/synthesizer/deepgram_synthesizer.py#L109-L114)), and the base class does nothing ([base_synthesizer.py:130-131](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/synthesizer/base_synthesizer.py#L130-L131)).
- Late audio from the cut reply is discarded because its sequence id is no longer valid: [interruption_manager.py:91-93](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/interruption_manager.py#L91-L93).
- There is **no resume**: the code cancels the reply. The nearest thing to a pause is `WAIT`, which holds chunks not yet sent.

## 7. Paper walk-through (code reading, NOT a test result)

Setup: agent audio is playing, welcome is finished, no tool call is running, and the final arrives while audio is still playing. Transcripts are **assumed**; real ASR may differ. "Config default" is threshold 1; "omitted" is threshold 3.

Two ASR facts shape the result. Deepgram lists "mhmm" as a one-word filler (https://developers.deepgram.com/docs/filler-words), and `punctuate` is off by default (https://developers.deepgram.com/docs/punctuation), so Nova text is expected to be lower case. Deepgram's Flux examples show a capitalised first word and punctuation (https://developers.deepgram.com/docs/flux/state).

| Input | Likely text | Config default (1) | `task_config` omitted (3) |
|---|---|---|---|
| "mm-hm" | `mhmm` / `mm-hm` (1 word) | Ignored; agent keeps talking; not in history | Same |
| "mm-hm", split by ASR | `mm hm` (2 words) | **Agent is cut off**; "mm hm" sent to the LLM as a turn | Ignored |
| "Wait, after four" on Nova | `wait after four` (3 words) | **Interrupts**: at "wait" if an interim is exactly that, otherwise at the second word | Interrupts only if an interim is exactly `wait`. Otherwise 3 is not more than 3: **ignored and lost** |
| "Wait, after four" on Flux | `Wait, after four` | **Interrupts** at the second word. `Wait` misses the lower-case phrase | **Ignored and lost** |
| "Five instead" | 2 words | **Interrupts** at the second word; correction reaches the LLM | **Ignored and lost** |
| Nearby person: "make it six" | 3 words, if the ASR picks it up | **Interrupts** at the second word; stored as the caller's turn and sent to the LLM | Ignored, but only because it is short |

Reading across the rows:

- **"Five instead" and "make it six" cannot be separated by any threshold in the right direction.** The real correction is shorter than the bystander's phrase, so any value that blocks "make it six" also blocks "Five instead".
- After an interruption, the same utterance's final is no longer checked as a false interruption (the playing flag is already false, [task_manager.py:7046](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L7046)), so it is appended and answered.
- At the hosted schema default of 2, the same reading gives: "mm-hm" ignored even when split; "Wait, after four" interrupts at the third word (sooner on an exact `wait` interim); "Five instead" **lost**; "make it six" **interrupts**. That is the worst pairing for a correction versus a bystander, but it assumes hosted uses this gate unchanged, which is not verified.

### Speaker handling

No diarization, speaker verification or target-speaker step was found in the package. The only near matches are optional provider settings: AssemblyAI `voice_focus` ([models.py:412-413](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/models.py#L412-L413)) and OpenAI `noise_reduction`, off by default ([models.py:463](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/models.py#L463), [openai_transcriber.py:235-236](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/transcriber/openai_transcriber.py#L235-L236)).

## 8. Where the hosted product could differ

The hosted layer is closed source, so an evaluation of this repo is not an evaluation of hosted Bolna.

| Area | Open code | Hosted documentation |
|---|---|---|
| Interruption threshold | 1 or 3 | Default 2 (https://www.bolna.ai/docs/api-reference/agent/v3/create.md) |
| `incremental_delay` | 900 or 100 ms | Default 400 (same page) |
| `endpointing` | 500 ms | API schema 500 (same page); the Deepgram page says 250 (https://www.bolna.ai/docs/deepgram-transcriber.md). The docs disagree with each other |
| Default ASR model | `nova-2` | `nova-3` recommended (same Deepgram page) |
| Flux `eot_timeout_ms` | 500 | 1 s shown as default (https://www.bolna.ai/docs/deepgram-flux.md) |
| Noise cancellation | No implementation found | Off by default; 85% when switched on (https://www.bolna.ai/docs/agent-setup/call-tab.md) |
| Response-rate presets | No `response_rate` in the package; other names not searched | Presets tune latency automatically; exact values not verified (https://www.bolna.ai/docs/agent-setup/engine-tab.md) |
| Syl | Client only | Hosted model with Silero-style settings (https://www.bolna.ai/docs/syl-transcriber.md) |
| Stop words | Exact lower-case whole string | "Always" pauses, per the engine page |

Self-hosted Deepgram endpoints ([models.py:450-453](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/models.py#L450-L453)) and per-node thresholds can also change behaviour in either version.

**For the evaluation:** record the threshold, `incremental_delay`, ASR provider and model with every Bolna result. "Bolna default" is not one configuration.

## 9. Not verified

- Real ASR output for the four phrases, including whether Nova-2 lower-cases them or Flux emits "mm-hm" at all. No audio was run.
- Runtime behaviour of the gate, including the threshold-0 reading. The repo's tests were read, not run.
- Which commit or fork the hosted service runs, and whether it changes the gate or phrase list.
- Syl server internals: whether it sends partial text during speech, and its Silero version. Looked in this repo and the Syl docs page.
- The values behind the hosted response-rate presets. The engine page does not list them.
- PyPI's `bolna` metadata, as extra proof of ownership: the response did not parse as downloaded and it was not pursued.
- Speech-to-speech agents (`bolna/s2s`) use a separate path and were not fully traced (**[Correction, checker pass 2026-12-27]** only the barge-in trigger was checked; see Short answer). Adapters other than Deepgram and the Bolna/Syl client were only skimmed.

## 10. Checker pass (2026-12-27)

A second reader reopened the cited code at the pinned SHA and the hosted docs pages, and tried to disprove 14 headline claims. No headline number or cited line was found wrong. Corrections above are marked in place: speech-to-speech scope, the energy tracker, the force-finalise timing, when the 900 ms hold starts, threshold 0, and rejected interims while a reply is pending.

- Challenge that failed: `interim_transcript_len += ...` looks as if words add up across interims. It is reset to 0 for every message ([task_manager.py:6966](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L6966), [task_manager.py:7001](https://github.com/bolna-ai/bolna/blob/7378438b6d82353883565b56942066b409d6ee42/bolna/agent_manager/task_manager.py#L7001)), so each interim is counted alone.
- Not done: the gate functions were not executed. An attempt to run that one file on the example phrases was blocked by the session's permission check, so section 7 is still code reading only.
