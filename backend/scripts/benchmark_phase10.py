"""Small reproducible local HTTP benchmark; no live provider calls are made."""

import json
import os
import platform
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = os.environ.get("CAREERLENS_BENCH_URL", "http://127.0.0.1:8000")
TIMEOUT = 15
OUTPUT = Path("evaluation")


def request(path: str, body: dict[str, object] | None = None) -> tuple[float, int, int]:
    data = json.dumps(body).encode() if body is not None else None
    req = Request(
        BASE + path,
        data=data,
        headers={"Content-Type": "application/json"} if data is not None else {},
    )
    started = time.perf_counter()
    try:
        with urlopen(req, timeout=TIMEOUT) as response:
            payload = response.read()
            return (time.perf_counter() - started) * 1000, response.status, len(payload)
    except HTTPError as exc:
        payload = exc.read()
        return (time.perf_counter() - started) * 1000, exc.code, len(payload)
    except (URLError, TimeoutError) as exc:
        raise RuntimeError(f"Benchmark request failed for {path}: {type(exc).__name__}") from exc


def summarize(samples: list[tuple[float, int, int]]) -> dict[str, object]:
    durations = sorted(row[0] for row in samples)
    return {
        "samples": len(samples),
        "status_codes": sorted({row[1] for row in samples}),
        "response_bytes_mean": statistics.mean(row[2] for row in samples),
        "first_request_ms": samples[0][0],
        "durations_ms": [round(row[0], 3) for row in samples],
        "median_ms": statistics.median(durations),
        "p95_ms_nearest_rank": durations[max(0, (len(durations) * 95 + 99) // 100 - 1)],
        "max_ms": max(durations),
        "timeout_seconds": TIMEOUT,
    }


def main() -> None:
    endpoints: dict[str, tuple[str, dict[str, object] | None, int]] = {
        "readiness_non_llm": ("/health/ready", None, 20),
        "role_catalog_non_llm": ("/api/v1/roles?limit=20", None, 20),
        "recommendation_inference": (
            "/api/v1/demo/recommendations",
            {"synthetic": True, "limit": 10},
            20,
        ),
        "rag_mock_end_to_end": (
            "/api/v1/demo/chat",
            {"question": "Which sources describe evidence for a backend role?", "synthetic": True},
            5,
        ),
    }
    results: dict[str, object] = {}
    concurrency: dict[str, object] = {}
    for name, (path, body, count) in endpoints.items():
        results[name] = summarize([request(path, body) for _ in range(count)])
        if name in {"role_catalog_non_llm", "recommendation_inference"}:
            with ThreadPoolExecutor(max_workers=4) as pool:
                futures = [pool.submit(request, path, body) for _ in range(4)]
                samples = [future.result() for future in futures]
            concurrency[name] = {"workers": 4, **summarize(samples)}
    report = {
        "protocol": "phase10-local-http-benchmark-v1",
        "created_utc": datetime.now(UTC).isoformat(),
        "base_url": BASE,
        "environment": {
            "os": platform.platform(),
            "processor": platform.processor() or "not reported by OS",
            "logical_cpu_count": os.cpu_count(),
            "python": platform.python_version(),
            "service_mode": "local Compose; configured mock generation; no live provider",
        },
        "conditions": {
            "serial": (
                "one running service process; first request per endpoint is observed, "
                "not treated as a cold process start"
            ),
            "concurrent": "4 simultaneous requests after serial warm-up",
            "network": "loopback HTTP to local Compose API",
            "repetitions": {name: spec[2] for name, spec in endpoints.items()},
        },
        "results": results,
        "concurrency": concurrency,
        "provider_cost_usd": 0,
        "provider_tokens": None,
        "provider_token_note": (
            "Mock mode exposes no provider token accounting; no external calls were made."
        ),
        "not_measured": [
            "Live LLM latency, cost and token usage",
            "Async authenticated job end-to-end latency",
            "Cold process/container start latency",
            "Production hardware or network conditions",
        ],
    }
    OUTPUT.mkdir(exist_ok=True)
    path = OUTPUT / f"phase10-benchmark-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}.json"
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(
        json.dumps(
            {"saved": str(path), "results": results, "concurrency": concurrency},
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
