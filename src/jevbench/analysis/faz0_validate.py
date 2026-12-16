"""Faz 0 checks: Jev drift on 20 A1 + 20 A2 Block B items, and Clef-Flash sanity on the same items.

- Jev is re-called with a fresh salt (no cache) and compared to the Block B log rows.
- Clef-Flash: probabilities in [0, 1] and summing to 1; A1 (score) is re-asked with the
  criteria list reversed, and the expected relevance level is compared across orders.
"""

import asyncio
import json
import sys
from pathlib import Path

import numpy as np

from jevbench.clients.jev import JevClient
from jevbench.engine.jev_runner import JevRunner
from jevbench.engine.types import QuestionSpec
from jevbench.roles.blockB.run import _provider_pin
from jevbench.roles.blockB.specs import spec_for
from jevbench.roles.blockB.subset import load_subset, model_entry
from jevbench.settings import get_settings

JEV = "typesafe/jev-1.14"
CLEF = sys.argv[1] if len(sys.argv) > 1 else "cloudflare/clef-flash"
SALT = "faz0-recheck-20261127"


def old_rows(role: str) -> dict[str, dict]:
    path = next(Path("runs").glob(f"b_{role}-test-*")) / "calls.jsonl"
    rows = {}
    for line in path.open():
        row = json.loads(line)
        if row["model_requested"] == JEV and not row.get("warmup"):
            rows[row["example_id"]] = row
    return rows


def expected_level(probs: dict[str, float] | None, reverse: bool, n: int) -> float | None:
    if not probs:
        return None
    total = 0.0
    for key, p in probs.items():
        level = int(key)
        total += p * ((n - 1 - level) if reverse else level)
    return total


async def main() -> None:
    settings = get_settings()
    out = {}
    async with JevClient(settings) as client:
        runner = JevRunner(client, concurrency=8)
        for role in ("a1_rerank", "a2_filter"):
            items = (await load_subset(role, "test", settings=settings))[:20]
            spec = spec_for(role)
            old = old_rows(role)

            jev = await runner.run(spec, items, JEV, salt=SALT)
            agree, diffs = 0, []
            for d in jev:
                o = old[d.example_id]
                agree += d.label == o["decision"]
                if d.positive_prob is not None and o["meta"].get("positive_prob") is not None:
                    diffs.append(abs(d.positive_prob - o["meta"]["positive_prob"]))
                elif d.score is not None and o["meta"].get("score") is not None:
                    diffs.append(abs(d.score - o["meta"]["score"]))
            versions = {d.call.body.get("model") for d in jev if d.call and d.call.body}

            extra = _provider_pin(model_entry(CLEF))
            clef = await runner.run(spec, items, CLEF, salt=SALT, extra=extra)
            valid = [d for d in clef if d.valid]
            bad_probs = [
                d.example_id for d in valid
                if d.probabilities and (min(d.probabilities.values()) < -1e-9
                                        or max(d.probabilities.values()) > 1 + 1e-9
                                        or abs(sum(d.probabilities.values()) - 1) > 1e-3)
            ]
            providers = {d.call.body.get("provider") for d in clef if d.call and d.call.body}
            cost = sum((d.call.body.get("usage", {}) or {}).get("cost", 0) for d in clef if d.call and d.call.body)

            entry = {
                "jev_versions": sorted(v for v in versions if v),
                "jev_label_agreement": f"{agree}/{len(jev)}",
                "jev_mean_abs_prob_diff": float(np.mean(diffs)) if diffs else None,
                "clef_valid": f"{len(valid)}/{len(clef)}",
                "clef_bad_prob_rows": bad_probs,
                "clef_providers": sorted(p for p in providers if p),
                "clef_cost_usd": cost,
                "clef_jev_label_agreement": f"{sum(c.label == j.label for c, j in zip(clef, jev))}/{len(clef)}",
            }

            if spec.type == "score":
                n = len(spec.criteria)
                rev = QuestionSpec(name=spec.name, type=spec.type, instructions=spec.instructions,
                                   criteria=list(reversed(spec.criteria)), version="reversed",
                                   system_prompt=spec.system_prompt)
                for name, model, ex in (("clef", CLEF, extra), ("jev", JEV, None)):
                    fwd = clef if name == "clef" else jev
                    back = await runner.run(rev, items, model, salt=SALT, extra=ex)
                    pairs = [(expected_level(f.probabilities, False, n), expected_level(b.probabilities, True, n))
                             for f, b in zip(fwd, back) if f.valid and b.valid]
                    pairs = [(a, b) for a, b in pairs if a is not None and b is not None]
                    a, b = np.array(pairs).T if pairs else (np.array([]), np.array([]))
                    entry[f"{name}_order_test"] = {
                        "n": len(pairs),
                        "mean_abs_diff_expected_level": float(np.mean(np.abs(a - b))) if pairs else None,
                        "spearman": float(np.corrcoef(np.argsort(np.argsort(a)), np.argsort(np.argsort(b)))[0, 1])
                        if len(pairs) > 2 else None,
                    }
            out[role] = entry
    print(json.dumps(out, indent=2))


asyncio.run(main())
