# Fish Audio open stack: minimum environment and rental cost

Checked 2026-12-27. Prices are USD list prices before tax. No model was run, and nothing was rented.

A second pass on 2026-12-27 reopened the cited sources. Its changes are marked [CORRECTED] or [CHECK NOTE].

**Short answer**
- Detector only: one CUDA GPU with bf16 support and 10 GB plus 0.7 GB per call. A 24 GB card is comfortable. One hour lists at $0.27 to $1.29.
- Full agent: two GPUs, 96 GB or more for the agent model. 45 calls of an **assumed** 5 minutes, one at a time, with a 10-minute first start, cost about **$21** on 2x RTX PRO 6000 or **$59 to $70** on 2x B200.
- Fish Audio publishes no quantized version of these three models. Community MLX and GGUF versions exist for all three; all are unofficial.

Code references are to github.com/fishaudio/fish-realtime at commit 1fc6fb57a3d67ac55423e769ca99df3e19705880:
- [R] = https://github.com/fishaudio/fish-realtime/blob/1fc6fb57a3d67ac55423e769ca99df3e19705880/realtime/README.md
- [D] = https://github.com/fishaudio/fish-realtime/blob/1fc6fb57a3d67ac55423e769ca99df3e19705880/realtime/atd_server/README.md

## 1. The three models

| | realtime1-mini-atd (detector) | realtime1-mini-thinker (agent) | s2-pro (speech) |
|---|---|---|---|
| Revision read | b7cab5a63786c04922603a924af77d9888cb0bed | 1c9938023555d4a0758b87103767b0de1907edc7 | 1de9996b6be38b745688de084d87a5633f714e4e |
| Parameters (HF metadata) | 4.86 B, bf16 | 36.17 B, bf16 | 4.56 B, bf16 |
| Whole repo download | 9.75 GB | 72.36 GB | 11.01 GB, of which codec.pth 1.87 GB |
| Documented GPU memory | 10 GB + 0.7 GB per call [D L9]; card: ~9.3 GiB for one instance | 66 GB of weights, so 96 GB or more [R L33] | 8 GB of weights [R L34]; no total VRAM figure |
| Hardware named by Fish Audio | H200 (card); B200 for 12 calls [D L72] | B200 (card, earlier checkpoint) | H200 (card) |
| Streaming audio | In: PCM16 little-endian, 16 kHz, mono, any piece size, silence included, not normalised [D L31-32]. Out: one JSON message per 320 ms [D L37] | In: 16 kHz, 128-bin log-mel (card); WAV `input_audio` parts over HTTP [R L92]. Out: text | Out: the reference server treats it as 44.1 kHz (realtime/fish_duplex/tts.py L23) and resamples |
| License | Fish Audio Community License v1.1 (weights); card says inference code is Apache-2.0 | Fish Audio Community License v1.1 | Fish Audio **Research** License (7 March 2026) |

Sources: https://huggingface.co/fishaudio/realtime1-mini-atd , https://huggingface.co/fishaudio/realtime1-mini-thinker , https://huggingface.co/fishaudio/s2-pro ; sizes from https://huggingface.co/api/models/fishaudio/realtime1-mini-atd?blobs=true (same path for the other two).

The full agent server takes and sends 24 kHz PCM or 8 kHz G.711 over WebSocket [R L61]. The client must stream continuously, silence included [R L109-110].

**Size mismatches in the sources**
- Thinker: 72.34 GB of weight files is 67.4 GiB; the README says 66 GB. Probably GiB versus GB plus parts not loaded, but that is an inference.
- s2-pro: the README says 8 GB; the two weight files are 9.12 GB and the codec another 1.87 GB. Plan for about 11 GB.

### Licenses in practice
- **Community License v1.1** (detector, agent, repo): free for research and non-commercial use, and "evaluation and testing" is named as an example of non-commercial purpose. Commercial use is free only while annual revenue is under USD 500,000, and offering a hosted service needs a separate license. https://huggingface.co/fishaudio/realtime1-mini-atd/blob/main/LICENSE
- **Research License** (s2-pro): any commercial use needs a separate license, with no revenue allowance. https://huggingface.co/fishaudio/s2-pro/blob/main/LICENSE.md
- So the full stack is only as permissive as s2-pro. A detector-only evaluation does not touch s2-pro.
- The model and repo copies of v1.1 are dated 11 and 14 December 2026 and differ as files. I did not compare them clause by clause.

## 2. Minimum environment

### Detector only
- One CUDA GPU with bf16, Python 3.10 or newer (card), 10 GB + 0.7 GB per call.
- The server's default is `--max-sessions 12`, reserved at start (realtime/atd_server/server.py L171): 10 + 12 x 0.7 = **18.4 GB**. That does not fit a 16 GB card.
  - **[CHECK NOTE 2026-12-27]** the sources disagree on the per-call figure: the README says 0.7 GB [D L9], the help text on the cited server.py L171 says 0.6 GB. With 0.6 the default comes to 10 + 12 x 0.6 = 17.2 GB, still too much for 16 GB. The sums here use the higher README figure.
- On 16 GB, lower it: 4 calls = 12.8 GB; 8 calls = 15.6 GB, which leaves almost nothing spare.
- Avoid Turing-generation cards (T4, Quadro RTX 6000, V100 is older still): NVIDIA lists bf16 arithmetic for compute capability 8.x and up. https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/compute-capabilities.html (read through search results, not opened in full)
- Speed on a 16 to 24 GB card is undocumented; Fish Audio only reports 12 real-time calls on a B200 [D L72]. For recorded audio this affects run time, not results: time is counted in samples, and a recording may be sent at once [D L67-68].

### Full agent
- GPU 0: agent model alone, 96 GB or more. GPU 1: detector and s2-pro together [R L33-34, L42-52].
- s2-pro must be capped (`mem_fraction_static 0.5` in the example), or its cache takes the memory and the detector fails [R L34-35, L52].
- Fish Audio ran this on B200s with 12 calls at once, about the limit for the speech GPU. All three fit on one GPU, but do not keep up with that many calls [R L35-36]. For one call at a time a single large GPU may be enough; that is undocumented.
- 2x RTX PRO 6000 (96 GB) is my lower-cost reading of "96 GB or more", not a layout Fish Audio reports testing. Support for it: the vLLM-Omni config for this model says it is tuned for one 96 GB GPU and names the RTX PRO 6000. https://github.com/vllm-project/vllm-omni/blob/v0.36.0rc1/vllm_omni/deploy/fish_omni_thinker.yaml (tag commit 41a7bb9b387121555e34ec764d1bdcc6474eab35)
- GPU 1 need not be 96 GB on paper, but no minimum is documented.
- **The README's install note is out of date.** It says to install from pull request 12270 until released [R L73-79]. That was merged on 2026-12-15 (https://github.com/vllm-project/vllm-omni/pull/12270) and is in pre-release v0.36.0rc1 of 2026-12-26 (https://github.com/vllm-project/vllm-omni/releases/tag/v0.36.0rc1). **[CORRECTED 2026-12-27]** PyPI also has 0.36.0rc1, uploaded 2026-12-26 (https://pypi.org/pypi/vllm-omni/0.36.0rc1/json); 0.34.0 is only the latest **stable** version, which a plain `pip install` picks. So the model support can be had from PyPI by naming the version: `vllm-omni==0.36.0rc1` (install not tried). No stable release contains it yet, so the README's "until it is released" still holds for stable versions; what is outdated is that the pull request is still open work. This file previously said PyPI was still at 0.34.0.
- Disk: 9.75 + 72.36 + 11.01 = **93.1 GB** for the models alone.

### Start-up times
- Agent model, first start: ten minutes or more, and it needs a CUDA toolkit. Later starts: two to three minutes [R L89-90]. The example allows up to 1,500 s = 25 min [R L46].
- Detector and s2-pro: no start-up time documented.
- Download time: not documented. At an assumed 1 Gbit/s, 93.1 GB x 8 / 1 = 745 s = 12.4 min.

## 3. List prices

| Provider | GPU | Price | Billing |
|---|---|---|---|
| Runpod Secure Cloud | RTX A5000 24 GB | $0.27/h | per second |
| Runpod Secure Cloud | RTX 3090 24 GB | $0.50/h | per second |
| Runpod Secure Cloud | L4 24 GB | $0.69/h | per second |
| Runpod Secure Cloud | RTX 4090 24 GB | $0.89/h | per second |
| Runpod Secure Cloud | RTX PRO 6000 96 GB | $2.69/h | per second |
| Runpod Secure Cloud | B200 180 GB | $8.99/h | per second |
| Lambda | A10 24 GB | $1.29/h | per minute |
| Lambda | 2x B200 180 GB | $7.89/GPU/h | per minute |
| Modal | L4 | $0.000206/s = $0.742/h | per second, CPU and memory extra |
| Modal | A10 | $0.000275/s = $0.990/h | same |
| Modal | RTX PRO 6000 | $0.000942/s = $3.391/h | same |
| Modal | B200 | $0.002081/s = $7.492/h | same |

- Runpod: https://www.runpod.io/pricing . Community Cloud prices were not shown there.
- Lambda: https://lambda.com/pricing (plus tax); minute billing: https://docs.lambda.com/public-cloud/billing/
- Modal: https://modal.com/pricing . CPU $0.0000131/core/s, memory $0.00000222/GiB/s. Non-preemptible execution costs 3x and region selection 1.15 to 1.75x. The Starter plan includes $30 a month of credits.

## 4. Cost estimates

### Detector only, 1 hour
Cost = hourly price x hours. The 1.25 h column adds an **assumed** 15 minutes for install, the 9.75 GB download and start-up, because none of these is documented.

| GPU | 1 h | 1.25 h |
|---|---|---|
| Runpod RTX A5000 | $0.27 | $0.34 |
| Runpod L4 | $0.69 | $0.86 |
| Runpod RTX 4090 | $0.89 | $1.11 |
| Lambda A10 | $1.29 | $1.61 |
| Modal L4, GPU only | $0.74 | $0.93 |

Modal extra, for an assumed 4 cores and 32 GiB: (4 x 0.0000131 + 32 x 0.00000222) x 3600 = $0.44/h.

### Full agent, 45 calls
Call length is **not given in the task or the repo**, so it is the main unknown. Hours = (start-up + 45 x minutes per call / calls at once) / 60, and cost = hours x price of both GPUs.

Two-GPU hourly prices: Runpod 2x RTX PRO 6000 = 2 x 2.69 = $5.38. Runpod 2x B200 = 2 x 8.99 = $17.98. Lambda 2x B200 = 2 x 7.89 = $15.78. Modal 2x B200 = 2 x 0.002081 x 3600 = $14.98.

| Scenario | Time | Runpod 2x PRO 6000 | Runpod 2x B200 | Lambda 2x B200 | Modal 2x B200, GPU only |
|---|---|---|---|---|---|
| 3 min calls, one at a time, 10 min start | 10 + 135 = 145 min = 2.417 h | $13.00 | $43.45 | $38.13 | $36.21 |
| **5 min calls, one at a time, 10 min start** | 10 + 225 = 235 min = 3.917 h | **$21.07** | **$70.42** | **$61.80** | **$58.68** |
| Same, 25 min start (the timeout) | 25 + 225 = 250 min = 4.167 h | $22.42 | $74.92 | $65.75 | $62.43 |
| 10 min calls, one at a time, 10 min start | 10 + 450 = 460 min = 7.667 h | $41.25 | $137.85 | $120.98 | $114.87 |
| 5 min calls, 12 at once (4 rounds), 10 min start | 10 + 20 = 30 min = 0.5 h | $2.69 | $8.99 | $7.89 | $7.49 |

- **[CHECK NOTE 2026-12-27]** 10 minutes is the README's lower bound for the first start ("ten minutes or more" [R L89-90]), so the 10-minute rows are low-end figures; the 25-minute row shows the example's timeout.
- The 12-at-once row is documented only on B200; the PRO 6000 figure there is arithmetic, not a claim that it keeps up.
- Add the model download at 1 Gbit/s (12.4 min): $1.11 on 2x PRO 6000, $3.72 on Runpod 2x B200, $3.27 on Lambda, $3.10 on Modal.
- Each later restart adds 2 to 3 minutes: up to $0.27 on 2x PRO 6000 and $0.90 on Runpod 2x B200.
- Not included: installing two serving stacks, debugging, failed calls, storage, tax, and any paid simulated caller or judge model.

## 5. Quantized, MLX and GGUF versions

**Official:** none found for these three models. The fishaudio account lists 13 models; the only quantized one is drama-3-int4, a different speech model. https://huggingface.co/api/models?author=fishaudio&limit=100

**Community, all UNOFFICIAL.** Their speed and accuracy figures are the authors' own claims, not checked here.

| Model | Repo | Format | Weights | Author's claim |
|---|---|---|---|---|
| Detector | https://huggingface.co/nocooo/realtime1-mini-atd-mlx-8bit | MLX, 8-bit backbone, bf16 encoder | 5.09 GB | 133 of 133 chunks match the reference; 28.9 ms (median) per 320 ms chunk and 5.20 GiB peak on an M5 Max; the original on Apple's PyTorch backend takes ~126 ms and ~19.6 GiB |
| Detector | https://huggingface.co/Jmica/Fish-Realtime1-Mini-ATD-GGUF-audiocpp | GGUF Q8_0, needs audio.cpp | 6.38 GB | none noted |
| Detector | https://huggingface.co/abhinand/Fish-Realtime1-Mini-ATD-INT4-Sparse | PyTorch INT4, CUDA or ROCm | 3.15 GB | 107 of 107 decoded decisions match (106 of 107 raw, on one sample file); 4.3 to 4.5 GiB VRAM |
| Detector | https://huggingface.co/GerdaML/Kova-ATD-Compact-4bit-MLX | MLX 4-bit | only a 0.37 GB encoder file is over 50 MB | card not read |
| Agent | https://huggingface.co/ggml-org/Realtime1-Mini-Thinker-GGUF | GGUF | Q4_K_M 20.56 GB, Q8_0 36.92 GB, plus audio part 0.7 to 1.3 GB | card not read |
| Agent | https://huggingface.co/pratikgx/realtime1-mini-thinker-mlx-4bit | MLX 4-bit | about 20.8 GB | card not read |
| Speech | https://huggingface.co/ggml-org/s2-pro-GGUF | GGUF | Q8_0 4.29 GB plus 2.05 GB | card not read |
| Speech | https://huggingface.co/mlx-community/fish-audio-s2-pro-8bit | MLX 8-bit | 4.85 GB plus codec 1.87 GB | card not read |
| All three | https://huggingface.co/Cheolhwilee/realtime-mlx-4bit | MLX 4-bit | about 28.4 GB | card not read |

Hugging Face lists many more for the agent and s2-pro (NVFP4, EXL3, bitsandbytes, other GGUF and MLX); these are the most relevant, not all. Search: https://huggingface.co/models?other=base_model:quantized:fishaudio/realtime1-mini-atd

**For a no-spend evaluation:** the MLX detector is the route that needs no rental. Report it as an unofficial 8-bit conversion, and run its reference-chunk check first. Results from it are not results of the official weights.

## 6. Not verified
- Call length for the 45 calls. Searched the repo's README files for one; none given.
- Whether the detector keeps up in real time on any 16 to 24 GB card, or the full agent on RTX PRO 6000.
- Start-up time of the detector and s2-pro, and real download speeds.
- s2-pro's total VRAM, and the smallest workable second GPU.
- That the RTX A5000, L4, A10 and RTX 3090/4090 each support bf16: inferred from their generation, no per-card NVIDIA page opened.
- GPU availability, Runpod Community Cloud prices, and whether Runpod or Modal offers two RTX PRO 6000 in one machine. Modal's GPU guide confirms up to 8 B200 per container but gives no limit for the PRO 6000 (https://modal.com/docs/guide/gpu).
- Community versions: no weights downloaded or run.
