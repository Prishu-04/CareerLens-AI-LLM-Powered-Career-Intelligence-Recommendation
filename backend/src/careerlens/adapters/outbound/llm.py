"""Opt-in OpenAI-compatible structured selection, without raw resume context."""

import json
from dataclasses import asdict
from time import monotonic

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from careerlens.domain.core import Failure
from careerlens.domain.resume import Evidence, ExtractionError


class Span(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    page: int
    start: int
    end: int
    quote: str


class Output(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    claims: list[Span] = Field(max_length=500)


class StructuredSelector:
    def __init__(
        self, url: str, model: str, key: str, transport: httpx.BaseTransport | None = None
    ):
        self.version = "structured-v1:" + model
        self.model = model
        self.url = url
        self.key = key
        self.transport = transport

    def select(self, candidates: list[Evidence]) -> list[Evidence]:
        payload = dict(
            max_completion_tokens=2048,
            model=self.model,
            messages=[
                dict(
                    role="system",
                    content="Return only exact skill spans selected from the supplied list.",
                ),
                dict(role="user", content=json.dumps([asdict(e) for e in candidates])),
            ],
            response_format=dict(
                type="json_schema",
                json_schema=dict(name="selection", strict=True, schema=Output.model_json_schema()),
            ),
        )
        if len(json.dumps(payload).encode()) > 32000:
            raise ExtractionError(Failure.BUDGET)
        try:
            with httpx.Client(transport=self.transport, trust_env=False, timeout=4) as client:
                deadline = monotonic() + 10
                with client.stream(
                    "POST",
                    self.url,
                    json=payload,
                    headers={"Authorization": "Bearer " + self.key, "Accept-Encoding": "identity"},
                ) as response:
                    response.raise_for_status()
                    data = bytearray()
                    for block in response.iter_bytes():
                        data.extend(block)
                        if len(data) > 256_000 or monotonic() > deadline:
                            raise ExtractionError(Failure.OUTPUT)
            message = json.loads(data)["choices"][0]["message"]["content"]
            answer = Output.model_validate_json(message)
            return [Evidence(**span.model_dump()) for span in answer.claims]
        except httpx.HTTPError:
            raise ExtractionError(Failure.PROVIDER) from None
        except ValueError, ValidationError, TypeError, IndexError, KeyError, RecursionError:
            raise ExtractionError(Failure.OUTPUT) from None
