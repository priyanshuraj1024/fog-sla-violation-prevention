"""Train the learned risk for each workload from randomly dispatched runs.

Usage: python scripts/train.py [synthetic] [trace] [tracelog]
'nominal' models see only the nominal cloud delay (60 ms). 'varied' models see a cloud
delay drawn from 20-400 ms in each run. Only the outcome on the chosen target is used."""
import sys
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import brier_score_loss, roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fogsim.experiment import MODEL_DIR, load_trace  # noqa: E402
from fogsim.policies import RandomDispatch  # noqa: E402
from fogsim.risk import fit_learned_risk, formula_risk  # noqa: E402
from fogsim.simulator import Simulation  # noqa: E402
from fogsim.trace import TRAIN_SEEDS  # noqa: E402
from fogsim.workload import make_workload  # noqa: E402

LOADS = (0.4, 0.6, 0.8, 1.0)
SPLIT = {"fit": slice(0, 20), "select": slice(20, 28), "calibrate": slice(28, 36), "report": slice(36, 44)}


def collect(kind, seeds, varied):
    x, y, f = [], [], []
    for seed in seeds:
        delay = np.random.default_rng([seed, 47]).uniform(0.02, 0.4) if varied else None
        w = make_workload(kind, "C0", seed, LOADS[seed % 4],
                          trace=load_trace() if kind != "synthetic" else None, cloud_delay=delay)
        sim = Simulation(w, RandomDispatch(seed), use_cap=False).run()
        for k, (features, mean, variance, room) in sim.policy.features:
            i = sim.target[k]
            x.append(features[i])
            y.append(sim.finish[k] > sim.absolute_deadline[k])
            f.append(formula_risk(mean[i], variance[i], room[i]))
    return np.array(x), np.array(y, dtype=int), np.array(f)


def main():
    MODEL_DIR.mkdir(exist_ok=True)
    for kind in sys.argv[1:] or ("synthetic", "trace", "tracelog"):
        for training in ("nominal", "varied"):
            data = {k: collect(kind, TRAIN_SEEDS[s], training == "varied") for k, s in SPLIT.items()}
            scores = {}
            for leaf in (5, 20, 50, 100):
                m = fit_learned_risk(*data["fit"][:2], *data["calibrate"][:2], min_leaf=leaf)
                x, y, _ = data["select"]
                scores[leaf] = brier_score_loss(y, m(x)), m
            leaf = min(scores, key=lambda q: scores[q][0])
            model = scores[leaf][1]
            joblib.dump(model, MODEL_DIR / f"{kind}_{training}.joblib")
            x, y, f = data["report"]
            p = model(x)
            print(f"{kind} {training}: leaf {leaf} "
                  f"(select Brier {', '.join(f'{q}: {s[0]:.4f}' for q, s in scores.items())}); "
                  f"held-out miss rate {y.mean():.3f}; Brier learned {brier_score_loss(y, p):.4f}, "
                  f"formula {brier_score_loss(y, f):.4f}; AUC learned {roc_auc_score(y, p):.3f}, "
                  f"formula {roc_auc_score(y, f):.3f}", flush=True)


if __name__ == "__main__":
    main()
