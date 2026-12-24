import re

from careerlens.application.ports.resume import Extractor
from careerlens.domain.core import Failure
from careerlens.domain.resume import Evidence, ExtractionError, Kind, Skill, Suggestion


class Dictionary:
    version = "skill-dictionary-v1"

    def select(self, candidates: list[Evidence]) -> list[Evidence]:
        return candidates


def extract(
    pages: list[str],
    taxonomy: dict[str, Skill],
    provider: Extractor | None,
    *,
    external: bool,
    consent: bool,
) -> list[Suggestion]:
    if external and (not consent or provider is None):
        raise ExtractionError(Failure.PROVIDER)
    if not taxonomy:
        raise ExtractionError(Failure.TAXONOMY)
    # Mask contact tokens before matching. Only approved taxonomy spans can leave this process.
    pattern = re.compile(
        r"(?<!\w)(?:"
        + "|".join(map(re.escape, sorted(taxonomy, key=len, reverse=True)))
        + r")(?!\w)",
        re.I,
    )
    matches: dict[Evidence, Skill] = {}
    for number, source in enumerate(pages, 1):
        safe = re.sub(
            r"(?<!\S)\S*@\S+|(?:https?://|www\.)\S+", lambda m: " " * len(m[0]), source, flags=re.I
        )
        for match in pattern.finditer(safe):
            quote = source[match.start() : match.end()]
            if quote.casefold() in taxonomy:
                matches[Evidence(number, match.start(), match.end(), quote)] = taxonomy[
                    quote.casefold()
                ]
            if len(matches) > 500:
                raise ExtractionError(Failure.SOURCE)
    strategy: Extractor = Dictionary()
    if external and provider is not None:
        strategy = provider
    result = []
    for e in strategy.select(list(matches)):
        if e not in matches or pages[e.page - 1][e.start : e.end] != e.quote:
            raise ExtractionError(Failure.OUTPUT)
        result.append(Suggestion(e, matches.pop(e), strategy.version))
    # Section lines are local only, even when skill selection is delegated.
    headings: dict[str, Kind] = {
        "project": "project",
        "experience": "experience",
        "education": "education",
    }
    for page, source in enumerate(pages, 1):
        for line in re.finditer(
            r"^[ \t]*(project|experience|education):[ \t]*([^\r\n]{1,500})\r?$", source, re.M | re.I
        ):
            value = line[2].rstrip()
            if not value:
                continue
            start = line.start(2)
            evidence = Evidence(page, start, start + len(value), source[start : start + len(value)])
            result.append(Suggestion(evidence, None, "section-lines-v1", headings[line[1].lower()]))
            if len(result) > 500:
                raise ExtractionError(Failure.SOURCE)
    return result
