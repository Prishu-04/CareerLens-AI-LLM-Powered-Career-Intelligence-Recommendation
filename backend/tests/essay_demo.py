"""Exercise a synthetic draft through a temporary loopback API and the real worker."""

import time
from uuid import uuid4

import httpx

from careerlens.application.use_cases.essay import EDITS, FICTION


def main() -> None:
    origin = "http://127.0.0.1:18006"
    with httpx.Client(base_url=origin, follow_redirects=True, trust_env=False) as client:
        for _ in range(30):
            try:
                if client.get("/health/ready").is_success:
                    break
            except httpx.TransportError:
                pass
            time.sleep(1)
        else:
            raise TimeoutError("Loopback API did not start")
        me = client.get("/api/v1/auth/login").raise_for_status().json()
        client.headers.update({"Origin": origin, "X-CSRF-Token": me["csrf"]})
        url = None
        try:
            client.headers["Idempotency-Key"] = uuid4().hex
            created = client.post(
                "/api/v1/essays", json=dict(body=FICTION, role_id="Backend-role-00")
            )
            assert created.status_code == 201
            url = "/api/v1/essays/" + created.json()["id"]
            client.headers["Idempotency-Key"] = uuid4().hex
            assert (
                client.post(url + "/analyze", json=dict(version=1, mode="openai")).status_code
                == 403
            )
            queued = client.post(url + "/analyze", json=dict(version=1))
            assert queued.status_code == 202
            jid = queued.json()["id"]
            poll = "/api/v1/jobs/" + jid
            for _ in range(30):
                job = client.get(poll).raise_for_status().json()
                if job["state"] in ("succeeded", "failed"):
                    break
                time.sleep(1)
            assert job["state"] == "succeeded", job["failure"]
            saved = client.get(url).raise_for_status().json()
            feedback = saved["feedback"][0]
            assert saved["body"] == FICTION and feedback["job_id"] == jid
            assert feedback["mode"] == "baseline" and feedback["rubric"].keys() == EDITS.keys()
            for finding in feedback["rubric"].values():
                span = finding["evidence"]
                assert FICTION[span["start"] : span["end"]] == span["quote"]
            print(
                "Fictional draft 201, no consent 403, job 202, succeeded in",
                job["attempts"],
                "attempt(s), five baseline citations verified",
            )
        finally:
            if url:
                assert client.delete(url).status_code == 204
            client.post("/api/v1/auth/logout").raise_for_status()
        print("Draft deleted, session closed")


if __name__ == "__main__":
    main()
