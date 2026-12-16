"""Chars/4 projection for Block D. Latency calls are not cached, so each one is new spend."""

from jevbench.engine.budget import block_d_config


def project_block_d(cfg: dict | None = None) -> float:
    cfg = cfg or block_d_config()
    price = float(cfg["jev"]["price_in_per_m"]) / 1_000_000
    base = cfg["baseline"]
    sweeps = cfg["sweeps"]
    chunk_tokens = int(sweeps["chunk_tokens"])
    tokens = 0

    def add(n_calls: int, input_tokens: int) -> None:
        nonlocal tokens
        tokens += n_calls * input_tokens

    add(int(base["repeats"]) + 1, int(base["chunks"]) * int(base["chunk_tokens"]))
    for count in sweeps["chunks"]:
        if int(count) == int(base["chunks"]):
            continue
        add(int(sweeps["repeats"]), int(count) * chunk_tokens)
    for target in sweeps["token_targets"]:
        add(int(sweeps["repeats"]), int(target))
    for questions in sweeps["question_counts"]:
        if int(questions) == 1:
            continue
        add(int(sweeps["repeats"]), int(base["chunks"]) * int(base["chunk_tokens"]) + 40 * int(questions))
    primitives = [name for name in sweeps["primitives"] if name != base["primitive"]]
    add(len(primitives) * int(sweeps["repeats"]), int(base["chunks"]) * int(base["chunk_tokens"]))

    load_payload = chunk_tokens + 80
    load_calls = sum(int(level) * int(cfg["waves"]) for level in cfg["concurrency_levels"])
    add(load_calls + int(cfg["burst_concurrency"]) + 1, load_payload)
    soak_calls = int(int(cfg["soak_seconds"]) / float(cfg["soak_min_latency_s"]) * int(cfg["soak_concurrency"]))
    add(soak_calls, load_payload)

    batch = int(cfg["batch_chunks"]) * int(cfg["batch_chunk_tokens"])
    add(1, batch)
    add(int(cfg["batch_chunks"]), int(cfg["batch_chunk_tokens"]) + 80)
    add(int(cfg["batch_groups"]), batch // int(cfg["batch_groups"]))
    add(int(cfg["consistency_repeats"]) + 2, int(base["chunks"]) * int(base["chunk_tokens"]))
    add(1, int(cfg["context_limit_tokens"]))
    # Output tokens are small next to a 30k-token input. 20% covers them.
    return tokens * price * 1.2
