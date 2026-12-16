"""The Block C question sets: answerable multi-hop items plus gold-removed copies.

The original set is a seeded slice of the A2 test split, so a Jev relevance decision
on one of its passages has the same request body as Block A and is served from the
disk cache. The gold-removed copies are the unanswerable half of the A4 ablation: the
right behaviour there is to abstain.

The expansion adds a larger, independent test set per dataset and a dev set for
choosing thresholds:

  hotpotqa  dev = the A2 dev split; test = the A2 test split minus the 100 questions
            the original Block C run used (and tuned v2 against).
  2wiki     dev and test are disjoint stratified samples of the validation split.
"""

from dataclasses import replace

from jevbench.data.sampling import _sample, split_dev_test
from jevbench.data.twowiki import load_twowiki
from jevbench.data.types import QAExample
from jevbench.engine.budget import block_c_config
from jevbench.roles.a2_filter.run import load_split
from jevbench.roles.a4_abstention.items import hotpot_ablation

DATASETS = ("hotpotqa", "2wiki")


def _with_removed(answerable: list[QAExample], unanswerable: int) -> list[QAExample]:
    marked = [replace(ex, answerable=True) for ex in answerable]
    removed = [ex for ex in hotpot_ablation(marked[:unanswerable]) if not ex.answerable]
    return marked + removed


def load_block_c_examples(cfg: dict | None = None) -> list[QAExample]:
    cfg = cfg or block_c_config()
    chosen = _sample(load_split("test"), int(cfg["questions"]), int(cfg["seed"]))
    return _with_removed(chosen, int(cfg["unanswerable"]))


def _has_two_supporting(example: QAExample) -> bool:
    return len(example.supporting_ids) >= 2


def suite_examples(dataset: str, split: str, cfg: dict | None = None) -> list[QAExample]:
    """Answerable questions plus gold-removed copies for one expansion split."""
    cfg = cfg or block_c_config()
    spec = cfg["expansion"]["datasets"][dataset]
    seed = int(cfg["seed"])
    if dataset == "hotpotqa":
        if split == "dev":
            answerable = list(load_split("dev"))
        else:
            used = {ex.example_id for ex in load_block_c_examples(cfg) if ex.answerable}
            fresh = [ex for ex in load_split("test") if ex.example_id not in used]
            answerable = _sample(fresh, int(spec["test"]), seed)
    elif dataset == "2wiki":
        pool = [ex for ex in load_twowiki("validation") if _has_two_supporting(ex)]
        dev, test = split_dev_test(pool, int(spec["dev"]), int(spec["test"]), seed=seed,
                                   stratum_of=lambda ex: ex.stratum)
        answerable = dev if split == "dev" else test
    else:
        raise ValueError(f"unknown Block C dataset {dataset!r}")
    removed = int(spec["dev_unanswerable"] if split == "dev" else spec["unanswerable"])
    return _with_removed(answerable[: int(spec["dev"])] if split == "dev" else answerable, removed)
