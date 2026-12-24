import json

import httpx
import pytest

from careerlens.adapters.outbound.llm import StructuredSelector
from careerlens.adapters.outbound.parser import parse
from careerlens.application.use_cases.extract import extract
from careerlens.domain.core import Failure
from careerlens.domain.resume import ExtractionError, ResumeError, Skill
from tests.resume_demo import fixtures, pdf

PDF = "application/pdf"
TXT = "text/plain"


@pytest.mark.parametrize(
    "data,mime,reason",
    [
        (b"", TXT, "empty_document"),
        (b"  \n", TXT, "empty_text"),
        (b"\xff", TXT, "invalid_utf8"),
        (b"abc\x00", TXT, "invalid_characters"),
        (b"hello", PDF, "signature_mismatch"),
        (b"%PDF-1.7\ntruncated", PDF, "corrupt_pdf"),
        (b"%PDF-1.4", TXT, "signature_mismatch"),
        (b"hello", "image/jpeg", "unsupported_media"),
        (b"a\f" * 20, TXT, "too_many_pages"),
        (pdf(""), PDF, "textless_pdf_no_ocr"),
        (pdf("Private", encrypted=True), PDF, "encrypted_pdf"),
        (pdf("Private", active=True), PDF, "active_pdf"),
        (pdf(*["x"] * 21), PDF, "too_many_pages"),
    ],
    ids=lambda v: "document" if isinstance(v, bytes) else str(v),
)
def test_rejected(data, mime, reason):
    with pytest.raises(ResumeError, match=reason):
        parse(data, mime)


def test_limits_and_valid_files():
    assert parse(pdf("SQL", "Docker"), PDF) == ["SQL", "Docker"]
    assert parse("π SQL\fDocker".encode(), TXT) == ["π SQL", "Docker"]
    with pytest.raises(ResumeError, match="too_large"):
        parse(b"x" * 5_000_001, TXT)
    with pytest.raises(ResumeError, match="parse_timeout"):
        parse(b"x", TXT, timeout=0.001)


def test_training_spans_only():
    samples = fixtures()
    assert len(samples) == 30
    for rid, source, start, end in samples:
        name = source[start:end].casefold()
        (suggestion,) = extract(
            [source], {name: Skill(rid, name, "synthetic-v1")}, None, external=False, consent=False
        )
        assert (suggestion.evidence.start, suggestion.evidence.end) == (start, end)


def test_structured_consent_and_private_data_minimization():
    calls = []

    def respond(request):
        calls.append(request.content)
        candidates = json.loads(json.loads(request.content)["messages"][1]["content"])
        return httpx.Response(
            200, json={"choices": [{"message": {"content": json.dumps({"claims": candidates})}}]}
        )

    provider = StructuredSelector(
        "https://example.invalid", "fixture", "test", httpx.MockTransport(respond)
    )
    source = "Private SQL@example.invalid 1234567890 https://example.invalid/SQL uses SQL"
    terms = {"sql": Skill("skill", "sql", "v1")}
    with pytest.raises(ExtractionError, match="provider_unavailable"):
        extract([source], terms, provider, external=True, consent=False)
    assert not calls
    (result,) = extract([source], terms, provider, external=True, consent=True)
    assert result.evidence.start == source.rindex("SQL")
    assert len(calls) == 1 and all(
        t not in calls[0] for t in (b"Private", b"1234567890", b"example.invalid")
    )


@pytest.mark.parametrize(
    "response",
    [
        "not json",
        '{"claims":[],"extra":true}',
        '{"claims":[{"page":1,"start":0,"end":3,"quote":"AWS"}]}',
        '{"claims":[{"page":2,"start":0,"end":3,"quote":"SQL"}]}',
        None,
    ],
)
def test_invalid_provider_content(response):
    def respond(request):
        if not response:
            raise httpx.ReadTimeout("offline")
        return httpx.Response(200, json={"choices": [{"message": {"content": response}}]})

    provider = StructuredSelector(
        "https://example.invalid", "fixture", "test", httpx.MockTransport(respond)
    )
    with pytest.raises(ExtractionError) as caught:
        extract(
            ["SQL"], {"sql": Skill("skill", "sql", "v1")}, provider, external=True, consent=True
        )
    assert caught.value.reason == (Failure.OUTPUT if response else Failure.PROVIDER)
