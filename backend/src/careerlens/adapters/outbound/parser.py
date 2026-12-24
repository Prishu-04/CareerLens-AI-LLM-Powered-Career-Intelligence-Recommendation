import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore
from importlib.metadata import version

from careerlens.domain.resume import ResumeError

MAX_BYTES = 5_000_000
PARSER = "resume-v1/pypdf-" + version("pypdf")
SLOTS = BoundedSemaphore(2)


def parse(data: bytes, media_type: str, timeout: float = 7) -> list[str]:
    if media_type not in ("application/pdf", "text/plain"):
        raise ResumeError("unsupported_media", 415)
    if not data:
        raise ResumeError("empty_document")
    if len(data) > MAX_BYTES:
        raise ResumeError("too_large", 413)
    if not SLOTS.acquire(timeout=1):
        raise ResumeError("parser_busy", 503)
    try:
        with TemporaryDirectory() as cwd:
            result = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    str(Path(__file__).with_name("parse_child.py")),
                    media_type,
                ],
                input=data,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                timeout=timeout,
                cwd=cwd,
                env={key: os.environ[key] for key in ("SYSTEMROOT", "WINDIR") if key in os.environ},
            )
        if result.returncode:
            raise ResumeError("parser_limit")
        pages = json.loads(result.stdout)
        if isinstance(pages, str):
            raise ResumeError(pages)
        if not isinstance(pages, list) or not all(isinstance(p, str) for p in pages):
            raise ResumeError("invalid_document")
        return pages
    except subprocess.TimeoutExpired:
        raise ResumeError("parse_timeout") from None
    except ValueError, OSError:
        raise ResumeError("parse_failed") from None
    finally:
        SLOTS.release()
