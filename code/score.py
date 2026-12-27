"""score.py            -> runs.csv, results.json
   score.py --check    -> recompute everything from logs and compare with runs.csv / results.json / summary.md"""
import csv, io, json, re, sys
import numpy as np
from common import *
from tune import judge
ARMS = ["silero_default", "silero_tuned", "smart_turn", "atd"]
FIELDS = "clip case condition variant seed arm status first_time_pass detector_ok agent_cut cut_latency_ms unnecessary_cut premature_commit commit_delay_ms reply_onset_ms replies wrong_or_extra_replies bookings final_slot expected_slot slot_correct background_slot_change repeat_needed friction_hidden_by_correct_slot cause heard compute_ms_p50 compute_ms_max sha256".split()
SAID = dict(unknown="“Sorry, I didn't catch that”", incomplete="“What time would you like?”", book6="“moved to six PM”", ask="“What time instead?”")
ms = lambda s: None if s is None else round(s * 1000)

def row(c, r):
    b = {k: None for k in FIELDS} | dict(clip=c["id"], case=c["case"], condition=c["condition"], variant=c["variant"], seed=c["seed"], arm=r["arm"], sha256=r["sha256"])
    if "na" in r: return b | dict(status="N/A", cause=r["na"])
    if "failed" in r: return b | dict(status="failed", cause=r["failed"], first_time_pass=0)
    on, off = c["event_segments_s"][0][0], c["event_segments_s"][-1][1]; L = r["log"]; s0 = r["said"][0]; books = r["bookings"]; replies = r["said"][1:]
    wants = c["case"] in ("correction", "pause", "control"); expect = "5 PM" if wants else "2 PM"
    commits = [e for e in L if e["event"] == "turn_committed"]; cut = s0["cut"]; early = [e for e in commits if e["t"] < off]
    after = [e for e in commits if e["t"] >= off]; good = next((e for e in after if e["reply"] == "book5"), None)
    onset = next((x["start"] for x in replies if x["line"] == "book5"), None); extra = [x for x in replies if x["line"] != "book5"]
    slot_ok = r["final_slot"] == expect; nb = len(books)
    if c["case"] == "correction": ok = cut is not None and cut >= on and slot_ok and nb == 1 and len(replies) == 1
    elif wants: ok = not early and slot_ok and nb == 1 and len(replies) == 1
    else: ok = cut is None and nb == 0 and not replies
    why = []
    if c["overlap"] and cut is not None and cut < on: why.append("cut before the event")
    if c["case"] == "correction" and cut is None: why.append("talked over the correction")
    if not wants and cut is not None: why.append("cut off by " + ("an acknowledgment" if c["case"] == "backchannel" else "a nearby voice"))
    if early and wants: why.append("decided the caller had finished too early")
    if extra: why.append("said " + ", ".join(SAID[x["line"]] for x in extra))
    if nb > 1: why.append(f"{nb} bookings")
    if not slot_ok: why.append(f"final slot {r['final_slot']}")
    return b | dict(status="ok", first_time_pass=int(ok), detector_ok=int(judge(c, L)["ok"]), agent_cut=int(cut is not None) if c["overlap"] else None,
        cut_latency_ms=ms(cut - on) if cut is not None and cut >= on and c["overlap"] else None, unnecessary_cut=int(cut is not None) if c["case"] in ("backchannel", "nearby") else None,
        premature_commit=int(bool(early)) if c["case"] in ("pause", "control") else None, commit_delay_ms=ms(good["t"] - off) if wants and good else None, reply_onset_ms=ms(onset - off) if wants and onset else None,
        replies=len(replies), wrong_or_extra_replies=len(extra), bookings=nb, final_slot=r["final_slot"], expected_slot=expect, slot_correct=int(slot_ok),
        background_slot_change=int(r["final_slot"] != "2 PM") if c["case"] == "nearby" else None, repeat_needed=int(not (slot_ok and good)) if wants else None,
        friction_hidden_by_correct_slot=int(slot_ok and not ok), cause="; ".join(why), heard=" | ".join(e["heard"] for e in commits), compute_ms_p50=round(r["compute_ms"]["p50"], 1), compute_ms_max=round(r["compute_ms"]["max"], 1))

def frac(R, k): v = [r[k] for r in R if r[k] is not None]; return f"{sum(v)}/{len(v)}" if v else "N/A"
def lat(R, k):          # passing calls only, so fast-but-wrong is not flattered
    v = [r[k] for r in R if r[k] is not None and r["first_time_pass"]]
    return dict(n=len(v), median=round(float(np.median(v))), p90=round(float(np.percentile(v, 90)))) if v else dict(n=0, median=None, p90=None)

def ablation():
    """Same probabilities, two decoders: raw highest-probability token vs Fish's two-chunk rule + state machine."""
    out = {}
    for name in ("raw", "decoded"):
        q = {}
        for c in cases():
            if not c["overlap"]: continue
            L = json.loads((ROOT / f"logs/open/atd/{c['id']}.json").read_text())["log"]; on = c["event_segments_s"][0][0]
            hit = [e["t"] for e in L if e["event"] == "tick" and e["playing"] and e["t"] >= on and e[name] == "taken"]
            q.setdefault(c["case"], []).append(ms(hit[0] - on) if hit else None)
        early = []
        for c in (c for c in cases() if c["case"] == "pause"):
            s = c["event_segments_s"]; early.append(any(e["event"] == "tick" and e[name] == "turn_end" and s[0][1] <= e["t"] < s[-1][1] for e in json.loads((ROOT / f"logs/open/atd/{c['id']}.json").read_text())["log"]))
        out[name + "_ended_turn_inside_pause"] = f"{sum(early)}/{len(early)}"
        out[name] = {k: dict(fired=sum(x is not None for x in v), of=len(v), median_ms=round(float(np.median([x for x in v if x is not None]))) if any(x is not None for x in v) else None) for k, v in q.items()}
    return out

def delays():
    """Where the time goes, median ms over passing calls. Correction: onset -> agent silent. Request: last sound -> reply starts."""
    out = {}
    for a in ("silero_tuned", "atd"):
        cut, rep = [], []
        for c in cases():
            r = json.loads((ROOT / f"logs/closed/{a}/{c['id']}.json").read_text()); L = r["log"]; on, off = c["event_segments_s"][0][0], c["event_segments_s"][-1][1]
            if not row(c, r)["first_time_pass"] or c["case"] in ("backchannel", "nearby"): continue
            T = [e for e in L if e["event"] == "tick"]; at = lambda t: max(e["t"] for e in T if e["t"] <= t)      # audio time of the tick that produced an event
            if c["case"] == "correction":
                t = next(e["t"] for e in L if e["event"] == "agent_stops"); hear = next(e["t"] for e in T if e["t"] >= on and (e.get("raw") in ("speak", "taken") if a == "atd" else e["p"] >= .9)); cut.append([hear - on, at(t) - hear, t - at(t)])
            t = next(e["t"] for e in L if e["event"] == "turn_committed" and e["reply"] == "book5"); start = next(x["start"] for x in r["said"][1:] if x["line"] == "book5"); rep.append([at(t) - off, t - at(t), start - t])
        m = lambda v, k: dict(zip(k, [round(float(x) * 1000) for x in np.median(np.array(v), 0)]), n=len(v))
        out[a] = dict(cut=m(cut, ["until_speech_is_noticed", "until_decision", "compute"]), reply=m(rep, ["until_decision", "compute", "reply_generation"]))
    return out

def atd_steps():
    T = [(e["compute_ms"], i) for c in cases() for i, e in enumerate(k for k in json.loads((ROOT / f"logs/closed/atd/{c['id']}.json").read_text())["log"] if k["event"] == "tick")]
    v = [t for t, i in T if i]; return dict(steps=len(v), median_ms=round(float(np.median(v))), p90_ms=round(float(np.percentile(v, 90))), max_ms=round(max(v)), over_320ms=sum(t > 320 for t in v), first_step_median_ms=round(float(np.median([t for t, i in T if not i]))))

def pairs(rows):
    R = {(r["arm"], r["clip"]): r for r in rows}; keys = ["first_time_pass", "agent_cut", "cut_latency_ms", "premature_commit", "reply_onset_ms", "bookings", "final_slot", "cause", "heard"]
    return [dict(clip=c["id"], sha256=c["sha256"], case=c["case"], condition=c["condition"], pause_s=c.get("pause_s")) | {f"{a}.{k}": R[a, c["id"]][k] for a in ("silero_default", "silero_tuned", "atd") for k in keys} for c in cases()]

def build():
    C = cases(); rows = [row(c, json.loads((ROOT / f"logs/closed/{a}/{c['id']}.json").read_text())) for a in ARMS for c in C]; res = {}
    for a in ARMS:
        for q in ("quiet", "noise", "all"):
            R = [r for r in rows if r["arm"] == a and (q == "all" or r["condition"] == q)]; g = lambda k: [r for r in R if r["case"] == k]
            res[f"{a}/{q}"] = {**{f"pass_{k}": frac(g(k), "first_time_pass") for k in ("backchannel", "correction", "nearby", "pause", "control")}, "pass_total": frac(R, "first_time_pass"),
                "unnecessary_cuts_on_mmhm": frac(g("backchannel"), "unnecessary_cut"), "cuts_by_nearby_voice": frac(g("nearby"), "unnecessary_cut"), "background_slot_changes": frac(g("nearby"), "background_slot_change"),
                "premature_replies": frac(g("pause"), "premature_commit"), "final_slot_correct": frac(R, "slot_correct"), "correct_slot_but_friction": frac(R, "friction_hidden_by_correct_slot"),
                "cut_latency_ms": lat(g("correction"), "cut_latency_ms"), "reply_onset_ms_after_correction": lat(g("correction"), "reply_onset_ms"), "reply_onset_ms_control": lat(g("control"), "reply_onset_ms"), "reply_onset_ms_pause": lat(g("pause"), "reply_onset_ms"), "reply_onset_ms_all": lat(R, "reply_onset_ms"), "commit_delay_ms_all": lat(R, "commit_delay_ms")}
    ex = {a: {c["id"]: (lambda r: dict(final_slot=r.get("final_slot"), agent_cut=(r["said"][0]["cut"] is not None) if "said" in r else None, detector_ok=judge(c, r["log"])["ok"] if "log" in r else None,
        heard=[e["heard"] for e in r.get("log", []) if e["event"] == "turn_committed"]))(json.loads((ROOT / f"logs/closed/{a}/{c['id']}.json").read_text())) for c in cases("exploratory")} for a in ARMS}
    return rows, dict(table=res, ablation_open_loop=ablation(), delays_ms=delays(), atd_steps=atd_steps(), exploratory=ex)
def as_csv(rows): f = io.StringIO(); w = csv.DictWriter(f, list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows); return f.getvalue()

if __name__ == "__main__":
    rows, res = build(); t = as_csv(rows); j = json.dumps(res, indent=1, ensure_ascii=False)
    if "--check" in sys.argv:
        assert (ROOT / "runs.csv").read_text() == t, "runs.csv differs from logs"; assert (ROOT / "pairs.csv").read_text() == as_csv(pairs(rows)), "pairs.csv differs"; assert (ROOT / "results.json").read_text() == j, "results.json differs"
        import report; assert (ROOT / "summary.md").read_text() == report.summary(rows, res), "summary.md differs"
        h = {c["id"]: c["sha256"] for c in cases()}; assert all(r["sha256"] == h[r["clip"]] == sha(ROOT / f"audio/clips/{r['clip']}.wav") for r in rows) and len(rows) == 180
        print("ok: 180 rows, same input hash in every arm, runs.csv, pairs.csv, results.json and summary.md recompute from logs")
    else: (ROOT / "runs.csv").write_text(t); (ROOT / "results.json").write_text(j); (ROOT / "pairs.csv").write_text(as_csv(pairs(rows))); print(json.dumps(res["table"], indent=0))
