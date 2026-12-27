"""confirm.py          -> confirm.json, confirm_runs.csv (second test: 45 fresh clips, frozen settings, config/confirm_protocol.md)
   confirm.py --check  -> recompute both from the logs and re-hash every input clip
Uses score.py unchanged; only the clip list differs. arm "atd_fixed" is Fish's repeat with 142 ms per block."""
import json, sys
from unittest.mock import patch
import score
from common import *

def fixed():
    R = [score.row(c, json.loads((ROOT / f"logs/fixed/atd/{c['id']}.json").read_text())) | dict(arm="atd_fixed") for c in cases("confirm")]; g = lambda k: [r for r in R if r["case"] == k]
    return R, {f"pass_{k}": score.frac(g(k), "first_time_pass") for k in ("backchannel", "correction", "nearby", "pause", "control")} | dict(pass_total=score.frac(R, "first_time_pass"), final_slot_correct=score.frac(R, "slot_correct"),
        cut_latency_ms=score.lat(g("correction"), "cut_latency_ms"), reply_onset_ms_after_correction=score.lat(g("correction"), "reply_onset_ms"), reply_onset_ms_control=score.lat(g("control"), "reply_onset_ms"), reply_onset_ms_pause=score.lat(g("pause"), "reply_onset_ms"), reply_onset_ms_all=score.lat(R, "reply_onset_ms"))

def build():
    with patch.object(score, "cases", lambda split="test": cases("confirm" if split == "test" else split)), patch.object(score, "ablation", dict):   # no detector-only logs here
        rows, res = score.build()
    fr, ft = fixed(); ok = lambda R, a: {r["clip"] for r in R if r["arm"] == a and r["first_time_pass"]}; t, f, x = ok(rows, "silero_tuned"), ok(rows, "atd"), ok(fr, "atd_fixed")
    return rows + fr, dict(table=res["table"], fish_fixed_time=ft, fish_steps_loaded_run=res["atd_steps"], only_tuned_right=sorted(t - f), only_fish_right=sorted(f - t), fish_runs_disagree_on=sorted(f ^ x))

if __name__ == "__main__":
    rows, res = build(); t, j = score.as_csv(rows), json.dumps(res, indent=1, ensure_ascii=False)
    if "--check" in sys.argv:
        assert (ROOT / "confirm_runs.csv").read_text() == t, "confirm_runs.csv differs"; assert (ROOT / "confirm.json").read_text() == j, "confirm.json differs"
        assert all(r["sha256"] == sha(ROOT / f"audio/confirm/{r['clip']}.wav") for r in rows) and len(rows) == 225
        print("ok: second test, 180 rows plus Fish's 45 fixed-time rows, same input hash in every arm, recomputed from logs")
    else: (ROOT / "confirm_runs.csv").write_text(t); (ROOT / "confirm.json").write_text(j)
