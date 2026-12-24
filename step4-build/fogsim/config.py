"""Simulation settings. Sources are given in Table 3 of Test_Plan_v2; values marked
(assumption) are ours and have no published source."""
from dataclasses import dataclass

REFERENCE_MIPS = 4000.0  # task work is expressed in seconds on a node of this speed


@dataclass(frozen=True)
class SystemConfig:
    fog_mips: tuple = (2000.0, 3000.0, 4000.0, 5000.0, 6000.0)
    fog_delay_s: tuple = (0.001, 0.0015, 0.002, 0.0025, 0.003)
    cloud_mips: float = 10000.0          # assumption
    cloud_delay_s: float = 0.060         # total added cloud delay, nominal
    uplink_bytes_per_s: float = 50e6 / 8  # shared 50 Mbps uplink (assumption)
    cloud_share_cap: float | None = 0.20  # largest long-run share sent to the cloud
    cap_burst: float = 10.0              # tasks that may exceed the cap briefly (assumption)
    dispatch_interval_s: float = 0.010   # assumption
    theta: float = 0.5                   # risk threshold of the dispatch rule
    fog_power_w: tuple = (80.0, 200.0)   # active power of the slowest and fastest node
    idle_power_ratio: float = 0.65
    cloud_price_per_s: float = 1.0       # relative units (assumption)
    cloud_price_per_mb: float = 0.1      # relative units (assumption)

    @property
    def n_fog(self):
        return len(self.fog_mips)

    @property
    def fog_speeds(self):
        return tuple(m / REFERENCE_MIPS for m in self.fog_mips)

    @property
    def cloud_speed(self):
        return self.cloud_mips / REFERENCE_MIPS


@dataclass(frozen=True)
class CheckConfig:
    """Run-time check. Starting values of Test_Plan_v2, Section 6.1."""
    window: int = 50
    margin: float = 0.02
    min_outcomes: int = 20
    probe_share: float = 0.0
    recent_s: float = 30.0      # outcomes older than this do not count as recent (probing, shared_recent)
    shared_evidence: bool = False
    shared_recent: bool = False  # share when a node lacks outcomes from the last recent_s
    full_feedback: bool = False


WARMUP_SHARE = 0.10
TASKS_PER_RUN = 5000
CONDITIONS = ("C0", "C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8")
