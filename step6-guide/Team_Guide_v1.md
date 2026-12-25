---
title: "Team Guide: Predictive SLA-Violation Prevention in Fog Computing"
date: "25 December 2026, version 1"
---

# 1. The project in one minute

Small computers near IoT devices, called fog nodes, run tasks that have deadlines. A missed deadline breaks the service agreement (SLA). Before placing a task, a scheduler can estimate the risk that it will be late on each computer, and choose a safer one.

Many papers make this estimate with machine learning. **We ask whether machine learning is needed, or whether a simple formula does the job as well.** We built a simulator, gave both the same information and the same placement rule, and compared them in 38,868 runs.

**Our answer:** machine learning helps only after some changes in the system, by about 1 percentage point or less in most cases. When the simplest formula is corrected using past results, machine learning has no clear lead over it.

If you have ten minutes, read Sections 1, 3, 7 and 8.

# 2. Words you need

| Word | Meaning |
|---|---|
| IoT device | A sensor, camera or other device that sends tasks |
| Fog node | A small computer near the devices. Close, but not very fast |
| Cloud | A large, fast computer far away. It takes time to reach and costs money |
| Task | One piece of work with a deadline |
| SLA violation, or miss | A task that finishes after its deadline or is lost |
| Scheduler | The program that decides where each task runs |
| MIPS | Speed of a computer, in millions of instructions per second |
| Load | How busy the fog nodes are on average. 70% leaves some room |
| Risk | Probability, from 0 to 1, that a task misses its deadline on one target |
| Threshold | The largest risk we accept before looking for another target |
| Random Forest | A machine learning model that averages many decision trees. Ours has 60 |
| Calibration | Correcting risks with past results, so that "20% risk" really means late in about 20 of 100 cases |
| Log-normal fit | A way to describe durations when most are short and a few are very long |
| Trace | A recording of real tasks. Ours is from Azure Functions |
| Seed or block | One repeat of an experiment, with its own tasks |
| Baseline | A method we compare with |
| Percentage point | The plain difference between two percentages. 30% to 29% is 1 point |

# 3. How the question changed

| Date | What happened |
|---|---|
| 14 December | First idea: predict the risk with machine learning and schedule with it |
| 23 December | The literature review showed that others had already done this. New idea: a scheduler that checks its own predictions and switches to a formula when they get worse |
| 24 December | An early test showed no reliable benefit of self-checking. The main question became: when does machine learning beat a formula? |
| 24 to 25 December | Settings were frozen, then the final experiments were run once |

This is normal research. We tested the idea before building everything on it, and we report what did not work.

**Closest earlier work**

- Sonmez et al. (2021) [20] already predict success for each target.
- Vinitha et al. (2026) [18], a method called UCTAS, use calibrated predictions for each node.
- Ghahramani et al. (2026) [26] compare learning with a heuristic in one rule. They compare scores (bids), not probabilities of missing a deadline.

**What is ours:** a fair comparison of learned and formula risk, with the same information and the same placement rule, two duration fits, calibration on both sides, separate tuning, and eight kinds of change. We did not find this combination in earlier work. Never say that nobody has compared learning with a formula.

# 4. The simulated system

![Figure 1. The simulated system](figures/system_v1.png)

Everything is simulated in Python. No hardware is used.

| Setting | Value |
|---|---|
| Fog nodes | 5, with 2,000 to 6,000 MIPS. Each runs one task at a time, in order of arrival at the node |
| Cloud | 1, with 10,000 MIPS, 60 ms away, behind a shared 50 Mbps link |
| Cloud limit | At most 20% of tasks, so the cloud cannot solve everything |
| Tasks | 5,000 per run. The first 10% are not counted, because the system starts empty |
| Load | 70% in the main tests |

**Two workloads**

- **Azure trace.** Real arrival patterns and durations from Azure Functions, recorded in 2021 over 14 days. We set the deadlines and data sizes, because the trace has none. Our main tests use this workload.
- **Synthetic.** Tasks drawn at random, half short and half long. Useful for a controlled comparison, but less realistic.

# 5. How one task is placed

1. The scheduler takes the waiting task with the earliest deadline.
2. For each fog node and the cloud, it collects the facts: the expected run time, the work already waiting, the time left and the network delay.
3. It turns these facts into a risk for each target, using the formula **or** the Random Forest.
4. **Rule A:** take the fog node with the lowest risk if that risk is below the threshold. Otherwise use the cloud, if the cloud is safer and the 20% limit allows it. If not, use the best fog node.

**Example.** A task needs 0.4 s on a 4,000 MIPS node and must finish within 1.0 s. Three of the five nodes are shown. The threshold is 0.05.

| Target | Waiting work | Run time | Expected total | Formula risk |
|---|---|---|---|---|
| Fog node 2 (3,000 MIPS) | 0.10 s | 0.53 s | 0.63 s | 0.09 |
| Fog node 4 (5,000 MIPS) | 0.45 s | 0.32 s | 0.77 s | 0.16 |
| Fog node 5 (6,000 MIPS) | 1.00 s | 0.27 s | 1.27 s | 0.81 |
| Cloud | 0.03 s upload, 0.06 s delay | 0.16 s | 0.25 s | below 0.001 |

No fog node is below 0.05, so the task goes to the cloud. If the cloud limit is used up, it goes to fog node 2. The fastest node is the worst choice here, because it is busy.

**The two ways to get the risk**

- **Formula.** It uses the expected total time and how much durations usually vary, and calculates the chance of being late. It has no training step beyond averages of past durations.
- **Random Forest.** It learned from past simulated tasks that were placed at random, with the result "late" or "on time". Its output is then calibrated.

The formula comes in four versions: with plain averages or a log-normal fit, each with or without calibration. **"Plain formula" in this guide means plain averages without calibration.** It is the main opponent in our tests.

# 6. The methods we compare

| Group | Methods |
|---|---|
| Main comparison | Learned risk (2 versions) and formula risk (4 versions) |
| Simple methods | First come first served, earliest deadline first, Round Robin, least-loaded, greedy (earliest expected finish), cloud only |
| Published methods, rebuilt by us | UCTAS [18], two-stage [20], PSG-M [P5], and a safe heuristic in the style of [13] |
| Secondary | Self-checking, recalibration while running, average of both risks |
| Reference | Perfect knowledge: knows the true durations. No real system can |

**What makes the comparison fair**

- Every method gets exactly the same tasks for each seed.
- Every method with a threshold gets its own best threshold, chosen on practice data.
- Models and thresholds use days 1-7 of the trace. The final tests use days 8-14.
- The code and settings were frozen and saved on GitHub before days 8-14 were used in any scheduling run.

# 7. What we tested and found

"Lead" means how many percentage points fewer deadlines learning missed than the formula.

**The three main tests** use 78 blocks of real trace data.

| Test | Result |
|---|---|
| H1: learning beats the plain formula when nothing changes | **Not supported.** Lead 0.27 points, and the interval includes zero |
| H2: the lead shrinks when each method gets its own threshold | **Supported.** From 1.63 points down to 0.27 |
| H3: learning beats the plain formula after a change | **Supported in 4 of 8 changes** |

| Change in the middle of a run | Lead over the plain formula | Supported |
|---|---|---|
| C1 Different mix of tasks | 0.76 | Yes |
| C2 Fastest node becomes slow, and nobody tells the scheduler | 1.20 | Yes |
| C3 Node speeds change, and the scheduler is told | 0.28 | No |
| C4 Cloud becomes farther away (60 to 300 ms) | -0.92 | No |
| C5 Tasks become much smaller | 0.18 | No |
| C6 Deadlines become tighter | 0.25 | No |
| C7 Tasks take 2.5 times longer than expected | 0.59 | Yes |
| C8 Durations become more random | 0.48 | Yes, but below the 0.5 points that we count as relevant |

![Figure 2. Lead of learning over each formula. Dots right of zero favour learning. Lines are 95% intervals](../step4-build/results/final_fig1_leads_by_change_v1.png)

**Other findings**

- **Calibration matters most.** The plain formula with calibration has no clear disadvantage in any condition. Over the calibrated log-normal formula, learning still leads clearly in C1, C2 and C8.
- **Tuning.** H2 holds for the plain formula only. The lead over the log-normal formula was about 0.3 points with or without tuning.
- **Where the formula wins.** On synthetic load, under bursts and at 90% load. On the trace, the plain formula also wins when the cloud has no limit.
- **Other schedulers on the trace.** Greedy and UCTAS missed about 27.5% of deadlines, learned risk 29.6%. The rank test finds no difference, but we cannot claim to be better.
- **Other schedulers on synthetic load.** The risk methods win clearly: about 1.5% misses against 4.4% or more.
- **A second placement rule** (earliest finish among safe targets) improved every risk method. Learning had no clear lead there either.
- **Self-checking** showed no reliable benefit.
- **Response time and energy** differ little between learned and formula risk, about 1% for energy.

The full numbers are in `step4-build/docs/Experiment_Results_v2.docx`.

# 8. What we may and may not say

| Say | Do not say |
|---|---|
| Learning helped after some changes, by up to 1.2 points | Machine learning is better |
| We found no clear lead over a calibrated plain formula | The formula is always as good |
| Tuning removed most of the lead over the plain formula | Tuning explains all of learning's lead |
| Greedy and UCTAS had fewer misses on the trace, but the difference is not proven | Our scheduler beats published methods |
| We rebuilt UCTAS and the two-stage method ourselves | We ran the authors' own programs |
| All results come from simulation | Our system prevents violations in real networks |

# 9. The statistics in plain words

- **78 blocks.** Each block is a separate piece of the trace with 5,000 tasks. For each block we subtract one miss rate from the other, so easy and hard blocks do not disturb the comparison.
- **95% confidence interval.** The range of leads that fits our data. If it includes zero, we do not claim a lead.
- **Wilcoxon test and p-value.** The test asks whether one method is ahead more consistently than chance would explain. Below 0.05 counts as significant.
- **Holm correction.** With many tests, one can look significant by luck. The correction makes each test stricter.
- **Effect size.** How large a difference is compared with how much it varies. About 0.2 is small, 0.5 medium. Ours are 0.27 to 0.63 for the supported changes.
- **Our rule.** A test counts as supported only if it is significant **and** the whole interval is above zero. H1 passes the first part (p = 0.006) and fails the second.

# 10. Run it yourself

You need Git and Python. We used Python 3.13. While the repository is private, the project owner must first add you as a collaborator on GitHub.

**First time**

```
git clone https://github.com/priyanshuraj1024/fog-sla-violation-prevention
cd fog-sla-violation-prevention/step4-build
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest
```

On Windows, replace the `source` line with `.venv\Scripts\activate`. The last command should end with `72 passed`. If the folder `step4-build` is missing, run `git checkout develop` first.

**Dashboard**

```
python scripts/train.py synthetic
streamlit run dashboard.py
```

Training takes a few minutes and is needed only once. The dashboard opens in the browser. Choose a workload, a change and up to four methods. The Results page shows the final experiments.

![Figure 3. The dashboard](figures/dashboard_v1.png)

**For a demonstration:** start with "No change", then choose the hidden slowdown and compare learned risk, formula risk and greedy. Say that one run is only an example and that the conclusions come from all the runs.

**The real trace and the full experiments** need one more download. The steps are in `step4-build/README.md`. The full set takes about 90 minutes on four processor cores. If it stops, start the same command again and it continues.

# 11. Where everything is

| Folder | Contents |
|---|---|
| `target-conference` | Conference choice, page limit and dates |
| `step1-litreview` | Table of 22 studies, slides, research gaps, reading notes |
| `step2-test-methods` | What other papers test, and our test plan |
| `step3-proposal` | Proposal and one-page faculty brief |
| `step4-build` | Simulator, dashboard, results and report |
| `step6-guide` | This guide |

| To understand | Open in `step4-build/fogsim` |
|---|---|
| All settings | `config.py` |
| How tasks and changes are created | `workload.py` |
| Fog nodes, link and cloud | `simulator.py` |
| Formula and Random Forest risk | `risk.py` |
| Placement rules | `policies.py` |
| Other methods | `baselines.py` |

Use the highest version number of each document. `CHANGELOG.md` lists all versions.

# 12. Questions you may be asked

**Why fog and not only the cloud?** The cloud is fast but far away, and sending everything there costs more. In our tests, cloud-only missed 38.9% of deadlines on the trace, against 29.6% for learned risk, because tasks queue for the one shared link. Without that queue it would miss only about 1%.

**Why simulate?** We can repeat exactly the same tasks for every method and cause failures safely. The weakness is that real networks may behave differently.

**What is new if the result is mostly negative?** The fair comparison. A study that uses the plain formula and a fixed threshold of 0.5 would report a clear win for learning. We show how much of it is left after tuning and calibration.

**Why a Random Forest and not deep learning?** It works well on small tables of numbers, trains fast and decides in about 0.15 ms. LightGBM, another tree method, predicted slightly better, but we did not test it as a scheduler.

**Why can a better prediction give no better schedule?** The scheduler only needs to choose the right target. If both methods rank the targets in the same order, a more exact risk changes nothing.

**Why are about 30% of deadlines missed on the trace?** Real arrivals come in bursts, and the cloud is limited to 20%. In 19 of 78 blocks every method is overloaded. Even perfect knowledge misses 26%.

**How do we know that the simulator is correct?** 72 automatic checks. They include a comparison with queueing theory and a separate calculation of finish times. The main statistics were also recalculated with separate code.

**Did you choose settings to get a good result?** No. They were chosen on days 1-7 and frozen on 24 December before the final runs on days 8-14. The freeze record is `step4-build/results/FREEZE.md`.

**What are the main weaknesses?** Simulation only; deadlines and data sizes are our own; two published methods are rebuilt with some missing details; the models were trained with 5 nodes; and the test days were harder than the practice days.

# 13. Working together

**Suggested split.** Change it as you like. Everyone should be able to explain Sections 1, 5, 7 and 8.

| Person | Leads | Should be able to explain |
|---|---|---|
| A | Literature and question | Sections 3 and 6, the closest papers |
| B | Simulator and dashboard | Sections 4, 5 and 10, live demonstration |
| C | Experiments and statistics | Sections 7, 8 and 9, all figures |

**Rules**

- Commit only as yourself, never in a teammate's name, with real dates.
- Never delete a file. Move it to a `deleted` folder.
- Save changed documents as a new version and add a line to `CHANGELOG.md`.
- Do not change the frozen settings because of a result. If you find a fault, fix it, run again and report both results.
- Do not upload publishers' PDFs. The repository is meant to be public.

**What is left**

| Task | Date |
|---|---|
| Add team names, guide and college to the slides | Before Review 1 |
| Decide between FiCloud 2027 and the fallback, IEEE CONECCT 2027 | 15 February 2027 |
| Write the paper, once the project owner says so | Finished by 5 March 2027 |
| Submit to FiCloud 2027 (8 pages, IEEE two-column) | 10 March 2027 |
