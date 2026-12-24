"""Standalone isolated subprocess. No application configuration or database access."""

import io
import json
import sys
import unicodedata

MAX_PAGES = 20
MAX_CHARS = 200_000


def reject(code: str) -> None:
    print(json.dumps(code))
    sys.exit(0)


def read_pdf(raw: bytes) -> list[str]:
    from pypdf import PdfReader
    from pypdf.generic import ArrayObject, DictionaryObject, IndirectObject, NameObject

    if not raw.startswith(b"%PDF-"):
        reject("signature_mismatch")
    if not raw.rstrip().endswith(b"%%EOF"):
        reject("corrupt_pdf")
    pdf = PdfReader(io.BytesIO(raw), strict=True)
    if pdf.is_encrypted:
        reject("encrypted_pdf")
    if len(pdf.pages) > MAX_PAGES:
        reject("too_many_pages")
    blocked = {
        "/JS",
        "/JavaScript",
        "/Launch",
        "/OpenAction",
        "/AA",
        "/EmbeddedFiles",
        "/EmbeddedFile",
        "/RichMedia",
        "/XFA",
        "/SubmitForm",
        "/GoToR",
        "/ImportData",
        "/Rendition",
    }
    pending: list[object] = [pdf.trailer]
    visited = set()
    while pending:
        obj = pending.pop()
        if isinstance(obj, IndirectObject):
            ref = (obj.idnum, obj.generation)
            if ref not in visited:
                visited.add(ref)
                pending.append(obj.get_object())
        elif isinstance(obj, DictionaryObject):
            pending.extend(obj.keys())
            pending.extend(obj.values())
        elif isinstance(obj, ArrayObject):
            pending.extend(obj)
        elif isinstance(obj, NameObject) and obj in blocked:
            reject("active_pdf")
    pages = []
    for page in pdf.pages:
        pages.append(page.extract_text())
        if sum(map(len, pages)) > MAX_CHARS:
            reject("too_much_text")
    if not any(p.strip() for p in pages):
        reject("textless_pdf_no_ocr")
    return pages


def main() -> None:
    if sys.platform == "linux":
        import resource

        resource.setrlimit(resource.RLIMIT_CPU, (4, 4))
        resource.setrlimit(resource.RLIMIT_AS, (512 * 1024**2, 512 * 1024**2))
        resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
    raw = sys.stdin.buffer.read()
    if sys.argv[1] == "application/pdf":
        pages = read_pdf(raw)
    else:
        if raw.lstrip().startswith((b"%PDF-", b"MZ", b"PK\x03\x04", b"\x7fELF")):
            reject("signature_mismatch")
        try:
            pages = raw.decode("utf-8-sig").split("\f")
        except UnicodeError:
            reject("invalid_utf8")
            return
    if len(pages) > MAX_PAGES:
        reject("too_many_pages")
    if sum(map(len, pages)) > MAX_CHARS:
        reject("too_much_text")
    if not any(p.strip() for p in pages):
        reject("empty_text")
    if any(unicodedata.category(c) in ("Cc", "Cs") and c not in "\n\r\t" for p in pages for c in p):
        reject("invalid_characters")
    print(json.dumps(pages))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        reject("corrupt_pdf")
