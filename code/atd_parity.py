"""Does the Mac port reproduce Fish's own reference outputs? Writes evidence/atd_parity.json."""
import json, time, resource, platform, torch, transformers
import numpy as np
from common import *
from detectors import atd_engine
t0 = time.time(); e = atd_engine(); load_s = time.time() - t0
import quickstart as q
from audio_mel import chunk_available_at_samples as need
ex = MODELS / "atd/examples"; out = dict(device="mps", dtype=str(e.dtype), torch=torch.__version__, transformers=transformers.__version__, macos=platform.mac_ver()[0], load_s=round(load_s, 1), runs=[])
rows_all = {}
for wav, fx, pre in (("sample_speech.wav", "reference_chunks_preroll4.jsonl", 4), ("sample_speech.wav", "reference_chunks_preroll0.jsonl", 0), ("sample_multiturn.wav", "reference_chunks_multiturn_reset.jsonl", None)):
    ref = q._load_jsonl(ex / fx)
    st = [r["state"].endswith("playing|>") for r in ref]      # reply spans and reset thresholds (soft 40, hard 50) are inferred from the fixture rows
    if pre is None: pre = 4; e._soft_reset, e._hard_reset = 40, 50
    e.preroll_chunks = pre; e.reset(); pcm = q.load_wav_16k(ex / wav); fed = 0; rows = []; ms = []
    for k in range(len(ref)):
        r = e.step(pcm[fed:need(k)], playing=st[k]); fed = need(k); ms.append(r.step_ms)
        rows.append(dict(chunk=r.chunk, engine_chunk=r.engine_chunk, ctx_chunk=r.ctx_chunk, t_end_s=r.t_end_s, state=r.state, raw=r.raw_token, aggregated=r.aggregated_token, decoded=r.decoded_token,
            aggregator_rule=r.aggregator_rule, state_machine_rule=r.state_machine_rule, reset_reason=r.reset_due.reason if r.reset_due else None, probs=dict(zip(e.turn_names, r.probs)), logits=dict(zip(e.turn_names, [round(v, 5) for v in r.logits]))))
    ok, s = q.verify_against_fixture(rows, ex / fx)
    out["runs"].append(dict(fixture=fx, official_tolerance_pass=ok, step_ms_p50=float(np.percentile(ms, 50)), step_ms_p90=float(np.percentile(ms, 90)), step_ms_max=max(ms), **s))
out["mps_allocated_gb"] = round(torch.mps.current_allocated_memory() / 2**30, 2); out["mps_driver_gb"] = round(torch.mps.driver_allocated_memory() / 2**30, 2)
(ROOT / "evidence/atd_parity.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
