Feasibility check, 23 December 2026. Planning only: not project code, and not results for the paper.
prep.py  filters the Azure Functions 2021 trace (download it first; paths are at the top of the file)
sim.py   small fog-cloud model, formula risk, learned risk and run-time check
a.py     trains and saves the predictors
b.py     compares prediction accuracy under each change
c.py     compares schedulers (ten seeds); this version includes 2% random probing
d.py     effect of training-set size
e.py     run-time check with 0% and 5% random probing
Order: prep, a, b, c, d, e.
all_runs.csv  results of every c.py run
