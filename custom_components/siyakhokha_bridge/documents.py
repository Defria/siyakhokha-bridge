"""Private storage for downloaded bill PDFs."""

from __future__ import annotations

import os
import re
import tempfile

_PDF_SIGNATURE = b"%PDF-"
_TEMP_PREFIX = ".bill-"


def document_id(value: object) -> str | None:
    """Return a filesystem and URL safe identifier, or None if nothing remains."""
    cleaned = re.sub(r"[^A-Za-z0-9_-]", "", str(value or ""))
    return cleaned or None


def _looks_like_pdf(head: bytes) -> bool:
    return head.lstrip().startswith(_PDF_SIGNATURE)


def is_valid_pdf(path: str) -> bool:
    try:
        with open(path, "rb") as handle:
            return _looks_like_pdf(handle.read(1024))
    except OSError:
        return False


def write_pdf_atomically(path: str, contents: bytes) -> None:
    if not _looks_like_pdf(contents[:1024]):
        raise ValueError("Bill response was not a PDF")
    directory = os.path.dirname(path)
    os.makedirs(directory, mode=0o700, exist_ok=True)
    descriptor, temporary_path = tempfile.mkstemp(prefix=_TEMP_PREFIX, dir=directory)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(contents)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, path)
    finally:
        if os.path.exists(temporary_path):
            os.unlink(temporary_path)


def remove_legacy_public_cache(legacy_root: str) -> int:
    """Delete bill PDFs that releases before 0.3.2 stored under the public www folder.

    Files other than PDFs are left in place. Returns the number of files removed.
    """
    if not os.path.isdir(legacy_root) or os.path.islink(legacy_root):
        return 0
    removed = 0
    for directory, _subdirs, files in os.walk(legacy_root, topdown=False):
        for name in files:
            path = os.path.join(directory, name)
            if os.path.islink(path):
                continue
            if name.lower().endswith(".pdf"):
                try:
                    os.unlink(path)
                    removed += 1
                except OSError:
                    pass
        try:
            os.rmdir(directory)
        except OSError:
            pass
    return removed
