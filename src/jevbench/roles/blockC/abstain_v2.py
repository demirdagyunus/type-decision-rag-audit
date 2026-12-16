"""Roadmap 1.3: re-select the abstain threshold on a larger dev set with a pre-registered rule.

The rule lives in `results/faz1/abstain_preregistration.json`, written before any dev call;
`select` applies exactly that rule and records the file's hash next to the result. The dev
set is 200 answerable questions plus 75 gold-removed copies per dataset, drawn from
questions that no Block C test set uses.

Dev contexts are built the way P5 builds them on test (Jev rerank → top-k → Jev filter),
once per context setting: `original` is the 100-question HotpotQA run's settings
(blockC.yaml), `hotpotqa` and `2wiki` are the expansion settings (calibration_<ds>.json).
"""

import asyncio
import copy
import hashlib
import json
from pathlib import Path

from jevbench.clients.jev import JevClient
from jevbench.clients.openrouter_chat import OpenRouterChatClient
from jevbench.data.hotpotqa import load_hotpotqa
from jevbench.data.sampling import _sample
from jevbench.data.twowiki import load_twowiki
from jevbench.data.types import QAExample
from jevbench.engine.budget import Budget, block_c_config
from jevbench.engine.jev_runner import JevRunner
from jevbench.engine.llm_runner import LLMRunner
from jevbench.engine.run import new_run_id
from jevbench.logging.jsonl import JsonlLogger
from jevbench.roles.blockC.estimate import project_plan
from jevbench.roles.blockC.queries import _has_two_supporting, _with_removed, load_block_c_examples, suite_examples
from jevbench.roles.blockC.run import suite_config
from jevbench.roles.blockC.stages import StageDeps, filter_passages, rerank, sufficiency
from jevbench.settings import Settings, get_settings

SETTINGS = {"original": "hotpotqa", "hotpotqa": "hotpotqa", "2wiki": "2wiki"}


def prereg_path(settings: Settings) -> Path:
    return settings.results_dir / "faz1" / "abstain_preregistration.json"


def result_path(settings: Settings) -> Path:
    return settings.results_dir / "faz1" / "abstain_v2_dev.json"


def load_rule(settings: Settings) -> tuple[dict, str]:
    path = prereg_path(settings)
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing: write the rule before running the dev set")
    raw = path.read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()[:16]


def setting_config(setting: str, settings: Settings | None = None) -> dict:
    if setting == "original":
        return copy.deepcopy(block_c_config())
    return suite_config(setting, settings)


def test_ids() -> set[str]:
    """Base question ids of every Block C test set."""
    cfg = block_c_config()
    ids = {ex.example_id for ex in load_block_c_examples(cfg) if ex.answerable}
    for dataset in ("hotpotqa", "2wiki"):
        ids |= {ex.example_id for ex in suite_examples(dataset, "test", cfg) if ex.answerable}
    return ids


def dev_set(dataset: str, rule: dict) -> list[QAExample]:
    excluded = test_ids()
    if dataset == "hotpotqa":
        pool = load_hotpotqa("validation")
    elif dataset == "2wiki":
        pool = load_twowiki("validation")
    else:
        raise ValueError(f"unknown dataset {dataset!r}")
    pool = sorted((ex for ex in pool if _has_two_supporting(ex) and ex.example_id not in excluded),
                  key=lambda ex: ex.example_id)
    answerable = _sample(pool, int(rule["dev_answerable"]), int(rule["seed"]))
    examples = _with_removed(answerable, int(rule["dev_unanswerable"]))
    overlap = {ex.example_id.split("#")[0] for ex in examples} & excluded
    if overlap:
        raise AssertionError(f"{len(overlap)} dev questions are in a test set")
    return examples


def thresholds(rule: dict) -> list[float]:
    grid = rule["grid"]
    count = int(round((grid["stop"] - grid["start"]) / grid["step"]))
    return [round(grid["start"] + i * grid["step"], 4) for i in range(count + 1)]


def sweep(answerable: list[float | None], removed: list[float | None], rule: dict) -> list[dict]:
    def rate(probs: list[float | None], threshold: float) -> float:
        return sum(1 for p in probs if p is not None and p < threshold) / len(probs) if probs else 0.0

    return [{"threshold": t, "false_abstention": rate(answerable, t), "true_abstention": rate(removed, t)}
            for t in thresholds(rule)]


def choose(points: list[dict], rule: dict) -> dict:
    """Highest true abstention with false abstention at most the cap; ties to the lowest threshold."""
    ok = [p for p in points if p["false_abstention"] <= float(rule["max_false_abstention"])]
    return max(ok, key=lambda p: (p["true_abstention"], -p["threshold"]))


async def _score(examples: list[QAExample], cfg: dict, deps: StageDeps, logger: JsonlLogger) -> dict[str, dict]:
    async def one(example: QAExample) -> tuple[str, dict]:
        passages, rows = await rerank(example, "jev", int(cfg["context_top_k"]["reranked"]), deps)
        passages, filter_rows = await filter_passages(example, passages, "jev", deps)
        prob, abstain_rows = await sufficiency(example, passages, "jev", deps)
        for row in rows + filter_rows + abstain_rows:
            logger.write(row)
        return example.example_id, {"p": prob, "answerable": bool(example.answerable),
                                    "n_passages": len(passages)}

    out: dict[str, dict] = {}
    batch = int(cfg["concurrency"])
    for start in range(0, len(examples), batch):
        for key, value in await asyncio.gather(*(one(ex) for ex in examples[start:start + batch])):
            out[key] = value
    return out


async def run_dev(settings: Settings | None = None) -> Path:
    """Score the dev sets (Jev calls only), then select one threshold per context setting."""
    settings = settings or get_settings()
    rule, digest = load_rule(settings)
    base = block_c_config()
    budget = Budget(cap_usd=float(base["expansion"]["budget_usd"]), settings=settings,
                    prefix=str(base["expansion"]["budget_prefix"]), count_cached=False)
    payload: dict = {"rule": rule, "rule_sha256_16": digest, "settings": {}}
    async with OpenRouterChatClient(settings) as chat, JevClient(settings) as jev:
        for dataset, names in rule["settings"].items():
            examples = dev_set(dataset, rule)
            for name in names:
                cfg = setting_config(name, settings)
                # Upper bound: includes a G-small answer per question that this run never asks for.
                budget.check(project_plan(examples, ["P5"], ["small"], cfg).new_spend_usd)
                logger = JsonlLogger(new_run_id(f"cx_abstaindev-{name}", "dev"), settings)
                deps = StageDeps(
                    jev=JevRunner(jev, concurrency=int(cfg["concurrency"])),
                    llm=LLMRunner(chat, concurrency=int(cfg["concurrency"])), cross=None, cfg=cfg,
                    jev_model=cfg["jev"]["id"], decision_llm=cfg["decision_llm"],
                    judge_llm=cfg["judge_llm"], run_id=logger.path.parent.name, variant="abstain-dev",
                )
                scored = await _score(examples, cfg, deps, logger)
                answerable = [v["p"] for v in scored.values() if v["answerable"]]
                removed = [v["p"] for v in scored.values() if not v["answerable"]]
                points = sweep(answerable, removed, rule)
                chosen = choose(points, rule)
                payload["settings"][name] = {
                    "dataset": dataset, "run_id": logger.path.parent.name,
                    "dev_answerable": len(answerable), "dev_removed": len(removed),
                    "invalid": sum(1 for p in answerable + removed if p is None),
                    "old_threshold": float(cfg["thresholds"]["abstain"]),
                    "old_point": next(p for p in points
                                      if abs(p["threshold"] - float(cfg["thresholds"]["abstain"])) < 1e-9),
                    "chosen": chosen, "sweep": points,
                    "probabilities": {k: v["p"] for k, v in scored.items()},
                }
    path = result_path(settings)
    path.write_text(json.dumps(payload, indent=2) + "\n")
    path.with_suffix(".md").write_text(_markdown(payload))
    return path


def chosen_threshold(setting: str, settings: Settings | None = None) -> float:
    settings = settings or get_settings()
    payload = json.loads(result_path(settings).read_text())
    return float(payload["settings"][setting]["chosen"]["threshold"])


def _markdown(payload: dict) -> str:
    rule = payload["rule"]
    lines = [
        "# Abstain threshold on the new dev sets (roadmap 1.3)",
        "",
        f"Pre-registered rule (sha256 {payload['rule_sha256_16']}): highest true abstention with false "
        f"abstention ≤ {rule['max_false_abstention']:.0%}, grid {rule['grid']['start']}–{rule['grid']['stop']} "
        f"step {rule['grid']['step']}, ties to the lowest threshold.",
        "",
        "| setting | dev (ans / removed) | invalid | old threshold | old false / true abs | "
        "new threshold | new false / true abs |",
        "|---|---|---:|---:|---|---:|---|",
    ]
    for name, s in payload["settings"].items():
        old, new = s["old_point"], s["chosen"]
        lines.append(
            f"| {name} | {s['dev_answerable']} / {s['dev_removed']} | {s['invalid']} | {s['old_threshold']:g} | "
            f"{old['false_abstention']:.1%} / {old['true_abstention']:.1%} | {new['threshold']:g} | "
            f"{new['false_abstention']:.1%} / {new['true_abstention']:.1%} |"
        )
    return "\n".join(lines) + "\n"
