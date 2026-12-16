"""Agreement with human labels: Spearman correlation and Cohen's kappa."""

from scipy.stats import spearmanr
from sklearn.metrics import cohen_kappa_score, roc_auc_score


def spearman(scores: list[float], grades: list[float]) -> float | None:
    if len(scores) < 2 or len(set(grades)) < 2:
        return None
    rho, _ = spearmanr(scores, grades)
    return None if rho != rho else float(rho)  # NaN guard


def auroc(scores: list[float], labels: list[bool]) -> float | None:
    if len(set(labels)) < 2:
        return None
    return float(roc_auc_score(labels, scores))


def cohens_kappa(gold: list[int], predicted: list[int]) -> float:
    if not gold:
        return 0.0
    return float(cohen_kappa_score(gold, predicted))
