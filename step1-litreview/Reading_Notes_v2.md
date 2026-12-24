# Reading notes, version 2 (23 December 2026)

Adds [12]-[16] and [18]-[23]. Notes for P1-P11 are unchanged and stay in Reading_Notes_v1.md. [17] (Xu et al., IMC 2021) is a data source for cloud delay, not a reviewed study.

## [12] Tuli, S., Casale, G., & Jennings, N. R. GOSH: Task scheduling using deep surrogate models in fog computing environments.
- Venue: IEEE Transactions on Parallel and Distributed Systems 33(11):2821-2833, DOI 10.1109/TPDS.2021.3136672 (IEEE, journal), 2022
- How read: Full text, extracted section by section
- Problem: QoS uncertainty is ignored by deterministic surrogate models
- Method: Natural Parameter Network surrogate with second-order gradient search
- Predictor: Yes: mean and spread of a combined energy and response-time score for a whole allocation
- Scheduler: Minimises a lower confidence bound over the task-to-host allocation each 300 s interval
- Data / simulator: 10 Azure VMs and a 50-host simulator; Bitbrains traces, DeFog benchmarks
- Baselines: POND, A3C, HGP, GOBI, GOBI*
- Metrics: Energy, response time, SLA violation rate, fairness, scheduling time
- Runs and statistics: 5 runs; no significance tests found
- Results: SLA violation rate 3.1% (GOSH) vs. 7.0% (GOBI*) on 50 hosts
- Limits: Predicts a system score, not a per-task miss probability; heavy online training
- Relevance: Uncertainty-aware fog scheduling exists; tests a workload change

## [13] Elmobark, N., & Tamim, N. Interpretable digital twin-safe scheduling for deadline-aware task allocation in dynamic fog-edge computing.
- Venue: Research Square preprint, DOI 10.21203/rs.3.rs-10750114/v1 (not peer reviewed), 2026
- How read: Full text, extracted section by section
- Problem: Deadline-aware allocation with queues, bursts, node failure and energy limits
- Method: Analytical digital twin with a hard safety mask, optionally fused with DRL
- Predictor: Analytical: response time and deadline-miss risk per candidate node; not learned from data
- Scheduler: Best twin score among nodes that pass the safety mask
- Data / simulator: Custom simulation; 15 nodes, 200 tasks per run; failure probability 0.01 per step
- Baselines: Shortest queue, safe heuristics, DQN, DDQN, PPO and safe variants
- Metrics: Miss ratio, response time, reward, overload, Brier score
- Runs and statistics: 30 matched runs; Wilcoxon with Holm correction; paired t-test
- Results: Safe heuristic 2.27% missed; digital twin 2.42% (difference not significant); Brier 0.0249
- Limits: No learned risk, cloud tier, workload shift or reliability curve; one configuration
- Relevance: CLOSEST WORK 3. Same decision variable as ours, obtained by formula

## [14] Yamsani, N., & Chenna Reddy, P. SLA aware deep reinforcement learning for adaptive EdgeCloud task scheduling.
- Venue: Scientific Reports 16:10037, DOI 10.1038/s41598-026-40237-8 (Springer Nature, journal), 2026
- How read: Full text, extracted section by section; some equations are images
- Problem: Deadline misses under mixed workloads
- Method: SLA tiers, a violation risk score and action pruning inside DRL
- Predictor: Weighted score from deadline, queue and violation history; no evidence that it is learned or calibrated
- Scheduler: DRL policy with unsafe actions pruned
- Data / simulator: Python discrete-event simulation; 4 or 5 edge nodes (text and table differ), 1 cloud; 50,000 synthetic tasks
- Baselines: FIFO, Round Robin, energy-aware greedy, DRL without SLA
- Metrics: SLA violation rate, latency, completion, energy
- Runs and statistics: Number of runs, spread and tests not reported
- Results: 6.3% violations vs. 14.6% for DRL without SLA
- Limits: Abstract and table disagree on the gains; no failures; latency and packet loss not modelled
- Relevance: Risk score inside DRL; similar system size to ours

## [15] Potti, V., & Babu, M. R. Risk-aware hierarchical meta-reinforcement learning with quantile regression LSTM framework for adaptive task prioritization and congestion avoidance offloading in fog-cloud systems.
- Venue: Future Internet 18(10):513, DOI 10.3390/fi18100513 (MDPI, journal), 2026
- How read: Text extracted; setup and ablation tables are images, not read
- Problem: Congestion and deadline risk under changing load
- Method: Quantile LSTM, graph network, PPO for region and SAC for server, meta-learning
- Predictor: Workload quantiles; P(completion > deadline) is defined but its estimation is not explained
- Scheduler: Risk above a margin forces a conservative region choice
- Data / simulator: Python simulation; 100-task scenario; other settings given only as images
- Baselines: SPOT, APDO, SCPO, WCSAC, ATAC, DSAC
- Metrics: Latency, waiting time, reward, forecast error
- Runs and statistics: Not reported
- Results: Mean response time 0.626 s for 100 tasks
- Limits: Risk never checked against outcomes; data not public; very heavy pipeline
- Relevance: Uses the same probability definition as ours, inside DRL

## [16] Sirjani, M. S., et al. Optimizing task scheduling in fog computing with deadline awareness.
- Venue: arXiv:2509.07378 (preprint), 2025
- How read: Full text, extracted section by section
- Problem: Energy, response time and deadline violations
- Method: Split nodes by traffic and tasks by deadline
- Predictor: None (tabular reinforcement learning only)
- Scheduler: Golden Eagle optimiser for short deadlines; reinforcement learning for long
- Data / simulator: MATLAB; 20 nodes, 200-600 synthetic tasks
- Baselines: GEO, GWO, WCLA+GA, ETFC
- Metrics: Energy, violation time, response time
- Runs and statistics: 50 runs, means only
- Results: Violation time 14% to 19% better than two baselines at 600 tasks
- Limits: No risk estimate; transmission delay ignored; no tests
- Relevance: Recent fog baseline without prediction

## [18] Vinitha, M., Patare, P. M., Modi, S. J., Gaurav, A., Ranade, M., Saraswati, B., & Sharma, A. K. Uncertainty-calibrated thermal-aware scheduling for deadline-constrained edge AI inference.
- Venue: International Journal of Artificial Intelligence and Machine Learning 6(6s):582-593, DOI 10.51483/ijaiml.6.6s.2026.582-593 (SvedbergOpen, journal), 2026
- How read: Full text, extracted section by section, key points checked twice
- Problem: Deterministic schedulers ignore latency and temperature uncertainty
- Method: UCTAS: LightGBM predictions wrapped in split conformal intervals
- Predictor: Yes: learned latency and temperature for each request on each node, with calibrated upper bounds
- Scheduler: Drops nodes whose upper bound misses the deadline; picks the lowest weighted score
- Data / simulator: Unnamed simulation; 5 nodes, 100,000 synthetic requests, 5-50 requests/s
- Baselines: FCFS, EDF, least-loaded, minimum latency, thermal-aware, uncalibrated
- Metrics: Deadline misses, thermal violations, interval coverage
- Runs and statistics: 10 runs, 95% CI; Friedman and Wilcoxon tests described but results not given
- Results: 11.2% missed vs. 23.2% (EDF) and 14.0% (uncalibrated) at 50 requests/s; 95.1% coverage
- Limits: No cloud; no fallback to a formula; robustness claimed without figures; results table holds placeholders
- Relevance: CLOSEST WORK 1. Learned and calibrated per-node prediction that picks the node

## [19] Puranik, P., & Sonare, S. Online confidence-gated LSTM-DQN for dynamic cloud resource allocation.
- Venue: International Journal of Wireless and Microwave Technologies 16(4):427-436, DOI 10.5815/ijwmt.2026.04.25 (MECS Press, journal), 2026
- How read: Full text, extracted section by section
- Problem: Schedulers rarely check whether a prediction can be trusted
- Method: LSTM forecast with a confidence score based on its last error
- Predictor: Next-step total workload; not per task and not a deadline-miss probability
- Scheduler: DQN picks the VM; forecast and confidence are inputs; no fallback scheduler described
- Data / simulator: Python simulation; 30 VMs, 850 tasks per run, synthetic trace
- Baselines: FCFS, Round Robin, RL, no-gate and no-predictor ablations, ABC-Q, A3C-style
- Metrics: Response time, SLA violations, utilisation, imbalance
- Runs and statistics: 5 seeds; paired t-test and Wilcoxon
- Results: No significant gain; violations 1.2% vs. 0% without the gate
- Limits: Tiny runs; no workload shift or failure test
- Relevance: CLOSEST WORK 2. Runtime check of a predictor; it showed no benefit

## [20] Sonmez, C., Tunca, C., Ozgovde, A., & Ersoy, C. Machine learning-based workload orchestrator for vehicular edge computing.
- Venue: IEEE Transactions on Intelligent Transportation Systems 22(4):2239-2251, DOI 10.1109/TITS.2020.3024233 (IEEE, journal), 2021
- How read: NOT full text: paywalled. Abstract, authors' public source code, and the description in [21]
- Problem: Choose edge, cloud via roadside unit or cloud via cellular for each task
- Method: Two-stage machine-learning orchestrator
- Predictor: Yes: one classifier per target predicts success or failure; one regressor per target predicts service time
- Scheduler: Lowest predicted service time among targets predicted to succeed; random if none
- Data / simulator: EdgeCloudSim
- Baselines: Not confirmed (paywalled); random, bandit and game-theory policies are in the public code
- Metrics: Failure rate, service time, QoE (from abstract, code and [21])
- Runs and statistics: Not confirmed (paywalled)
- Results: Not confirmed (paywalled)
- Limits: Hard yes/no label, no probability or calibration in the code; chooses a tier, not one of several nodes
- Relevance: Origin of the predict-success-then-place idea; must be cited and re-implemented

## [21] Peixoto, M. J. P., & Azim, A. Design and development of a machine learning-based task orchestrator for intelligent systems on edge networks.
- Venue: IEEE Access 11:33049-33060, DOI 10.1109/ACCESS.2023.3263483 (IEEE, journal), 2023
- How read: Full text, read directly
- Problem: The six models in [20] are costly to train
- Method: One Random Forest for all targets; Sobol feature selection
- Predictor: Yes: service time per target, with interval mean and variance
- Scheduler: Target with the lowest mean and variance of predicted service time
- Data / simulator: EdgeCloudSim; 100-1800 vehicles; 11.5 million records
- Baselines: Two-stage orchestrator [20], random
- Metrics: Failed tasks, overhead, network delay, QoE
- Runs and statistics: 10-fold CV for models; no repeated runs, intervals or tests reported
- Results: Fewer failed tasks than [20] above about 1,200 vehicles (figure only)
- Limits: Trained on successful tasks only; no miss probability or calibration check
- Relevance: Random Forest with uncertainty already used for target choice

## [22] Kalmani, V. H., Adamuthe, A. C., Kalmani, V. V., & Nirkhi, S. Reliable healthcare IoT scheduling using calibration and uncertainty aware learning.
- Venue: Discover Computing 29:835, DOI 10.1007/s10791-026-10786-7 (Springer, journal), 2026
- How read: Read directly up to Section 4.6; final discussion not read
- Problem: Predictions lose calibration when conditions change over time
- Method: META-TASC: gated ensemble of RF, XGB and MLP with a calibration loss
- Predictor: Yes: probability of adverse (attack) traffic, not of a missed deadline
- Scheduler: Risk sets the queue priority; no node choice
- Data / simulator: CIC IIoT 2025 and CIC-IoMT-2024 data; simulated queue of 8,000-10,000 tasks
- Baselines: FIFO, SJF, EDF; RF, XGB, LR, MLP, sigmoid RF
- Metrics: AUC, ECE, Brier, waiting time, deadline misses
- Runs and statistics: Chronological test is single-seed; no significance claimed for it
- Results: On later data ECE rose to 0.168 and the miss rate was 74.51% vs. 74.53% for EDF
- Limits: No runtime fallback; authors say shift detection or recalibration would be needed
- Relevance: Best evidence for our gap: calibration and scheduling gain fade under shift

## [23] Georgiades, M., Ioannou, I. I., Islam, H. Z., Ayaz, F., Hou, Y., & Ho, K.-H. Enhanced vehicular edge offloading through SLA-based deep reinforcement learning and risk-aware bandits.
- Venue: IEEE Transactions on Network and Service Management 23:8338-8351, DOI 10.1109/TNSM.2026.3742669 (IEEE, journal), 2026
- How read: Full text (accepted version), extracted section by section
- Problem: SLA-aware offloading under mobility
- Method: SRM-FA-UCB bandit and SLA-MA-PPO with an action mask
- Predictor: Empirical risk score per target; authors state it is not a calibrated probability
- Scheduler: Screen out risky targets, then pick the lowest index
- Data / simulator: Extended EdgeCloudSim; 200-1000 vehicles; code public
- Baselines: ATOA, BMSE, FA-UCB, PPO-GAE and screened heuristics
- Metrics: SLA violations, service time, energy, fairness
- Runs and statistics: 10 paired runs; 95% CI; Holm correction
- Results: 0.026% vs. 4.061% violations at 1000 vehicles; most of the gain came from the screening step
- Limits: Risk not calibrated; one topology; no benefit shown for adaptation after a load change
- Relevance: Shows simple risk screening can match complex selection; good evaluation model

## Other work checked and set aside
- AEGIS (arXiv:2605.02179, 2026): risk budgets for edge inference; risk is a formula score, stated not to be a probability.
- LLM agents for vehicle edge scheduling (arXiv:2608.19557, 2026): no learned deadline-miss predictor; finds small gains over a strong heuristic.
- Hybrid proactive edge-cloud management (arXiv:2511.16075, 2025): workload forecast added to a DQN state; no per-task risk.
- Trust-and-Switch interval scheduling (arXiv:2511.16194, 2025): theory of leaving bad predictions; not fog or deadline risk. Must be cited.
- ComFaaS-ML (DOI 10.1145/3785520.3785534, 2025): learned mean and tail latency for serverless placement. ONLY THE ABSTRACT was read; full text blocked. Read before writing the paper.
