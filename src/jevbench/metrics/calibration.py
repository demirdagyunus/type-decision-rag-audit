"""Calibration metrics: ECE with 15 bins, Brier score, AUROC, reliability diagram data."""

from dataclasses import dataclass, field

import numpy as np
from sklearn.metrics import brier_score_loss, roc_auc_score

N_BINS = 15


@dataclass
class ReliabilityBin:
    lower: float
    upper: float
    count: int
    mean_confidence: float
    accuracy: float


@dataclass
class Calibration:
    ece: float
    brier: float
    auroc: float | None
    bins: list[ReliabilityBin] = field(default_factory=list)


def calibration(probabilities: list[float], labels: list[bool], n_bins: int = N_BINS) -> Calibration:
    """`probabilities` are p(positive); `labels` are the binary gold labels."""
    probs = np.asarray(probabilities, dtype=float)
    gold = np.asarray(labels, dtype=bool)
    if len(probs) == 0:
        return Calibration(ece=0.0, brier=0.0, auroc=None)

    edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    bins: list[ReliabilityBin] = []
    for index in range(n_bins):
        upper = probs < edges[index + 1] if index < n_bins - 1 else probs <= edges[index + 1]
        in_bin = (probs >= edges[index]) & upper
        count = int(in_bin.sum())
        if count == 0:
            continue
        mean_confidence = float(probs[in_bin].mean())
        accuracy = float(gold[in_bin].mean())
        ece += count / len(probs) * abs(accuracy - mean_confidence)
        bins.append(ReliabilityBin(float(edges[index]), float(edges[index + 1]), count, mean_confidence, accuracy))

    auroc: float | None = None
    if gold.any() and (~gold).any():
        auroc = float(roc_auc_score(gold, probs))

    return Calibration(ece=float(ece), brier=float(brier_score_loss(gold, probs)), auroc=auroc, bins=bins)
