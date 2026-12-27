"""Post-hoc, descriptive: every Silero grid setting scored on the TEST clips (it sees the answers, so it is an upper bound, not a fair arm)."""
import itertools, json
from multiprocessing import Pool
import tune
from common import *
def init(p): tune.P = p; tune.C = cases("test")      # spawned workers must see the test clips
if __name__ == "__main__":
    tune.C = cases("test"); p = [tune.probs(c) for c in tune.C]
    G = list(itertools.product([.3, .5, .6, .7, .8, .9], [.1, .2, .3, .4, .5, .6, .7, .8, .9, 1.0, 1.1], [.3, .5, .7, .9, 1.1, 1.3, 1.5, 1.7, 1.9, 2.1], [.1, .2, .3]))
    with Pool(3, init, (p,)) as pool: R = pool.map(tune.one, G, chunksize=16)
    show = lambda r: dict(threshold=r[0][0], min_speech_s=r[0][1], hangover_s=r[0][2], gap_s=r[0][3], correct=r[1], of=45, barge_delay_s=round(r[2], 2), commit_delay_s=round(r[3], 2), per_case=r[4])
    R.sort(key=lambda r: (-r[1], r[2] + r[3])); front = {}
    for h in sorted({g[2] for g in G}): front[h] = show(next(r for r in R if r[0][2] == h))
    (ROOT / "evidence/silero_oracle.json").write_text(json.dumps(dict(note=__doc__, best=show(R[0]), best_per_hangover=front), indent=1)); print(json.dumps(show(R[0]))); [print(h, v["correct"], v["per_case"], v["commit_delay_s"]) for h, v in front.items()]
