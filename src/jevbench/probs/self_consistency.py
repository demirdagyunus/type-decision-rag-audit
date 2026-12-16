"""M2: self-consistency. Sample k times at temperature 0.7 and use the label frequencies
as probabilities. This is the fallback for models that do not return logprobs (for
example Claude). It costs k times as much and is reported separately in cost analysis.
"""

from collections import Counter


def frequency_distribution(samples: list[str], labels: list[str]) -> dict[str, float]:
    counts = Counter(sample for sample in samples if sample in labels)
    total = sum(counts.values())
    if total == 0:
        return {label: 0.0 for label in labels}
    return {label: counts.get(label, 0) / total for label in labels}
