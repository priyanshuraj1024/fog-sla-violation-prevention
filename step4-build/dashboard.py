"""Dashboard: replay one task stream under several schedulers and look at saved results.

Usage: streamlit run dashboard.py
Only synthetic load and the ten tuning blocks (days 1-7) can be chosen here."""
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from fogsim.config import WARMUP_SHARE, SystemConfig
from fogsim.experiment import MODEL_DIR, PLAIN, ROOT, TRACE_FILE, load_trace, make_policy, measure
from fogsim.plan import THRESHOLD_FILE, load_thresholds, threshold_name
from fogsim.simulator import Simulation
from fogsim.trace import TUNING_SEEDS
from fogsim.workload import make_workload

METHODS = {
    "learned": "Learned risk", "formula": "Formula risk (log-normal fit)",
    "formulaplain": "Formula risk (plain values)", "formulacal": "Formula risk, calibrated", "check": "Self-checking",
    "recal": "Learned, recalibrated", "greedy": "Greedy finish time",
    "uctas": "UCTAS [18], re-implemented", "twostage": "Two-stage [20], re-implemented",
    "psgm": "PSG-M [P5]", "safe": "Safe heuristic, as in [13]", "leastloaded": "Least-loaded",
    "roundrobin": "Round Robin", "edf": "EDF, central queue", "fcfs": "FCFS, central queue",
    "cloudonly": "Cloud only (no limit)", "perfect": "Perfect knowledge (reference)"}
NEEDS_MODEL = {"learned", "formulacal", "check", "recal", "uctas", "twostage"}
CONDITIONS = {
    "C0": "No change", "C1": "Task mix changes", "C2": "Fastest node slows down, unannounced",
    "C3": "Node speeds change, announced", "C4": "Cloud delay rises from 60 to 300 ms",
    "C5": "Tasks and deadlines shrink", "C6": "Deadlines tighten",
    "C7": "Tasks run 2.5 times longer than expected", "C8": "Durations become noisier",
    "F1": "One node fails", "F2": "Two nodes fail", "B1": "Moderate bursts", "B2": "Heavy bursts"}
SYNTHETIC_ONLY = {"B1", "B2"}
# fixed order; at most four methods are compared at once so that colours stay distinct
COLOURS = ["#257de0", "#f47230", "#00b894", "#6a4ce2"]


@st.cache_data(show_spinner=False)
def simulate(kind, condition, seed, load, cap, method):
    used, name = ("trace", PLAIN[method]) if method in PLAIN and kind == "tracelog" else (kind, method)
    key = threshold_name(kind, "A", method)
    own = load_thresholds()["own"] if THRESHOLD_FILE.exists() else {}
    cfg = SystemConfig(cloud_share_cap=cap, theta=own.get(key, SystemConfig.theta))
    w = make_workload(used, condition, seed, load, cfg, load_trace() if kind != "synthetic" else None)
    policy = make_policy(name, used, "nominal", seed)
    sim = Simulation(w, policy, cfg, use_cap=policy.uses_cap).run()
    missed = ~(sim.finish <= sim.absolute_deadline)
    names = [f"Fog {i + 1}" for i in range(sim.cloud)] + ["Cloud"]
    tasks = pd.DataFrame(dict(task=np.arange(len(w)), missed=missed,
                              placed=[names[i] for i in sim.target]))
    return tasks, measure(sim), w.change_time


def simulator_page():
    st.title("Fog scheduling simulator")
    st.caption("Every method replays the same 5,000 tasks: same arrivals, sizes, deadlines and durations.")
    have_trace = TRACE_FILE.exists()
    with st.sidebar:
        st.header("Settings")
        kinds = {"synthetic": "Synthetic tasks"} | ({"tracelog": "Azure Functions trace"} if have_trace else {})
        kind = st.selectbox("Workload", list(kinds), format_func=kinds.get)
        have_models = (MODEL_DIR / f"{kind}_uctas.joblib").exists()
        allowed = [c for c in CONDITIONS if kind == "synthetic" or c not in SYNTHETIC_ONLY]
        condition = st.selectbox("Event at mid-run", allowed, format_func=CONDITIONS.get)
        load = st.slider("Average load, % of fog capacity", 40, 110, 70, 5) / 100
        cap = st.select_slider("Largest share sent to the cloud", [0.0, 0.05, 0.1, 0.2, 0.5, 1.0], 0.2,
                               format_func=lambda v: f"{v:.0%}")
        seed = st.selectbox("Random seed", list(TUNING_SEEDS))
    options = [m for m in METHODS if (have_models or m not in NEEDS_MODEL)
               and not (m == "formulaplain" and kind == "synthetic")]
    chosen = st.multiselect("Methods to compare (up to four)", options, format_func=METHODS.get,
                            default=[m for m in ("learned", "formula", "greedy") if m in options],
                            max_selections=4)
    if not have_models:
        st.info("Learned methods are hidden because no trained models were found. Run: python scripts/train.py synthetic")
    if not chosen:
        st.stop()
    with st.spinner("Simulating"):
        runs = {m: simulate(kind, condition, seed, load, cap, m) for m in chosen}
    colour = alt.Color("Method:N", sort=[METHODS[m] for m in chosen], title=None,
                       scale=alt.Scale(domain=[METHODS[m] for m in chosen], range=COLOURS[:len(chosen)]),
                       legend=alt.Legend(orient="top", labelLimit=320))

    st.subheader("Deadline misses")
    for column, m in zip(st.columns(4), chosen):
        column.metric(METHODS[m], f"{100 * runs[m][1]['miss_all']:.1f}%")
    st.caption(f"Share of tasks that finished late or were lost, without the first {WARMUP_SHARE:.0%} of tasks. "
               "Lower is better.")

    window = 250
    lines = pd.concat([pd.DataFrame({
        "Task": t.task[window - 1::25] + 1, "Method": METHODS[m],
        "Misses": 100 * t.missed.rolling(window).mean()[window - 1::25]}) for m, (t, *_) in runs.items()])
    chart = alt.Chart(lines).mark_line(strokeWidth=2).encode(
        x=alt.X("Task:Q", title="Task number, in order of arrival"),
        y=alt.Y("Misses:Q", title=f"Misses in the last {window} tasks, % (lower is better)"),
        color=colour, tooltip=["Method", "Task", alt.Tooltip("Misses:Q", format=".1f")])
    if condition not in ("C0", "B1", "B2"):
        rule = alt.Chart(pd.DataFrame({"Task": [2500], "Label": ["Change"]}))
        chart += rule.mark_rule(color="#777", strokeDash=[4, 3]).encode(x="Task:Q")
        chart += rule.mark_text(align="left", dx=4, y=8, color="#555").encode(x="Task:Q", text="Label:N")
    st.altair_chart(chart.properties(height=320), width="stretch")

    st.subheader("Where the tasks went")
    share = pd.concat([(100 * t.placed.value_counts(normalize=True)).rename("Share").rename_axis("Placed on")
                       .reset_index().assign(Method=METHODS[m]) for m, (t, *_) in runs.items()])
    bars = alt.Chart(share).mark_bar(cornerRadiusEnd=3).encode(
        x=alt.X("Placed on:N", sort=[f"Fog {i}" for i in range(1, 6)] + ["Cloud"], title=None,
                axis=alt.Axis(labelAngle=0)),
        xOffset=alt.XOffset("Method:N", sort=[METHODS[m] for m in chosen]),
        y=alt.Y("Share:Q", title="Share of tasks, %"), color=colour,
        tooltip=["Method", "Placed on", alt.Tooltip("Share:Q", format=".1f")])
    st.altair_chart(bars.properties(height=260), width="stretch")
    st.caption("Fog 1 is the slowest node (2,000 MIPS) and Fog 5 the fastest (6,000 MIPS).")

    st.subheader("All measures")
    rows = {"Deadline misses, %": ("miss_all", 100), "Misses after mid-run, %": ("miss_after", 100),
            "Mean response time, s": ("mean_response", 1), "95th percentile response time, s": ("p95_response", 1),
            "Sent to the cloud, %": ("cloud_share", 100), "Lost on failed nodes, %": ("lost_share", 100),
            "Fog energy per task, J": ("energy_j_per_task", 1), "Relative cloud cost per task": ("cost_per_task", 1),
            "Median decision time, ms": ("decision_ms_median", 1)}
    st.dataframe(pd.DataFrame({METHODS[m]: {k: round(r[f] * s, 3) for k, (f, s) in rows.items()}
                               for m, (_, r, _) in runs.items()}), width="stretch")
    st.caption("One seed shows an example, not evidence. Conclusions need the repeated runs on the results page.")


def results_page():
    st.title("Saved results")
    files = {"Main experiments, test days": "final_levels_v1.csv",
             "Rehearsal, two practice seeds (not evidence)": "rehearsal_levels_v1.csv"}
    files = {k: v for k, v in files.items() if (ROOT / "results" / v).exists()}
    if not files:
        st.info("No experiment tables yet. Run scripts/run_experiments.py and scripts/analyse_experiments.py.")
        return
    source = st.radio("Source", list(files), horizontal=True)
    d = pd.read_csv(ROOT / "results" / files[source], dtype={"cap": str}, keep_default_na=False, na_values=[""])
    experiment = st.selectbox("Experiment", sorted(d.experiment.unique(), key=lambda e: (len(e), e)))
    q = d[d.experiment == experiment]
    varied = [c for c in ("workload", "condition", "cap", "load", "fog_nodes", "cloud_delay", "jitter")
              if c in q and q[c].nunique() > 1]
    varied += ["variant"] if q.variant.nunique() > 1 else []
    q = q.assign(Setting=q[varied].astype(str).agg(", ".join, axis=1) if varied else "single setting",
                 Method=q.method.map(lambda m: METHODS.get(m, m)))
    setting = st.selectbox("Setting (" + ", ".join(varied or ["only one"]) + ")", q.Setting.unique())
    bars = alt.Chart(q[q.Setting == setting]).mark_bar(color="#257de0", cornerRadiusEnd=3, size=16).encode(
        y=alt.Y("Method:N", sort="x", title=None, axis=alt.Axis(labelLimit=260)),
        x=alt.X("miss:Q", title="Deadline misses, % (lower is better)"),
        tooltip=["Method", alt.Tooltip("miss:Q", format=".2f"), "seeds"])
    st.altair_chart(bars.properties(height=alt.Step(26)), width="stretch")
    table = pd.DataFrame({"Setting": q.Setting, "Method": q.Method, "Seeds": q.seeds, "Misses, %": q.miss,
                          "Sent to the cloud, %": 100 * q.cloud_share,
                          "Fog energy per task, J": q.energy_j_per_task,
                          "Relative cost per task": q.cost_per_task})
    st.dataframe(table.round(3), width="stretch", hide_index=True)


st.set_page_config(page_title="Fog SLA simulator", layout="wide")
st.navigation([st.Page(simulator_page, title="Simulator", url_path="simulator", default=True),
               st.Page(results_page, title="Results", url_path="results")]).run()
