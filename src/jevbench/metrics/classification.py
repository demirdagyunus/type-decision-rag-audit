"""Binary and multiclass classification metrics."""

from dataclasses import dataclass

from sklearn.metrics import accuracy_score, f1_score, precision_recall_fscore_support


@dataclass
class BinaryScores:
    precision: float
    recall: float
    f1: float
    accuracy: float
    support_positive: int
    support_negative: int


def binary_scores(gold: list[bool], predicted: list[bool]) -> BinaryScores:
    precision, recall, f1, _ = precision_recall_fscore_support(
        gold, predicted, average="binary", zero_division=0, pos_label=True
    )
    return BinaryScores(
        precision=float(precision),
        recall=float(recall),
        f1=float(f1),
        accuracy=float(accuracy_score(gold, predicted)) if gold else 0.0,
        support_positive=sum(gold),
        support_negative=len(gold) - sum(gold),
    )


def multiclass_scores(gold: list[str], predicted: list[str], labels: list[str]) -> dict[str, float]:
    return {
        "accuracy": float(accuracy_score(gold, predicted)) if gold else 0.0,
        "macro_f1": float(f1_score(gold, predicted, labels=labels, average="macro", zero_division=0)),
    }
