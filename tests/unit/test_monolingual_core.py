"""Unit tests for the monolingual Bible PDF text extractor."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import fitz
from givenpy import given, then, when
from hamcrest import assert_that, contains_exactly, equal_to, has_length

from app.preprocessing.monolingual import core


def _write_pdf(path: Path, lines: list[str]) -> None:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 72), "\n".join(lines))
    doc.save(str(path))
    doc.close()


class TestExtractSentences(unittest.TestCase):
    def test_keeps_only_verse_like_lines(self) -> None:
        with given([]) as _:
            tmp = TemporaryDirectory()
            self.addCleanup(tmp.cleanup)
            pdf = Path(tmp.name) / "bible.pdf"
            verse = "In the beginning God created the heaven"
            _write_pdf(pdf, ["GENESIS", "1 . 2 3 4 5 6 7 8 9 0 1 2 3 4 5", verse])
        with when("extracting sentences"):
            result = core.extract_sentences_from_pdf(pdf)
        with then("only the verse text is returned"):
            assert_that(result, contains_exactly(verse))


class TestMain(unittest.TestCase):
    def test_writes_normalized_sentences_and_skips_missing_pdf(self) -> None:
        with given([]) as _:
            tmp = TemporaryDirectory()
            self.addCleanup(tmp.cleanup)
            root = Path(tmp.name)
            english_pdf = root / "English_Bible_all.pdf"
            _write_pdf(english_pdf, ["In the beginning God created the heaven"])
            out = root / "out" / "en.txt"
            pdf_map = {"kikuyu": root / "missing.pdf", "english": english_pdf}
            out_map = {"kikuyu": root / "out" / "ki.txt", "english": out}
        with when("running main"):
            with (
                patch.object(core, "_PDF_MAP", pdf_map),
                patch.object(core, "_MONOLINGUAL_MAP", out_map),
            ):
                core.main()
        with then("only the English file is written, one line per sentence"):
            lines = out.read_text(encoding="utf-8").splitlines()
            assert_that(lines, has_length(1))
            assert_that(out_map["kikuyu"].exists(), equal_to(False))
