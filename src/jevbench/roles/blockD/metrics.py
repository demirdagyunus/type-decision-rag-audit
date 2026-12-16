"""Percentiles, rank correlation and the latency knee. Mean is available and not the headline."""

import math
import re
from collections import Counter

from jevbench.clients.base import CallResult


def percentile(values: list[float], percent: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = math.ceil(percent / 100 * len(ordered)) - 1
    return ordered[min(len(ordered) - 1, max(0, rank))]


def mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def server_latency_ms(result: CallResult) -> float | None:
    """Server time from the body or a Server-Timing header, when the response has one."""
    usage = result.body.get("usage") if isinstance(result.body.get("usage"), dict) else {}
    for key in ("server_latency_ms", "latency_ms", "total_time_ms"):
        value = usage.get(key)
        if isinstance(value, (int, float)):
            return float(value)
    header = result.headers.get("server-timing", "")
    match = re.search(r"dur=([0-9.]+)", header)
    if match:
        return float(match.group(1))
    return None


def network_share(client_ms: float, server_ms: float | None) -> float | None:
    if server_ms is None or client_ms <= 0:
        return None
    return max(0.0, client_ms - server_ms) / client_ms


def _ranks(values: list[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda index: values[index])
    ranks = [0.0] * len(values)
    cursor = 0
    while cursor < len(order):
        end = cursor
        while end + 1 < len(order) and values[order[end + 1]] == values[order[cursor]]:
            end += 1
        average = (cursor + end) / 2 + 1
        for position in range(cursor, end + 1):
            ranks[order[position]] = average
        cursor = end + 1
    return ranks


def spearman(left: list[float], right: list[float]) -> float | None:
    if len(left) < 2 or len(left) != len(right):
        return None
    left_ranks, right_ranks = _ranks(left), _ranks(right)
    left_mean = mean(left_ranks)
    right_mean = mean(right_ranks)
    numerator = sum((a - left_mean) * (b - right_mean) for a, b in zip(left_ranks, right_ranks, strict=True))
    left_scale = math.sqrt(sum((a - left_mean) ** 2 for a in left_ranks))
    right_scale = math.sqrt(sum((b - right_mean) ** 2 for b in right_ranks))
    if left_scale == 0 or right_scale == 0:
        return None
    return numerator / (left_scale * right_scale)


def gold_rank(scores: list[float | None], gold_index: int) -> int | None:
    """1-based rank of the planted chunk. Ties take the best rank."""
    gold = scores[gold_index] if 0 <= gold_index < len(scores) else None
    if gold is None:
        return None
    better = sum(1 for score in scores if score is not None and score > gold)
    return better + 1


def latency_knee(levels: list[tuple[int, float, float]]) -> int | None:
    """First concurrency whose p95 doubles the quiet p95, or whose error rate exceeds 1%."""
    if not levels:
        return None
    quiet = levels[0][1]
    for concurrency, p95, error_rate in levels[1:]:
        if quiet > 0 and p95 >= 2 * quiet:
            return concurrency
        if error_rate > 0.01:
            return concurrency
    return None


def decision_change_rate(labels: list[str]) -> float:
    if not labels:
        return 0.0
    majority = Counter(labels).most_common(1)[0][0]
    return sum(label != majority for label in labels) / len(labels)


def classify_error(status: int, error_type: str, message: str) -> str:
    if error_type == "timeout" or status == 408:
        return "timeout"
    if status == 429 or error_type == "http_429":
        return "rate_limit"
    if 500 <= status <= 599:
        return "server"
    if status == 400:
        lowered = message.lower()
        if any(word in lowered for word in ("context", "token", "too long", "length")):
            return "context_limit"
        return "bad_request"
    if status == 0:
        return error_type or "transport"
    if status == 200:
        return "ok"
    return f"http_{status}"


def message_parseable(status: int, error_type: str, message: str) -> bool:
    if status == 200:
        return True
    return bool(error_type) and (bool(message) or error_type in {"timeout", "transport"})
