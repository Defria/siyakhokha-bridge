"""Tests for private bill PDF storage."""

from __future__ import annotations

import importlib.util
import os
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = (
    Path(__file__).resolve().parents[1]
    / "custom_components"
    / "siyakhokha_bridge"
    / "documents.py"
)
SPEC = importlib.util.spec_from_file_location("siyakhokha_test_documents", MODULE_PATH)
assert SPEC and SPEC.loader
DOCUMENTS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(DOCUMENTS)


class DocumentIdTests(unittest.TestCase):
    def test_strips_unsafe_characters(self) -> None:
        self.assertEqual(DOCUMENTS.document_id("../12 34/56"), "123456")
        self.assertEqual(DOCUMENTS.document_id("2026/02/26"), "20260226")

    def test_empty_values_have_no_id(self) -> None:
        self.assertIsNone(DOCUMENTS.document_id(None))
        self.assertIsNone(DOCUMENTS.document_id("/.."))


class PdfWriterTests(unittest.TestCase):
    def test_writes_pdf(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "cache", "bill.pdf")
            DOCUMENTS.write_pdf_atomically(path, b"\n%PDF-1.7\nbody")

            self.assertTrue(DOCUMENTS.is_valid_pdf(path))
            self.assertEqual(os.listdir(os.path.dirname(path)), ["bill.pdf"])

    def test_rejects_non_pdf(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "bill.pdf")
            with self.assertRaises(ValueError):
                DOCUMENTS.write_pdf_atomically(path, b"<html>login</html>")
            self.assertEqual(os.listdir(directory), [])

    def test_missing_file_is_not_valid(self) -> None:
        self.assertFalse(DOCUMENTS.is_valid_pdf("/nonexistent/bill.pdf"))


class LegacyCleanupTests(unittest.TestCase):
    def test_removes_public_pdfs_and_empty_folders(self) -> None:
        with tempfile.TemporaryDirectory() as www:
            root = os.path.join(www, "siyakhokha_bridge")
            entry = os.path.join(root, "01KQ55QENZXE3H")
            os.makedirs(entry)
            Path(entry, "2026-02-26.pdf").write_bytes(b"%PDF-")
            Path(entry, "2026-03-26.pdf").write_bytes(b"%PDF-")

            self.assertEqual(DOCUMENTS.remove_legacy_public_cache(root), 2)
            self.assertFalse(os.path.exists(root))

    def test_keeps_unrelated_files(self) -> None:
        with tempfile.TemporaryDirectory() as www:
            root = os.path.join(www, "siyakhokha_bridge")
            os.makedirs(root)
            Path(root, "bill.pdf").write_bytes(b"%PDF-")
            Path(root, "notes.txt").write_bytes(b"keep")

            self.assertEqual(DOCUMENTS.remove_legacy_public_cache(root), 1)
            self.assertTrue(Path(root, "notes.txt").exists())

    def test_missing_folder(self) -> None:
        with tempfile.TemporaryDirectory() as www:
            missing = os.path.join(www, "siyakhokha_bridge")
            self.assertEqual(DOCUMENTS.remove_legacy_public_cache(missing), 0)


if __name__ == "__main__":
    unittest.main()
