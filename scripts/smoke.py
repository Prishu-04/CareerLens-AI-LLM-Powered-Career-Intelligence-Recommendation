"""Local HTTP smoke check for the Phase 1 API and web shell."""

from __future__ import annotations

import json
import sys
from urllib.error import URLError
from urllib.request import urlopen


def check(name: str, url: str, expected_status: int = 200) -> bool:
    try:
        with urlopen(url, timeout=5) as response:
            if response.status != expected_status:
                print(f"FAIL {name}: expected {expected_status}, got {response.status}")
                return False
            body = response.read()
            if name == "API liveness":
                payload = json.loads(body)
                if payload.get("status") != "alive" or not response.headers.get("X-Request-ID"):
                    print("FAIL API liveness: missing status or request ID")
                    return False
            print(f"PASS {name}: HTTP {response.status}")
            return True
    except (OSError, URLError, TimeoutError) as error:
        print(f"FAIL {name}: service unavailable ({type(error).__name__})")
        return False


def main() -> int:
    checks = (
        check("API liveness", "http://127.0.0.1:8000/health/live"),
        check("API readiness", "http://127.0.0.1:8000/health/ready"),
        check("Web shell", "http://127.0.0.1:3000/"),
    )
    return 0 if all(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
