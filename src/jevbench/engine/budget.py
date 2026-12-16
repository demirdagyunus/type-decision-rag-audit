"""Hard spend cap for a test block.

The total is the sum of `cost_usd` over every log whose run id starts with the block
prefix (`b_`, `c_` or `d_`), so it survives restarts. A run refuses to start when its
projection would cross the cap. Mid-run, the projection is only a chars/4 estimate, so
it aborts when the spend both doubles that estimate and exceeds it by more than five
cents. A one-cent rounding gap is not a runaway.

`count_cached=False` skips rows replayed from the disk cache. Block C uses that so a
decision Block A already paid for is not charged against the cap a second time. The
report still reads `cost_usd` on those rows, which keeps the pipeline's real price.
"""

import json

from jevbench.config import CONFIGS, load_yaml
from jevbench.logging.schema import CallLog
from jevbench.settings import Settings, get_settings

OVERRUN_FACTOR = 2.0
OVERRUN_MARGIN_USD = 0.05


def exceeds_projection(spent: float, projected: float) -> bool:
    return spent > projected * OVERRUN_FACTOR and spent - projected > OVERRUN_MARGIN_USD


def block_b_config() -> dict:
    return load_yaml(CONFIGS / "blockB.yaml")


def block_c_config() -> dict:
    return load_yaml(CONFIGS / "blockC.yaml")


def block_d_config() -> dict:
    return load_yaml(CONFIGS / "blockD.yaml")


def block_e_config() -> dict:
    return load_yaml(CONFIGS / "blockE.yaml")


def spent_usd(settings: Settings | None = None, prefix: str = "b_", count_cached: bool = True) -> float:
    settings = settings or get_settings()
    total = 0.0
    for path in sorted(settings.runs_dir.glob(f"{prefix}*/calls.jsonl")):
        with path.open() as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                if not count_cached and row.get("cached"):
                    continue
                total += float(row.get("cost_usd") or 0.0)
    return total


class BudgetExceeded(RuntimeError):
    """Raised when starting or continuing a run would cross the block cap."""


class Budget:
    def __init__(
        self,
        cap_usd: float | None = None,
        settings: Settings | None = None,
        prefix: str = "b_",
        count_cached: bool = True,
    ) -> None:
        self.settings = settings or get_settings()
        self.prefix = prefix
        self.count_cached = count_cached
        self.cap_usd = cap_usd if cap_usd is not None else float(block_b_config()["budget_usd"])

    @property
    def spent(self) -> float:
        return spent_usd(self.settings, self.prefix, self.count_cached)

    def check(self, projected_usd: float) -> None:
        """Refuse to start when the projection would cross the cap."""
        if self.spent + projected_usd > self.cap_usd:
            raise BudgetExceeded(
                f"projected ${projected_usd:.2f} on top of ${self.spent:.2f} spent "
                f"exceeds the ${self.cap_usd:.2f} cap"
            )

    def guard(self, rows: list[CallLog], projected_usd: float) -> None:
        """Abort mid-run when the spend runs away from this model's projection."""
        spent = sum(row.cost_usd for row in rows)
        if exceeds_projection(spent, projected_usd):
            raise BudgetExceeded(
                f"run spent ${spent:.4f}, past {OVERRUN_FACTOR:.0f}x its ${projected_usd:.4f} projection"
            )
