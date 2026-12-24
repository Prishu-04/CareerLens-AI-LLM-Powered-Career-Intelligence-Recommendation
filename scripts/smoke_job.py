"""Exercise the opt-in local test identity and a real worker on loopback only."""

import json
from http.cookiejar import CookieJar
from time import monotonic, sleep
from urllib.request import HTTPCookieProcessor, Request, build_opener
from uuid import uuid4

ORIGIN = "http://127.0.0.1:18002"
BASE = ORIGIN + "/api/v1"


def main() -> None:
    browser = build_opener(HTTPCookieProcessor(CookieJar()))
    with browser.open(BASE + "/auth/login", timeout=5) as response:
        headers = {
            "Origin": ORIGIN,
            "X-CSRF-Token": json.load(response)["csrf"],
            "Content-Type": "application/json",
            "Idempotency-Key": uuid4().hex,
        }
    try:

        def submit() -> str:
            req = Request(BASE + "/jobs/test", data=b'{"sequence":1}', headers=headers)
            with browser.open(req, timeout=5) as response:
                if response.status != 202:
                    raise RuntimeError("Unexpected submission status")
                return str(json.load(response)["id"])

        job = submit()
        if submit() != job:
            raise RuntimeError("Replay created a second job")
        deadline = monotonic() + 15
        while monotonic() < deadline:
            with browser.open(BASE + "/jobs/" + job, timeout=5) as response:
                status = json.load(response)
            if status["state"] == "succeeded" and status["attempts"] == 1:
                print("PASS authenticated submission, replay, worker and owner lookup")
                return
            if status["state"] == "failed":
                raise RuntimeError(status["failure"])
            sleep(0.5)
        raise TimeoutError("Worker did not complete the probe")
    finally:
        with browser.open(
            Request(BASE + "/auth/logout", headers=headers, method="POST"), timeout=5
        ) as response:
            if response.status != 204:
                raise RuntimeError("Logout failed")


if __name__ == "__main__":
    main()
