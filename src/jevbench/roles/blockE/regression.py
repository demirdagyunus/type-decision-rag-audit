"""Alarm when a new model version changes the frozen gold decisions."""

from typing import Any


def regression_status(
    current: dict[str, Any],
    previous: dict[str, Any] | None,
    limit: float,
) -> tuple[str, float]:
    """Return (established | stable | alarm, change rate).

    A missing snapshot establishes the baseline. A later snapshot alarms when the
    share of shared questions whose label moved exceeds `limit`.
    """
    if previous is None:
        return "established", 0.0
    shared = [key for key in current.get("labels", {}) if key in previous.get("labels", {})]
    if not shared:
        return "alarm", 1.0
    changed = sum(current["labels"][key] != previous["labels"][key] for key in shared)
    rate = changed / len(shared)
    if current.get("model") != previous.get("model") and rate > limit:
        return "alarm", rate
    if rate > limit:
        return "alarm", rate
    return "stable", rate
