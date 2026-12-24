"""Filter the Azure Functions 2021 trace.

Usage: python scripts/prepare_trace.py <AzureFunctionsInvocationTraceForTwoWeeksJan2021.txt>
The archive is at https://github.com/Azure/AzurePublicDataset (folder data, CC-BY).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "data" / "raw" / "trace.npz"


def main(path):
    d = pd.read_csv(path)
    d["start"] = d.end_timestamp - d.duration
    d["day"] = (d.start // 86400).astype(int)
    stats = d.groupby(["app", "func"]).duration.agg(["count", "mean"])
    keep = stats[(stats["count"] >= 1000) & stats["mean"].between(0.05, 2)].reset_index()[["app", "func"]]
    keep["fid"] = range(len(keep))
    k = d.merge(keep, on=["app", "func"]).sort_values("start", kind="stable")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT, fid=k.fid.to_numpy(np.int16), start=k.start.to_numpy(),
                        duration=k.duration.to_numpy(), day=k.day.to_numpy(np.int8))
    print(f"{len(d):,} invocations read; {len(keep)} functions and {len(k):,} invocations kept")


if __name__ == "__main__":
    main(sys.argv[1])
