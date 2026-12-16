"""If Jev cannot score the chunks, keep the retrieval order."""


async def rank_or_keep(passages: list[str], score) -> tuple[list[str], bool]:
    """Return (ordered passages, fell_back). A failed or incomplete score keeps the input order."""
    try:
        scores = await score(passages)
    except Exception:
        return list(passages), True
    if not isinstance(scores, list) or len(scores) != len(passages):
        return list(passages), True
    if any(not isinstance(value, (int, float)) for value in scores):
        return list(passages), True
    order = sorted(range(len(passages)), key=lambda index: float(scores[index]), reverse=True)
    return [passages[index] for index in order], False
