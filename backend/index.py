"""Vercel entrypoint: make the src/ layout importable, then expose the ASGI app."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from careerlens.vercel_app import app  # noqa: E402

__all__ = ["app"]
