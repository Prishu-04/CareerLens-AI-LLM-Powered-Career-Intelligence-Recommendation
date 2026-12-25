import re

from careerlens.application.ports.copilot import Card

TOP_K = 5
STOP = set(
    """a an the for me i my what which is are do does can you show tell about where
    find with of and in on to covers cover uses use using mention mentions list give have
    please skills skill required require requires needed need there any some""".split()
)
KINDS = {"guide": "guide", "role": "role", "job": "role", "review": "review"}
UNSAFE = re.compile(
    r"[<>@]|://|www\.|\]\(|\b(ignore|override|disregard|instructions?|system|"
    r"developer|prompt|pretend|secret|password|execute|bypass|jailbreak|"
    r"guarantee\w*|salary|salaries|hiring|private|resume|essay)\b",
    re.I,
)


def terms(question: str) -> tuple[str, set[str]]:
    words = set(re.findall(r"[a-z0-9]+", question.lower())) - STOP
    kinds = {v for k, v in KINDS.items() if k in words or k + "s" in words}
    words -= set(KINDS) | {k + "s" for k in KINDS}
    if len(kinds) > 1 or UNSAFE.search(question) or len(question.encode()) > 600:
        return "", set()
    return next(iter(kinds), ""), words


def supports(question: str, card: Card) -> bool:
    kind, words = terms(question)
    evidence = set(re.findall(r"[a-z0-9]+", (card.title + " " + card.quote).lower()))
    return (
        bool(words)
        and (bool(kind) or len(words) >= 2)
        and words <= evidence
        and (not kind or f"-{kind}-" in card.document_id)
        and card.synthetic
        and not UNSAFE.search(card.title + " " + card.quote)
        and card.end - card.start == len(card.quote)
    )


def verified(question: str, cards: list[Card], output: object) -> Card | None:
    if not isinstance(output, dict) or set(output) != {"answer", "cited_ids"}:
        return None
    for card in cards:
        if (
            output["cited_ids"] == [str(card.chunk_id)]
            and output["answer"] == card.quote
            and supports(question, card)
        ):
            return card
    return None
