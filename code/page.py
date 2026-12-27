"""page.py [CLIP ARM ARM]  -> results.html, and evidence/mismatch.png for one captured pair
   page.py --site          -> site/ (index.html + compressed audio), ready for static hosting. Everything reads only the logs. Without --site, the page shows recordings from audio/calls, which run.py writes."""
import json, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from common import *
import confirm, score

NAMES = {"silero_default": "Silero, stock settings", "silero_tuned": "Silero, tuned", "smart_turn": "Smart Turn v3.2", "atd": "Fish ATD (open, 320 ms)"}
CASES = {"backchannel": ("“Mm-hm”", "keep talking"), "correction": ("“Wait, after four”", "stop, book 5 PM once"), "nearby": ("Someone nearby: “make it six”", "ignore it"),
         "pause": ("“Can you move it to … after four?”", "wait for the end"), "control": ("Clear request", "book 5 PM")}
def env(x, n=520): m = len(x) // n; return [round(float(v), 3) for v in np.abs(x[:m * n]).reshape(n, m).max(1)]
def folder(a, cid): return "fixed" if a == "atd" and cid.startswith("c_") else "closed"
def log(a, cid): return json.loads((ROOT / f"logs/{folder(a, cid)}/{a}/{cid}.json").read_text())

def data():
    """Clips of both tests. Fish's second-test calls come from the fixed-time repeat: the planned run was slowed by other apps."""
    rows, res = score.build(); R = {(r["arm"], r["clip"]): r for r in rows + [r | dict(arm="atd" if r["arm"] == "atd_fixed" else r["arm"]) for r in confirm.build()[0] if r["arm"] != "atd"]}; out = []
    for c in sorted(cases("confirm") + cases(), key=lambda c: c["condition"] == "noise"):
        d = dict(id=c["id"], test=2 if c["id"].startswith("c_") else 1, case=c["case"], cond=c["condition"], v=c["variant"], voice=c["caller_voice"], dur=c["duration_s"], ev=c["event_segments_s"], env=env(load(ROOT / c["file"])), runs={})
        for a in score.ARMS:
            r, w = log(a, c["id"]), R[a, c["id"]]
            if "log" not in r: d["runs"][a] = dict(na=1, why=w["cause"]); continue
            T = [e for e in r["log"] if e["event"] == "tick"]
            lane = [e["decoded"] for e in T] if a == "atd" else [round(e["p"], 2) for e in T][::3]
            d["runs"][a] = dict(ok=w["first_time_pass"], why=w["cause"], said=[[s["line"], round(s["start"], 2), round(s["cut"] or s["end"], 2), int(s["cut"] is not None)] for s in r["said"]], slot=r["final_slot"], lane=lane,
                heard=[[e["t"], e["heard"]] for e in r["log"] if e["event"] == "turn_committed"], cut=w["cut_latency_ms"], reply=w["reply_onset_ms"])
        out.append(d)
    return out, res["table"]

REPO = "https://github.com/om-umrania/fish-audio-turn-taking-eval"
PICKS = [("silero_default", "c_backchannel_quiet_1", "atd", "“Mm-hm” stops the agent", "Stock Silero halts mid-sentence. Fish carries on."),
         ("silero_tuned", "c_nearby_quiet_3", "atd", "A bystander changes the booking", "Even tuned, Silero moves the delivery to 6 PM on someone else's words."),
         ("atd", "c_correction_quiet_1", "silero_tuned", "A correction handled well", "Both stop, then book 5 PM once. Fish replies sooner."),
         ("atd", "pause_quiet_5", "silero_tuned", "Fish answers too early", "Its fixed timer ends the turn just as the caller resumes."),
         ("silero_tuned", "c_correction_noise_4", "atd", "Everyone stops, nobody understands", "In noise the transcriber hears “Wade after Ford”. No booking is made."),
         ("smart_turn", "c_pause_quiet_1", "atd", "Smart Turn jumps in", "It hears “Can you move it to…” as a finished request.")]

def page(site=False):
    import report; D, T = data(); trade = report.trade(*score.build()); L = json.loads((ROOT / "cases.json").read_text())["agent_lines"]; F = report.findings()
    t = (ROOT / "code/template.html").read_text()
    blob = json.dumps(dict(clips=D, table=T, confirm=json.loads((ROOT / "confirm.json").read_text()), names=NAMES, cases=CASES, lines=L, findings=F, trade=trade, picks=PICKS, repo=REPO, audio=["audio", "m4a"] if site else ["site/audio", "m4a"]), ensure_ascii=False).replace("</", "<\\/")
    out = ROOT / ("site/index.html" if site else "results.html"); out.parent.mkdir(exist_ok=True); out.write_text(t.replace("/*DATA*/null", blob)); print(out.name, out.stat().st_size // 1024, "KB")
    if site:
        jobs = []       # AAC plays in every browser; the lossless files stay in audio/calls
        for d in D:
            for a in (a for a, r in d["runs"].items() if "na" not in r):
                m = ROOT / f"site/audio/{a}/{d['id']}.m4a"; m.parent.mkdir(parents=True, exist_ok=True)
                jobs.append(["ffmpeg", "-loglevel", "error", "-y", "-i", ROOT / f"audio/calls/{a}{'_fixed' * (folder(a, d['id']) == 'fixed')}/{d['id']}.flac", "-c:a", "aac", "-b:a", "48k", "-movflags", "+faststart", m])
        with ThreadPoolExecutor(6) as ex: list(ex.map(lambda j: subprocess.run(j, check=True), jobs))
        (ROOT / "site/vercel.json").write_text(json.dumps(dict(headers=[dict(source="/(.*)", headers=[dict(key="X-Content-Type-Options", value="nosniff"), dict(key="Referrer-Policy", value="no-referrer")]), dict(source="/audio/(.*)", headers=[dict(key="Cache-Control", value="public, max-age=31536000, immutable")])]), indent=1))

def png(cid, a="silero_default", b="atd"):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    c = next(k for k in cases() if k["id"] == cid); x = load(ROOT / c["file"]); L = json.loads((ROOT / "cases.json").read_text())["agent_lines"]
    ink, sub, bg = "#191919", "#666666", "#ffffff"; plt.rcParams.update({"font.family": "Helvetica Neue", "font.size": 12}); lo, hi = c["agent_start_s"] - .4, c["duration_s"] - .5
    fig, ax = plt.subplots(3, 1, figsize=(12, 6.75), sharex=True, gridspec_kw=dict(height_ratios=[1, 1, 1], hspace=.55), facecolor=bg); t = np.arange(len(x)) / SR
    ax[0].plot(t[::8], x[::8], color="#257de0", lw=.6); ax[0].set_ylim(-.35, .35); ax[0].set_title("Caller microphone (identical file for both)", loc="left", color=ink, fontsize=13)
    s0, s1 = c["event_segments_s"][0][0], c["event_segments_s"][-1][1]; ax[0].text(s0, .39, "", color=ink)
    ax[0].annotate(CASES[c["case"]][0], ((s0 + s1) / 2, .2), ((s0 + s1) / 2, .27), ha="center", color=ink, fontweight="bold")
    for k, m in ((1, a), (2, b)):
        r = log(m, cid); w = score.row(c, r); ax[k].set_ylim(0, 1); ax[k].set_title(f"{NAMES[m]}:  " + ("handled correctly" if w["first_time_pass"] else w["cause"]), loc="left", color=ink, fontsize=13)
        for s in r["said"]:
            e = s["cut"] or s["end"]; ax[k].barh(.5, e - s["start"], left=s["start"], height=.5, color="#00b894" if s["cut"] is None else "#f47230", edgecolor=bg, linewidth=2)
            txt = L[s["line"]] if s["line"] != "offer" else ("agent cut off" if s["cut"] else "agent finishes its sentence"); ax[k].text(s["start"] + .12, .5 if s["line"] == "offer" else .1, txt, va="center", color="#0b0b0b" if s["line"] == "offer" else ink, fontsize=11)
        ax[k].text(hi, .9, f"final slot {r['final_slot']}", ha="right", color=sub)
    for q in ax:
        q.axvspan(s0, s1, color="#257de0", alpha=.1, lw=0); q.set_yticks([]); q.set_xlim(lo, hi); [q.spines[k].set_visible(False) for k in ("top", "right", "left")]; q.spines["bottom"].set_color("#c2c2c2"); q.tick_params(colors=sub)
    ax[2].set_xlabel("seconds into the call", color=sub); fig.text(.125, .005, f"Real run logs, clip {cid}. Synthetic voices, mock booking agent. Not Fish Audio's full hosted agent.", color=sub, fontsize=10)
    fig.savefig(ROOT / "evidence/mismatch.png", dpi=150, bbox_inches="tight", facecolor=bg); print("evidence/mismatch.png", cid)

if __name__ == "__main__":
    if "--site" in sys.argv: page(site=True)
    else:
        if len(sys.argv) > 1: png(*sys.argv[1:])
        page()
