"""Run Block D against the hosted Jev service and log every call.

Latency cells are sent one at a time, with the disk cache off, so a row's
`latency_ms` is the service rather than a replay. Load cells are concurrent on
purpose: that is the measurement.
"""

import asyncio
import time
from typing import Any

import httpx

from jevbench.clients.base import CallResult
from jevbench.clients.jev import JevClient
from jevbench.engine.budget import Budget, block_d_config
from jevbench.engine.run import new_run_id
from jevbench.engine.usage import model_returned, provider_of, usage_of
from jevbench.logging.jsonl import JsonlLogger
from jevbench.logging.schema import CallLog
from jevbench.roles.blockD.estimate import project_block_d
from jevbench.roles.blockD.fallback import rank_or_keep
from jevbench.roles.blockD.metrics import server_latency_ms
from jevbench.roles.blockD.payloads import QUERY, chunks_for, questions_for, state_for, text_for_tokens
from jevbench.settings import Settings, get_settings


def _row(
    result: CallResult, *, run_id: str, role: str, variant: str, example_id: str,
    model: str, meta: dict[str, Any],
) -> CallLog:
    input_tokens, output_tokens, cost = usage_of(result)
    answers = result.body.get("answers") if isinstance(result.body.get("answers"), dict) else {}
    return CallLog(
        run_id=run_id, test_block="D", role=role, variant=variant, example_id=example_id,
        dataset="synthetic", model_requested=model, model_returned=model_returned(result, model),
        provider_served=provider_of(result), decision=answers, prob_method="jev",
        valid_output=result.ok and bool(answers), input_tokens=input_tokens, output_tokens=output_tokens,
        cost_usd=cost, t_start=result.t_start, t_end=result.t_end, latency_ms=result.latency_ms,
        server_latency_ms=server_latency_ms(result), http_status=result.status, error_type=result.error_type,
        error_message=result.error_message, retries=result.retries, cached=result.cached, meta=meta,
    )


class _Session:
    def __init__(self, client: JevClient, logger: JsonlLogger, model: str, budget: Budget) -> None:
        self.client = client
        self.logger = logger
        self.model = model
        self.budget = budget
        self.run_id = logger.path.parent.name
        self._seq = 0

    async def call(
        self, *, role: str, variant: str, state: Any, questions: dict[str, Any], meta: dict[str, Any],
    ) -> CallResult:
        self._seq += 1
        result = await self.client.decide(
            self.model, state, questions, salt=f"d-{role}-{variant}-{self._seq}-{time.time_ns()}",
            use_cache=False,
        )
        retry_after = result.headers.get("retry-after")
        if retry_after:
            try:
                meta = {**meta, "retry_after_s": float(retry_after)}
            except ValueError:
                meta = {**meta, "retry_after_s": retry_after}
        self.logger.write(_row(
            result, run_id=self.run_id, role=role, variant=variant, example_id=f"{role}-{self._seq}",
            model=self.model, meta=meta,
        ))
        return result


def _baseline_body(cfg: dict) -> tuple[dict, dict]:
    base = cfg["baseline"]
    chunks = chunks_for(int(base["chunks"]), int(base["chunk_tokens"]))
    return state_for(chunks), questions_for(str(base["primitive"]), int(base["questions"]))


async def _repeat(session: _Session, role: str, variant: str, state: Any, questions: dict, meta: dict, times: int,
                  ) -> None:
    for index in range(times):
        await session.call(role=role, variant=variant, state=state, questions=questions,
                           meta={**meta, "repeat": index})


async def _d1(session: _Session, cfg: dict) -> None:
    base = cfg["baseline"]
    sweeps = cfg["sweeps"]
    state, questions = _baseline_body(cfg)
    print(f"D1 cold: idle {int(cfg['cold_idle_s'])}s", flush=True)
    await asyncio.sleep(int(cfg["cold_idle_s"]))
    await session.call(role="d1", variant="cold", state=state, questions=questions,
                       meta={"factor": "temperature", "level": "cold"})
    print(f"D1 baseline: {int(base['repeats'])} warm calls", flush=True)
    await _repeat(session, "d1", "baseline", state, questions,
                  {"factor": "baseline", "level": "warm"}, int(base["repeats"]))

    for count in sweeps["chunks"]:
        if int(count) == int(base["chunks"]):
            continue
        body = state_for(chunks_for(int(count), int(sweeps["chunk_tokens"])))
        print(f"D1 chunks={count}", flush=True)
        await _repeat(session, "d1", f"chunks-{count}", body, questions_for("noul", 1),
                      {"factor": "chunks", "level": int(count)}, int(sweeps["repeats"]))

    for target in sweeps["token_targets"]:
        body = state_for([text_for_tokens(int(target))])
        print(f"D1 tokens={target}", flush=True)
        await _repeat(session, "d1", f"tokens-{target}", body, questions_for("noul", 1),
                      {"factor": "tokens", "level": int(target)}, int(sweeps["repeats"]))

    for count in sweeps["question_counts"]:
        if int(count) == 1:
            continue
        print(f"D1 questions={count}", flush=True)
        await _repeat(session, "d1", f"questions-{count}", state, questions_for("noul", int(count)),
                      {"factor": "questions", "level": int(count)}, int(sweeps["repeats"]))

    for primitive in sweeps["primitives"]:
        if primitive == base["primitive"]:
            continue
        print(f"D1 primitive={primitive}", flush=True)
        await _repeat(session, "d1", f"primitive-{primitive}", state, questions_for(str(primitive), 1),
                      {"factor": "primitive", "level": primitive}, int(sweeps["repeats"]))


async def _wave(session: _Session, concurrency: int, role: str, variant: str, meta: dict) -> None:
    state = state_for(chunks_for(1, 200))
    questions = questions_for("noul", 1)

    async def one(index: int) -> None:
        await session.call(role=role, variant=variant, state=state, questions=questions,
                           meta={**meta, "concurrency": concurrency, "index": index})

    await asyncio.gather(*(one(index) for index in range(concurrency)))


async def _d2(session: _Session, cfg: dict) -> None:
    for level in cfg["concurrency_levels"]:
        for wave in range(int(cfg["waves"])):
            print(f"D2 concurrency={level} wave={wave}", flush=True)
            await _wave(session, int(level), "d2", "load", {"phase": "load", "wave": wave})
    print(f"D2 soak: {int(cfg['soak_seconds'])}s at concurrency {int(cfg['soak_concurrency'])}", flush=True)
    await _soak(session, int(cfg["soak_seconds"]), int(cfg["soak_concurrency"]))
    print(f"D2 burst: idle {int(cfg['burst_idle_s'])}s then {int(cfg['burst_concurrency'])}", flush=True)
    await asyncio.sleep(int(cfg["burst_idle_s"]))
    await _wave(session, int(cfg["burst_concurrency"]), "d2", "burst", {"phase": "burst"})
    await _recover(session)


async def _soak(session: _Session, seconds: int, concurrency: int) -> None:
    stop_at = time.perf_counter() + seconds
    state = state_for(chunks_for(1, 200))
    questions = questions_for("noul", 1)

    async def worker() -> None:
        while time.perf_counter() < stop_at:
            await session.call(role="d2", variant="soak", state=state, questions=questions,
                               meta={"phase": "soak", "concurrency": concurrency})

    await asyncio.gather(*(worker() for _ in range(concurrency)))


async def _recover(session: _Session) -> None:
    rows = [row for row in session.logger.read() if row.http_status == 429]
    delay = 2.0
    if rows:
        header = rows[-1].meta.get("retry_after_s")
        if isinstance(header, (int, float)):
            delay = float(header)
    await asyncio.sleep(delay)
    await session.call(role="d2", variant="recovery", state=state_for(chunks_for(1, 80)),
                       questions=questions_for("noul", 1), meta={"phase": "recovery", "after_s": delay})


def _scores(result: CallResult, count: int, single_key: str) -> list[float | None]:
    answers = result.body.get("answers") if isinstance(result.body.get("answers"), dict) else {}
    scores: list[float | None] = []
    for index in range(count):
        key = single_key if count == 1 else f"q{index}"
        answer = answers.get(key) if isinstance(answers.get(key), dict) else {}
        value = answer.get("score")
        scores.append(float(value) if isinstance(value, (int, float)) else None)
    return scores


async def _d3(session: _Session, cfg: dict) -> None:
    count = int(cfg["batch_chunks"])
    gold = count // 3
    texts = chunks_for(count, int(cfg["batch_chunk_tokens"]), gold_index=gold)
    print("D3 S1 one payload", flush=True)
    result = await session.call(
        role="d3", variant="S1", state=state_for(texts), questions=questions_for("score", count),
        meta={"strategy": "S1", "gold_index": gold, "chunks": count},
    )
    s1 = _scores(result, count, "relevance")
    # The logged row was written before we knew the scores. A second meta-only row keeps them
    # next to the call without rewriting history.
    session.logger.write(CallLog(
        run_id=session.run_id, test_block="D", role="d3", variant="S1-scores", example_id="S1-scores",
        dataset="synthetic", model_requested=session.model, valid_output=result.ok, prob_method="jev",
        meta={"strategy": "S1", "gold_index": gold, "scores": s1},
    ))

    print("D3 S2 one request per chunk", flush=True)
    s2: list[float | None] = [None] * count

    async def one(index: int) -> None:
        single = await session.call(
            role="d3", variant="S2", state=state_for([texts[index]]), questions=questions_for("score", 1),
            meta={"strategy": "S2", "chunk": index, "gold_index": gold},
        )
        parsed = _scores(single, 1, "relevance")
        s2[index] = parsed[0] if parsed else None

    await asyncio.gather(*(one(index) for index in range(count)))
    session.logger.write(CallLog(
        run_id=session.run_id, test_block="D", role="d3", variant="S2-scores", example_id="S2-scores",
        dataset="synthetic", model_requested=session.model, valid_output=True, prob_method="jev",
        meta={"strategy": "S2", "gold_index": gold, "scores": s2},
    ))

    groups = int(cfg["batch_groups"])
    width = count // groups
    print(f"D3 S3 {groups} requests x {width} chunks", flush=True)
    s3: list[float | None] = [None] * count

    async def group(start: int) -> None:
        part = texts[start:start + width]
        grouped = await session.call(
            role="d3", variant="S3", state=state_for(part), questions=questions_for("score", width),
            meta={"strategy": "S3", "start": start, "gold_index": gold},
        )
        parsed = _scores(grouped, width, "relevance")
        for offset, score in enumerate(parsed):
            s3[start + offset] = score

    await asyncio.gather(*(group(start) for start in range(0, count, width)))
    session.logger.write(CallLog(
        run_id=session.run_id, test_block="D", role="d3", variant="S3-scores", example_id="S3-scores",
        dataset="synthetic", model_requested=session.model, valid_output=True, prob_method="jev",
        meta={"strategy": "S3", "gold_index": gold, "scores": s3},
    ))


async def _d4(session: _Session, cfg: dict, settings: Settings, done: set[str]) -> None:
    state, questions = _baseline_body(cfg)
    if "repeat" not in done:
        print(f"D4 repeat x{int(cfg['consistency_repeats'])}", flush=True)
        await _repeat(
            session, "d4", "repeat", state, questions, {"mode": "repeat"}, int(cfg["consistency_repeats"]),
        )

    if "malformed" not in done:
        print("D4 malformed question", flush=True)
        await session.call(role="d4", variant="malformed", state={"query": QUERY},
                           questions={"q": {"type": "banana", "instructions": "Answer."}},
                           meta={"mode": "malformed"})

    if "overflow" not in done:
        print("D4 context overflow", flush=True)
        huge = state_for([text_for_tokens(int(cfg["context_limit_tokens"]))])
        await session.call(role="d4", variant="overflow", state=huge, questions=questions_for("noul", 1),
                           meta={"mode": "overflow", "tokens": int(cfg["context_limit_tokens"])})

    if "timeout" in done and "fallback" in done and "fallback-live" in done:
        return
    if "timeout" not in done:
        print("D4 timeout", flush=True)
        tight = settings.model_copy(update={"request_timeout_s": float(cfg["timeout_s"]), "max_retries": 0})
        async with JevClient(tight) as client:
            probe = _Session(client, session.logger, session.model, session.budget)
            probe.run_id = session.run_id
            await probe.call(
                role="d4", variant="timeout", state=state, questions=questions, meta={"mode": "timeout"},
            )

    print("D4 fallback when the host is unreachable", flush=True)
    dead = settings.model_copy(update={
        "openrouter_base_url": "http://127.0.0.1:9", "typesafe_base_url": "http://127.0.0.1:9",
        "request_timeout_s": 1.0, "max_retries": 0,
    })
    passages = ["first passage", "second passage"]

    async def fail(_passages: list[str]) -> list[float]:
        async with JevClient(dead) as client:
            result = await client.decide(session.model, {"query": QUERY}, questions_for("noul", 1),
                                         salt="fallback", use_cache=False)
        session.logger.write(_row(
            result, run_id=session.run_id, role="d4", variant="fallback-down", example_id="fallback-down",
            model=session.model, meta={"mode": "fallback", "reachable": False},
        ))
        if not result.ok:
            raise RuntimeError(result.error_type or "unreachable")
        return [1.0, 0.0]

    kept, fell_back = await rank_or_keep(passages, fail)
    session.logger.write(CallLog(
        run_id=session.run_id, test_block="D", role="d4", variant="fallback", example_id="fallback",
        dataset="synthetic", model_requested=session.model, valid_output=fell_back, prob_method="none",
        decision=kept, meta={"mode": "fallback", "fell_back": fell_back, "order_kept": kept == passages},
    ))

    async def live(texts: list[str]) -> list[float]:
        result = await session.call(role="d4", variant="fallback-up", state=state_for(texts),
                                    questions=questions_for("score", len(texts)), meta={"mode": "fallback-up"})
        parsed = _scores(result, len(texts), "relevance")
        if not result.ok or any(score is None for score in parsed):
            raise RuntimeError(result.error_type or "no score")
        return [float(score) for score in parsed if score is not None]

    ordered, fell_back_live = await rank_or_keep(passages, live)
    session.logger.write(CallLog(
        run_id=session.run_id, test_block="D", role="d4", variant="fallback-live", example_id="fallback-live",
        dataset="synthetic", model_requested=session.model, valid_output=not fell_back_live, prob_method="jev",
        decision=ordered, meta={"mode": "fallback", "fell_back": fell_back_live},
    ))


async def run_block_d(settings: Settings | None = None) -> str:
    cfg = block_d_config()
    settings = (settings or get_settings()).model_copy(update={"max_retries": 0})
    budget = Budget(cap_usd=float(cfg["budget_usd"]), settings=settings, prefix="d_", count_cached=False)
    projected = project_block_d(cfg)
    budget.check(projected)
    print(f"block D projection: ${projected:.2f} (cap ${float(cfg['budget_usd']):.2f})", flush=True)
    existing = sorted(path for path in settings.runs_dir.glob("d_serving-*/calls.jsonl") if path.stat().st_size)
    logger = JsonlLogger(existing[-1].parent.name if existing else new_run_id("d_serving", "jev"), settings)
    done = {row.variant for row in logger.read()}
    limits = httpx.Limits(max_connections=256, max_keepalive_connections=128)
    async with JevClient(settings, limits=limits) as client:
        session = _Session(client, logger, cfg["jev"]["id"], budget)
        if "baseline" not in done:
            await _d1(session, cfg)
            budget.guard(logger.read(), projected)
        if "soak" not in done:
            await _d2(session, cfg)
            budget.guard(logger.read(), projected)
        if "S3-scores" not in done:
            await _d3(session, cfg)
        await _d4(session, cfg, settings, done)
    print(f"block D spent ${budget.spent:.3f}", flush=True)
    return logger.path.parent.name
