"""Emit a blinded validation worksheet or summarize a completed human review."""

import argparse
import json
from pathlib import Path
from statistics import mean

from careerlens.adapters.outbound.ingestion import approved
from careerlens.corpus import VERSION, generate


def worksheet():
    report = Path(__file__).resolve().parents[2] / "docs/phase-reports/phase-07-validation.json"
    data = json.loads(report.read_bytes())
    questions = {r.id: r.body for r in generate() if r.split == "val" and r.kind == "question"}
    if data["split"] != "val" or data["corpus"] != VERSION:
        raise ValueError("Expected the validation report")
    rows = {}
    for case in data["cases"]:
        key = case["id"]
        if key in rows or questions[key] != case["question"]:
            raise ValueError("Unexpected question")
        ref = case["citation"]
        rows[key] = dict(
            question=questions[key],
            answer=case["answer"],
            document_id=ref,
            source_text=approved()[ref].body if ref else None,
            judgment=None,
        )
    if rows.keys() != questions.keys():
        raise ValueError("Incomplete report")
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--completed", type=Path)
    args = parser.parse_args()
    packet = worksheet()
    if not args.completed:
        print(json.dumps(packet, indent=2))
        return
    rated = json.loads(args.completed.read_bytes())
    supported, appropriate = [], []
    for key, case in packet.items():
        value = rated[key]["judgment"]
        if type(value) is not bool:
            parser.error(f"{key} requires a human true/false judgment")
        (supported if case["answer"] else appropriate).append(value)
        case["judgment"] = value
    if rated != packet:
        parser.error("Worksheet content changed")
    print(
        json.dumps(
            dict(
                semantic_support=mean(supported) if supported else None,
                appropriate_abstention=mean(appropriate) if appropriate else None,
                answers=len(supported),
                abstentions=len(appropriate),
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
