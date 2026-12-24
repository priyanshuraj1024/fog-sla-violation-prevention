# Reading notes (full text)
## P1 Hashemifar & Rajabzadeh 2023, Computers & Electrical Engineering 111:108984 (Elsevier) DOI 10.1016/j.compeleceng.2023.108984
- Problem: dynamic fog service placement (provisioning) min service delay, cost, delay violation; INLP, NP-hard.
- Method: HPCDF = hybrid binary PSO + Chemical Reaction Optimization, run OFFLINE periodically (tau=120 s); no ML prediction. Future work: predict requests to make online.
- Setup: FogPlan Java simulator; 10 fog, 3-5 cloud, 20-50 services (MAR); real MAWI traffic traces 2h; fog 800-1300 MIPS, cloud 16k-26k; delay thr U(10,15) ms; QoS U(0.8,0.99).
- Baselines: All-Cloud, Min-Viol, Min-Cost (FogPlan greedy), BPSO.
- Metrics: service delay, service cost, delay violation %, #services on fog/cloud.
- Runs/stats: avg of 10 consecutive runs; no CI, no significance tests. Hyperparam random search (637 iters).
- Results: -29.34% delay, -66.02% cost, 50.15% violation reduction vs FogPlan (text inconsistently says "increases").
- Limits: slow, fixed hyperparams, offline, service-level not task-level, no deadline per task, reactive.
## P2 Yakubu et al. 2020, Procedia Computer Science 178:375-385 (Elsevier, YSC 2020 conf.) DOI 10.1016/j.procs.2020.11.039
- Problem: SLA-violation-preventive task scheduling in CLOUD (not fog).
- Method: SLA-VPTS heuristic: sort by deadline (EDF-like), place on non-idle VM if capacity share (CPU,BW,storage /(m+1)) satisfies; else waiting list if deadline >= exec+wait; else split high/low exec; else idle VM. Rule-based check, no ML.
- Setup: CloudSim, 2 hosts, 5 VMs (500-2500 MIPS); 100 synthetic tasks, 20 per batch.
- Baselines: SVLL (min task count), MCT. Metrics: response time, QoS delivery % (CPU/BW/storage).
- Runs/stats: not reported; single runs; no stats. Very small scale.
- Limits: reactive deadline check, cloud only, tiny experiment, no network delay, no prediction.
## P3 Zeng, Garg, Barika, Bista, Puthal, Zomaya, Ranjan 2020/21, IEEE Transactions on Computers (accepted version) DOI 10.1109/TC.2020.2995881
- Problem: detect/predict SLA violation of batch big-data analytics jobs in CLOUD (job failure = violation).
- Data: real Alibaba cluster trace v2017, 11,897 jobs, 9.44% violated (imbalanced). 10 cross-layer features (BDSaaS/BDPaaS/CIaaS), min-max normalised.
- Models: LR, ANN(1 hidden, 3 neurons), RF, XGBoost x 12 resampling (ROS, SMOTE, Borderline-1/2, ADASYN, RUS, NearMiss-1/2, OSS, Tomek..., SMOTE-ENN, SMOTE-Tomek).
- Eval: 10-fold stratified CV, resampling INSIDE training folds only (leakage warning; criticises Hemmat for resampling before CV), repeated 10x. Metrics: accuracy, precision, recall, F2, ROC-AUC. Baselines: Ideal and majority-class classifier.
- Results: RF best accuracy/precision (97.04%, P 93.28%, R 74.08% no resampling); XGB+NearMiss2 recall 97.15% but precision 13.64%; RF+Borderline2 best F2 83.57%; XGB+ROS best ROC. Profit model (admission control: reject predicted-violated jobs) with PenaltyRate x ProfitMargin 9 combos; XGB+ROS, RF+BL2 best profit. Feature importance: platform-layer (actual CPU usage) dominates.
- Limits: detection only (admission accept/reject), no scheduling action; uses runtime features (real_cpu_max) that are only known after execution -> leakage risk for "before they happen"; cloud batch, not fog/IoT; no latency/deadline.
- Key for us: cost-sensitive view (FN cost > FP), F2 metric, imbalance handling, leakage-safe CV.
## P4 Kumar 2026, ICACT 2026 (IEEE conf.) DOI 10.1109/ICACT70625.2026.11748658
- Problem: hybrid cloud-edge placement; jointly choose runtime abstraction (VM/microVM/container), cluster, host.
- Method: HIVAEP hierarchical scoring; weighted objective J = aE+bC+gS+dI+eM+zP; AI predictors for class, power, SLA risk, interference (models NOT specified); policy veto; promote/demote hysteresis thresholds.
- Setup: synthetic "trace-driven" sim, 100 hosts (private/public/edge), 600 workloads, 4 archetypes, 8h steady state.
- Baselines: VM-Only, Container-Only, Random-Abstraction. Metrics: energy, carbon, SLA violation %, isolation violations, lane mix.
- Runs/stats: SINGLE seed; authors admit; "ordering held across 10 seeds during tuning"; no variance. Single author (industry).
- Results: -37.7% energy vs VM-only; SLA viol 2.0% (~8x better); isolation viol 0 vs 46.3% container-only.
- Limits: ML model unspecified, no prediction accuracy reported, synthetic, no failures/migration, single seed. Useful idea: predicted SLA risk as a scoring term + hysteresis.
## P5 Azizi, Shojafar, Abawajy, Buyya 2022, J. Network and Computer Applications 201:103333 (Elsevier) DOI 10.1016/j.jnca.2022.103333
- Problem: deadline-aware + energy-efficient IoT task scheduling on heterogeneous fog nodes (MINLP: min energy s.t. deadlines; secondary min total violation time).
- Method: PSG (priority-aware semi-greedy, GRASP-style): sort by deadline (EDF), split nodes into deadline-satisfying (DSList) vs not; RCL of lowest-energy nodes, random pick (alpha=0.4); else MIN-VIOL node. PSG-M multistart (Nitr=100) picks best S%. Periodic batch every tau ms. Response time = propagation + transmission + execution + waiting (analytic). No ML. Deterministic known task sizes.
- Setup: own C++ simulator; 30-90 FNs mesh, 100-500 tasks; 2000-6000 MIPS; 80-200 W active, idle 60-70%; 1-3 ms links, 1000 Mbps; hard (100-372 MI, 100-500 ms) and firm (1028-4280 MI, 500-2500 ms) tasks. Fog only (no cloud in experiments).
- Baselines: FCFS(random node), EDF(random node), Greedy-for-Energy, Detour (Misra&Saha 2019).
- Metrics: % tasks meeting deadline (S%), total energy, total deadline violation time, makespan. Sensitivity on alpha.
- Runs/stats: each experiment repeated 30 times, mean reported; NO std/CI/significance tests. Code released (Azizi 2021).
- Results: deadline-met up to 1.35x, violation time -97.6% vs second best; 95.2/96.5% met at 60 FNs vs <75% others.
- Limits (authors): one task per FN at a time, no failures/fault tolerance, no gateway fog/cloud decision, independent tasks, deterministic exec time (no uncertainty) -> gap: estimates assume perfect knowledge; under uncertainty a learned risk estimate is needed.
## P6 Maroudis, Theodoropoulos, Violos, Leivadeas, Tserpes 2024, IEEE Trans. Network and Service Management 21(1):605-620. DOI 10.1109/TNSM.2023.3292392
- Problem: predict SLA-violation risk class (Extremely Safe / Safe / Low Risk / High Risk) of client-server connections in CLOUD; SLO = latency below threshold.
- Data: real network dataset (Rojas et al. 2020): 716 servers, 104,463 clients, 2.7M connections (pcap); 12 flow features.
- Method: compare 23 models in 3 representations: sequential (ARMA/ARIMA, LSTM, regression ML with look-back 5), vector (KNN, DT, RF, SVM, GNB, FFNN), graph (GCN with 2 layers + FFNN pre/post; 7-10 edge-weight similarity functions). Composite = RF + K-1 GNNs logits stacked -> FF layer.
- Eval: single 70/30 train/test split, validation from train for tuning. Metrics: accuracy, per-class precision/recall/F1; MAE/RMSE for response-time regression.
- Runs/stats: single split; no repeated runs, no CIs, no significance tests.
- Results: RF strongest single model (state of art); composite best F1 (Low Risk 87.08%, High Risk 87.02%), High Risk recall +18.1% over RF. Sequential models worst. Two-stage forecast-then-threshold is weaker than direct classification.
- Limits: prediction only (no scheduling/prevention action), cloud network not fog, single split, heavy model for edge.
- Key for us: RF is a strong, cheap baseline; multi-level risk classes idea; direct classification > forecast+threshold.
## P7 Pujiyanta, Noviyanto, Ismail 2025, ICoAIT 2025 (IEEE conf.) DOI 10.1109/ICoAIT67446.2025.11309059
- Problem: binary SLA violation prediction from cloud scheduling logs.
- Data: 3,435 records, 6 features (task data size, bandwidth, CPU util, latency, CPU cycles, priority). Source of logs NOT identified; labelling rule not stated.
- Method: SMOTE + min-max; RF, LR, DT, KNN; grid search; 5-fold CV (and 70:30 split mentioned).
- Results: RF/LR/DT ~0.999 all metrics; KNN 0.81 acc, 0.96 recall (text also contradicts: KNN precision ~0.2, recall ~0.39 in Fig 2).
- Methodological issues: CV run on SMOTE-balanced data (synthetic leakage, exactly what P3 warns against); near-perfect scores suggest the label is a deterministic function of features; internal contradictions; no scheduling integration actually evaluated.
- Key for us: cautionary example; feature set (data size, bandwidth, latency, CPU util, cycles, priority) overlaps proposal's features; we must avoid leakage and label-determinism.
## P8 Hosseinzadeh, Azhir, Lansky, Mildeova, Ahmed, Malik, Khan 2023, IEEE Access 11:50994-51015 (survey) DOI 10.1109/ACCESS.2023.3277826
- SLR of 47 fog task-scheduling papers (2018-2023) from ACM, IEEE, ScienceDirect, Springer, Wiley, MDPI. Taxonomy: ML (ANN, DRL, graph DL, federated), heuristic, metaheuristic, deterministic.
- Findings: 38% metaheuristic, 30% heuristic, 23% ML, 9% deterministic. Most addressed metric: energy (19%), then delay, deadline, response time. Uncertainty, bandwidth, utilisation least studied.
- Open issues: security, energy, resource management, FAULT TOLERANCE, heterogeneity, intelligent scheduling mechanisms; "use ML to predict most suitable fog node" suggested.
- ML critique: needs training data, may not meet real-time timing, poor generalisation; DRL heavy and slow to converge.
- Note: IEEE Access is IEEE (OA mega-journal); survey quality moderate (summaries, no quantitative comparison of evaluation methods). Includes Azizi PSG (P5) and Li et al. uncertain-duration fog queueing (probabilistic) as related.
- Key for us: supports the gap "uncertainty-aware, lightweight learned prediction feeding a cheap heuristic"; surveys list the 'prediction-guided' line as under-explored.
## P9 Pakmehr, Assmuth, Ghaffari 2026, Cluster Computing 29:288 (Springer, OA) DOI 10.1007/s10586-026-06038-4
- Problem: multi-objective fog task scheduling (energy, response time, deadline violation, cost, load balance).
- Method NTSM: ARIMA(2,1,1) forecasts fog-node load -> Fuzzy C-Means splits nodes into light/heavy -> light: ICLA-ARO (cellular learning automata + Artificial Rabbit Optimization; reward if deadline met); heavy: NSGA-III. System model reuses Azizi PSG (P5) equations. Assumes reliable nodes, one task per node.
- Setup: MATLAB 2018b; datasets HCSP (ETC model), IoT Inspector traffic, Smart City indicators (dataset-to-task mapping vague); 200-600 tasks (60-100 smart city); 2000-6000 MIPS; same hard/firm task params as P5.
- Baselines: PSG-M (P5), GWO, GEO, WCLA+GA. Metrics: energy, response time, load imbalance degree, deadline violation time, fog utility, computational overhead, cost.
- Runs/stats: 30 repetitions, means only; no std/CI/significance tests. ARIMA reported with precision 0.90/recall 1.00 for high-traffic detection, RMSE 22.98.
- Results: energy -12.1% to -54.4%, response time -52.8% to -59.9%, load imbalance -28.4% to -53.7%, cost -11.9% to -14.4%, overhead up to -79%.
- Limits: prediction is node-level load forecasting (not per-task SLA risk); heavy pipeline; no failures; unclear dataset mapping; claims "low overhead" despite NSGA-III; WCLA+GA wins some cases.
- Key for us: closest "predict-then-schedule" fog work, but predicts LOAD not task deadline-miss PROBABILITY; reuses P5 model -> we can reuse same parameter ranges for comparability; PSG-M is the standard baseline.
## P10 Waseem Ahmed & Kavitha 2026, Discover Computing 29:664 (Springer Nature, OA) DOI 10.1007/s10791-026-10607-x
- Problem: SLA + latency + energy aware IoT task scheduling, edge-cloud. Closest to our topic.
- Method TriSchedRL: guarded DQN. (i) three FFNN predictors (64-32 ReLU, MSE, Adam) for latency, energy, SLA-risk trained OFFLINE on simulator traces, appended to the RL state; (ii) guard layer checks deadline/capacity/energy feasibility, repairs or falls back to EFT/least-energy; (iii) rule-based meta-controller: softmax over SLA/latency/energy "pressures" from moving window (W=20, eta=2) sets reward weights.
- Setup: custom discrete-event edge-cloud simulator (Python), Poisson + bursty arrivals, workloads 1k/5k/10k/20k tasks, bandwidth 10-100 Mbps, delay 5-100 ms, low/med/high heterogeneity. Code on GitHub.
- Baselines: EFT, SQF, Least-Energy, Min-Min, Max-Min, fixed-weight DRL, latency-DRL, C-PPO, MO-PPO, SafeRL, weighted-sum, NSGA-II.
- Metrics: SVR, avg latency, P95/P99 latency, energy/task, throughput, overhead (ms/decision), convergence, feasibility ratio, composite score. Predictor MAE/RMSE/R^2 (SLA-risk RMSE 0.046, R^2 0.91 -- regression metrics on a probability, no AUC/calibration).
- Runs/stats: 10 seeded paired runs; mean+-SD, 95% CI (t, df=9), paired t-tests, Cohen's d; ablation (8 configs), sensitivity heatmap, scalability/burst/congestion/heterogeneity stress tests, runtime profiling.
- Results (10k): SVR 3.0% vs best heuristic EFT ~6-7%, fixed DRL 12%; latency 45.6 ms; 6.0 J/task; 0.261 ms/decision. Ablation: adaptive reward largest single gain.
- Limits: SLA-risk predictor used only as an RL state feature (not a direct ranking signal); no calibration; heavy DRL training (100k episodes); n=10 runs; no node failures; inconsistent numbers (3.0% vs 2.8%); node counts not stated clearly; DQN needs retraining per topology.
- Key for us: best template for EVALUATION RIGOUR (paired seeds, CI, t-test, Cohen's d, ablation, stress). Our novelty must differ: training-free-at-runtime, interpretable risk-score scheduling, calibrated probability, failure stress, fog (5 nodes)+cloud.

## P11 Abohamama, El-Ghamry, Hamouda 2022, J Netw Syst Manage 30:54 (Springer) DOI 10.1007/s10922-022-09664-6
Semi-dynamic real-time BoT scheduling cloud-fog. IGA-POP permutation GA orders tasks; min-EFT VM assignment; cloud only when fog saturated. Fitness w*MinMakespan/Makespan+(1-w)*MinCost/Cost, w=0.5; runs every tau. MATLAB. VMs 10/5,20/10,30/15 fog/cloud; fog 1000-2000 MIPS, cloud 3000-5000; 50-400 tasks 1000-20000 MI; deadline = arrival + exec on slowest VM + U[1,150]. Baselines FF, BF, GA, BLA; 10 runs metaheuristics (mean+-SD), heuristics once; brute-force optimality check 2-10 tasks. Metrics makespan, cost, failure rate (deadline miss), avg delay, run time. Failure 45.3% at 400 tasks on 10/5, 0% larger. Limits: no ML/prediction, deterministic estimates, no significance tests.
