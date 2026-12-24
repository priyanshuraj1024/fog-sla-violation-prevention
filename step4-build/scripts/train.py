"""Train the learned risk for each workload from randomly dispatched runs.

Usage: python scripts/train.py [synthetic] [trace] [tracelog] [published]
'published' trains only the models of the two published baselines.
'nominal' models see only the nominal cloud delay (60 ms). 'varied' models see a cloud
delay drawn from 20-400 ms in each run. Only the outcome on the chosen target is used."""
import sys
from pathlib import Path

import joblib
import numpy as np
from lightgbm import LGBMClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fogsim.experiment import MODEL_DIR, load_trace  # noqa: E402
from fogsim.policies import RandomDispatch  # noqa: E402
from fogsim.risk import (LatencyBound, TwoStageModel, fit_calibrator,  # noqa: E402
                         fit_learned_risk, formula_risk)  # noqa: E402
from fogsim.simulator import FEATURES, Simulation  # noqa: E402
from fogsim.trace import TRAIN_SEEDS  # noqa: E402
from fogsim.workload import make_workload  # noqa: E402

LOADS = (0.4, 0.6, 0.8, 1.0)
SPLIT = {"fit": slice(0, 20), "select": slice(20, 28), "calibrate": slice(28, 36), "report": slice(36, 44)}


def collect(kind, seeds, varied):
    """Features, outcome, formula risk, time from dispatch to completion, and target."""
    x, y, f, latency, target = [], [], [], [], []
    for seed in seeds:
        delay = np.random.default_rng([seed, 47]).uniform(0.02, 0.4) if varied else None
        w = make_workload(kind, "C0", seed, LOADS[seed % 4],
                          trace=load_trace() if kind != "synthetic" else None, cloud_delay=delay)
        sim = Simulation(w, RandomDispatch(seed), use_cap=False).run()
        for k, now, (features, mean, variance, room) in sim.policy.features:
            i = sim.target[k]
            x.append(features[i])
            y.append(sim.finish[k] > sim.absolute_deadline[k])
            f.append(formula_risk(mean[i], variance[i], room[i]))
            latency.append(sim.finish[k] - now)
            target.append(i)
    return tuple(np.array(a) for a in (x, np.array(y, dtype=int), f, latency, target))


def train_published(kind, data):
    """Models of [20] and [18] from the same records and splits as the Random Forest."""
    base = len(FEATURES)  # the published methods see the standard features only
    data = {name: (d[0][:, :base], *d[1:]) for name, d in data.items()}
    x, y, _, latency, target = data["fit"]
    xs, ys, _, _, ts = data["select"]
    n = target.max() + 1
    scores = {}
    for hidden in ((8,), (16,), (32,), (16, 16)):  # four settings, as for the Random Forest
        m = TwoStageModel(x, y, latency, target, n, hidden)
        z = m._scaled(xs)
        p = np.empty(len(xs))
        for i in range(n):
            p[ts == i] = m.success(z[ts == i], i)
        scores[hidden] = brier_score_loss(1 - ys, p), m
    best = min(scores, key=lambda h: scores[h][0])
    joblib.dump(scores[best][1], MODEL_DIR / f"{kind}_twostage.joblib")
    xc, _, _, lc, tc = data["calibrate"]
    bound = LatencyBound(x, latency, xc, lc, tc, n)
    joblib.dump(bound, MODEL_DIR / f"{kind}_uctas.joblib")
    xr, _, _, lr, tr = data["report"]
    inside = np.log(lr) <= bound.log_latency(xr) + bound.offset[tr]
    print(f"{kind} two-stage [20]: hidden layers {best} (select Brier "
          f"{', '.join(f'{h}: {s[0]:.4f}' for h, s in scores.items())}); "
          f"UCTAS [18]: held-out coverage of the 95% latency bound {inside.mean():.3f}", flush=True)


def train_variants(data, leaf):
    """Variants V3 and V4 of E8, and the small training sets of E14."""
    x, y = data["fit"][:2]
    xc, yc = data["calibrate"][:2]
    base = len(FEATURES)
    keep = [i for i in range(base) if FEATURES[i] not in ("margin", "slack_ratio")]
    joblib.dump(fit_learned_risk(x, y, xc, yc, min_leaf=leaf, columns=keep),
                MODEL_DIR / "tracelog_learnednofinish.joblib")
    joblib.dump(fit_learned_risk(x, y, xc, yc, min_leaf=leaf),
                MODEL_DIR / "tracelog_learnedboth.joblib")
    for n in (100, 300, 1000, 10_000):  # split between fitting and calibration as in the full set
        for draw in range(5):
            rng = np.random.default_rng([n, draw, 53])
            i = rng.choice(len(x), round(n * 20 / 28), replace=False)
            j = rng.choice(len(xc), n - len(i), replace=False)
            model = fit_learned_risk(x[i], y[i], xc[j], yc[j], min_leaf=leaf, seed=draw,
                                     columns=list(range(base)))
            joblib.dump(model, MODEL_DIR / f"tracelog_n{n}_{draw}.joblib")


def train_other_learners(kind, data):
    """LightGBM and logistic regression for the comparison of estimates in E1."""
    base = len(FEATURES)
    x, y = data["fit"][0][:, :base], data["fit"][1]
    xc, yc = data["calibrate"][0][:, :base], data["calibrate"][1]
    learners = dict(
        lightgbm=LGBMClassifier(n_estimators=200, learning_rate=0.05, num_leaves=31,
                                random_state=0, n_jobs=4, verbose=-1),
        logistic=make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)))
    fitted = {}
    for name, learner in learners.items():
        learner.fit(x, y)
        fitted[name] = learner, fit_calibrator(learner.predict_proba(xc)[:, 1], yc)
    joblib.dump(fitted, MODEL_DIR / f"{kind}_others.joblib")


def main():
    MODEL_DIR.mkdir(exist_ok=True)
    chosen = [a for a in sys.argv[1:] if a != "published"]
    for kind in chosen or ("synthetic", "trace", "tracelog"):
        for training in ("nominal", "varied"):
            data = {k: collect(kind, TRAIN_SEEDS[s], training == "varied") for k, s in SPLIT.items()}
            if training == "nominal" and kind != "trace":
                train_published(kind, data)
            if "published" in sys.argv:
                break
            scores = {}
            columns = list(range(len(FEATURES)))
            for leaf in (5, 20, 50, 100):
                m = fit_learned_risk(*data["fit"][:2], *data["calibrate"][:2], min_leaf=leaf,
                                     columns=columns)
                x, y = data["select"][:2]
                scores[leaf] = brier_score_loss(y, m(x)), m
            leaf = min(scores, key=lambda q: scores[q][0])
            model = scores[leaf][1]
            joblib.dump(model, MODEL_DIR / f"{kind}_{training}.joblib")
            if training == "nominal":
                _, yc, fc = data["calibrate"][:3]  # V1 of E8
                joblib.dump(fit_calibrator(fc, yc), MODEL_DIR / f"{kind}_formulacal.joblib")
                train_other_learners(kind, data)
                if kind == "tracelog":
                    train_variants(data, leaf)
            x, y, f = data["report"][:3]
            p = model(x)
            print(f"{kind} {training}: leaf {leaf} "
                  f"(select Brier {', '.join(f'{q}: {s[0]:.4f}' for q, s in scores.items())}); "
                  f"held-out miss rate {y.mean():.3f}; Brier learned {brier_score_loss(y, p):.4f}, "
                  f"formula {brier_score_loss(y, f):.4f}; AUC learned {roc_auc_score(y, p):.3f}, "
                  f"formula {roc_auc_score(y, f):.3f}", flush=True)


if __name__ == "__main__":
    main()
