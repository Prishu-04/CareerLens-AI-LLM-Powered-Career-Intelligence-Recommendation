"""Fail-fast checks for the exact runtimes used by the Phase 1 locks."""

from __future__ import annotations

import subprocess
import sys

EXPECTED_PYTHON = "3.14.7"
EXPECTED_NODE = "v24.21.0"
EXPECTED_UV = "uv 0.14.0"


def main() -> int:
    failures: list[str] = []
    python_version = ".".join(map(str, sys.version_info[:3]))
    if python_version != EXPECTED_PYTHON:
        failures.append(f"Python {EXPECTED_PYTHON} required; found {python_version}")
    try:
        node_version = subprocess.check_output(
            ["node", "--version"], text=True, stderr=subprocess.STDOUT
        ).strip()
        if node_version != EXPECTED_NODE:
            failures.append(f"Node {EXPECTED_NODE} required; found {node_version}")
    except (OSError, subprocess.CalledProcessError):
        failures.append("Node.js is not available on PATH")
    try:
        uv_version = subprocess.check_output(
            [sys.executable, "-m", "uv", "--version"], text=True, stderr=subprocess.STDOUT
        ).strip()
        if " ".join(uv_version.split()[:2]) != EXPECTED_UV:
            failures.append(f"{EXPECTED_UV} required; found {uv_version}")
    except (OSError, subprocess.CalledProcessError):
        failures.append("uv 0.14.0 is not installed for the active Python")

    if failures:
        for failure in failures:
            print(f"ERROR: {failure}", file=sys.stderr)
        return 1
    print(f"Runtime check passed: Python {python_version}, Node {node_version}, {uv_version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
