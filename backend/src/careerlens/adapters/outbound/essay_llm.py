import json

import httpx

from careerlens.application.ports.essay import AnalysisError
from careerlens.application.use_cases.essay import EDITS, SYSTEM
from careerlens.config import Settings
from careerlens.domain.core import Failure


class FixtureReviewer:
    model = "fixture-v1"
    mock = True

    def assess(self, prompt: str, schema: dict[str, object]) -> object:
        return {key: {"index": 0, "score": 3} for key in EDITS}


class OpenAIReviewer:
    mock = False

    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None):
        self.model = settings.essay_model
        self.key = settings.essay_openai_key.get_secret_value()
        self.transport = transport
        if not settings.essay_provider_approved or not self.model or not self.key:
            raise AnalysisError(Failure.PROVIDER)

    def assess(self, prompt: str, schema: dict[str, object]) -> object:
        request = dict(
            model=self.model,
            store=False,
            max_completion_tokens=512,
            messages=[dict(role="system", content=SYSTEM), dict(role="user", content=prompt)],
            response_format=dict(
                type="json_schema", json_schema=dict(name="essay", strict=True, schema=schema)
            ),
        )
        # UTF-8 bytes conservatively bound input token count including schema.
        if len(json.dumps(request).encode()) > 10000:
            raise AnalysisError(Failure.BUDGET)
        try:
            with httpx.Client(timeout=6, transport=self.transport, trust_env=False) as client:
                response = client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": "Bearer " + self.key},
                    json=request,
                )
            if response.status_code == 429:
                raise AnalysisError(Failure.QUOTA)
            if response.status_code >= 500:
                raise AnalysisError(Failure.TEMPORARY)
            if response.status_code != 200:
                raise AnalysisError(Failure.PROVIDER)
            choice = response.json()["choices"][0]
            if choice["finish_reason"] != "stop" or choice["message"].get("refusal"):
                raise AnalysisError(Failure.OUTPUT)
            return json.loads(choice["message"]["content"])
        except httpx.TimeoutException:
            raise AnalysisError(Failure.TIMEOUT) from None
        except httpx.HTTPError:
            raise AnalysisError(Failure.TEMPORARY) from None
        except KeyError, IndexError, TypeError, ValueError, AttributeError:
            raise AnalysisError(Failure.OUTPUT) from None
