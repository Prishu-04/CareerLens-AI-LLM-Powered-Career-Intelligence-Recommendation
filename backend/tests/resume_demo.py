"""Run with python -m tests.resume_demo against a temporary loopback dev API."""

import io
import json
import time
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

import httpx
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject


def pdf(*pages: str, encrypted: bool = False, active: bool = False) -> bytes:
    writer = PdfWriter()
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    for words in pages:
        page = writer.add_blank_page(width=612, height=792)
        if words:
            page[NameObject("/Resources")] = DictionaryObject(
                {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
            )
            stream = DecodedStreamObject()
            stream.set_data(
                f"BT /F1 12 Tf 32 750 Td <{words.encode('ascii').hex()}> Tj ET".encode()
            )
            page[NameObject("/Contents")] = writer._add_object(stream)
    if encrypted:
        writer.encrypt("synthetic")
    if active:
        writer.add_attachment("synthetic.txt", b"fixture")
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def fixtures() -> list[tuple[str, str, int, int]]:
    folder = Path(__file__).parents[1] / "data" / "synthetic-v1"
    hashes = json.loads((folder / "manifest.json").read_bytes())["hashes"]

    def lines(name: str) -> list[str]:
        data = (folder / name).read_bytes()
        if sha256(data).hexdigest() != hashes[name]:
            raise ValueError("Frozen fixture mismatch")
        return data.decode().splitlines()

    ids = set(lines("train.ids"))
    labels = {
        r["id"]: r["span"] for r in map(json.loads, lines("train.labels.jsonl")) if "span" in r
    }
    if not labels.keys() <= ids:
        raise ValueError("Non-training label")
    return [
        (r["id"], r["body"], *labels[r["id"]])
        for r in map(json.loads, lines("records.jsonl"))
        if r["id"] in labels and r["kind"] == "example"
    ]


def main() -> None:
    origin = "http://127.0.0.1:18003"
    with httpx.Client(
        base_url=origin + "/api/v1/", follow_redirects=True, timeout=15, trust_env=False
    ) as client:
        me = client.get("auth/login").raise_for_status().json()
        client.headers.update({"Origin": origin, "X-CSRF-Token": me["csrf"]})
        try:
            rid, words, start, end = fixtures()[0]
            for media, raw, page in [
                ("text/plain", words.encode(), 1),
                ("application/pdf", pdf("Portfolio", words), 2),
            ]:
                before = client.get("profile").raise_for_status().json()
                upload = client.post(
                    "uploads",
                    files={"file": ("fixture", raw, media)},
                    headers={"Idempotency-Key": uuid4().hex},
                ).raise_for_status()
                path = "uploads/" + upload.json()["id"]
                try:
                    headers = {"Idempotency-Key": uuid4().hex}
                    enqueue = client.post(
                        path + "/extract", headers=headers, json={}
                    ).raise_for_status()
                    job = "jobs/" + enqueue.json()["id"]
                    assert (
                        client.post(path + "/extract", headers=headers, json={}).json()["id"]
                        == enqueue.json()["id"]
                    )
                    deadline = time.monotonic() + 25
                    while True:
                        result = client.get(job).raise_for_status().json()
                        if result["state"] == "succeeded":
                            break
                        if result["state"] == "failed" or time.monotonic() > deadline:
                            raise RuntimeError(result["failure"] or "timeout")
                        time.sleep(0.4)
                    (claim,) = client.get(path + "/claims").raise_for_status().json()
                    evidence = claim["suggestion"]["evidence"]
                    assert evidence == dict(page=page, start=start, end=end, quote=words[start:end])
                    assert claim["decision"] == "pending" and client.get("profile").json() == before
                    updated = (
                        client.put(
                            "profile/claims",
                            json={
                                "version": before["version"],
                                "decisions": {claim["id"]: "confirmed"},
                            },
                        )
                        .raise_for_status()
                        .json()
                    )
                    assert claim["suggestion"]["skill"]["name"] in updated["confirmed_skills"]
                finally:
                    deleted = client.delete(path).raise_for_status()
                assert client.get(job).status_code == 404 and client.get(path).status_code == 404
                assert (
                    client.get("profile").json()["confirmed_skills"] == before["confirmed_skills"]
                )
                print(
                    json.dumps(
                        dict(
                            fixture=rid,
                            media=media,
                            upload=upload.status_code,
                            parse=upload.json()["status"],
                            extract=enqueue.status_code,
                            state=result["state"],
                            evidence=evidence,
                            decision="pending -> confirmed",
                            delete=deleted.status_code,
                            after_delete=404,
                        )
                    )
                )
        finally:
            client.post("auth/logout").raise_for_status()


if __name__ == "__main__":
    main()
