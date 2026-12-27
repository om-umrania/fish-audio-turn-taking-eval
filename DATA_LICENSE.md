# Data and audio licence

The synthetic audio (`audio/`), logs (`logs/`, `evidence/`), result tables and written findings are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The code is under MIT (`LICENSE`).

**No real person was recorded.** Every voice is generated:

| Audio | Made with | Model licence |
|---|---|---|
| Caller, nearby and agent speech | [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) | Apache-2.0 |
| “Mm-hm” and “uh-huh” | [Chatterbox Turbo](https://huggingface.co/ResembleAI/chatterbox-turbo) ([MLX conversion](https://huggingface.co/mlx-community/chatterbox-turbo-4bit)), cloned from Kokoro's synthetic voices | MIT (conversion: Apache-2.0) |
| Background noise | Pink noise generated in `code/make_cases.py` | own work |

**Not included, download from the source:** Fish Audio ATD weights and code ([Fish Audio Community License v1.1](https://huggingface.co/fishaudio/realtime1-mini-atd/blob/main/LICENSE)), Smart Turn, Silero, Whisper, Kokoro and Chatterbox weights, and Fish's LibriSpeech sample audio.

The Fish logs are outputs of the Fish model. Its licence does not allow outputs to be used to train or improve other speech or turn-detection models; follow it if you reuse `logs/*/atd`.
