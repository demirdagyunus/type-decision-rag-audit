"""The labeled set Block E replays. It is the Block C HotpotQA slice, so the logs join."""

from jevbench.data.types import QAExample
from jevbench.roles.blockC.queries import load_block_c_examples


def stratum_of(example: QAExample) -> str:
    return "answerable" if example.answerable else "gold-removed"


def load_gold() -> list[QAExample]:
    return load_block_c_examples()


def robustness_slice(examples: list[QAExample], answerable: int, unanswerable: int) -> list[QAExample]:
    yes = [ex for ex in examples if ex.answerable][:answerable]
    no = [ex for ex in examples if not ex.answerable][:unanswerable]
    return yes + no
