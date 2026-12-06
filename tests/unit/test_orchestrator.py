"""Unit tests for the Bible extraction orchestrator."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from givenpy import given, then, when
from hamcrest import assert_that, contains_exactly, equal_to, has_length, is_

from app.preprocessing.bible import orchestrator


class FakeExtractor:
    """Extractor stand-in that records its inputs and returns two verses."""

    calls: list[tuple[str, str]] = []

    def extract_and_align(self, kikuyu_pdf: str, english_pdf: str) -> pd.DataFrame:
        FakeExtractor.calls.append((kikuyu_pdf, english_pdf))
        return pd.DataFrame({
            "Reference": ["1:1", "1:2"],
            "English": ["a", "b"],
            "Kikuyu": ["x", "y"],
        })


def run_main(argv: list[str], books: list) -> None:
    with patch.object(sys, "argv", ["orchestrator", *argv]):
        with patch.object(orchestrator, "BOOKS", books):
            orchestrator.main()


class TestOrchestratorRegistry(unittest.TestCase):
    def test_book_names_and_files_are_unique(self):
        with given([]):
            books = orchestrator.BOOKS
            with when("collecting names and CSV file names"):
                names = [name for name, _, _ in books]
                files = [fname for _, _, fname in books]
            with then("none repeat"):
                assert_that(len(set(names)), is_(equal_to(len(names))))
                assert_that(len(set(files)), is_(equal_to(len(files))))

    def test_every_registered_book_has_an_aligned_csv(self):
        with given([]):
            folder = Path("data/parallel")
            with when("checking each registered CSV name"):
                missing = [
                    fname
                    for _, _, fname in orchestrator.BOOKS
                    if not (folder / fname).exists()
                ]
            with then("all exist"):
                assert_that(missing, is_(equal_to([])))


class TestOrchestratorMain(unittest.TestCase):
    def setUp(self):
        FakeExtractor.calls = []

    def test_single_book_runs_only_that_book(self):
        books = [
            ("Alpha", FakeExtractor, "alpha_aligned.csv"),
            ("Beta", FakeExtractor, "beta_aligned.csv"),
        ]
        with given([]), tempfile.TemporaryDirectory() as tmp:
            with when("running with --book beta (case-insensitive)"):
                run_main(
                    ["--book", "beta", "--output-dir", tmp, "--kikuyu-pdf", "k.pdf"],
                    books,
                )
            with then("only Beta is written and PDFs are passed through"):
                written = sorted(p.name for p in Path(tmp).iterdir())
                assert_that(written, contains_exactly("beta_aligned.csv"))
                assert_that(FakeExtractor.calls, has_length(1))
                assert_that(FakeExtractor.calls[0][0], is_(equal_to("k.pdf")))
                assert_that(len(pd.read_csv(Path(tmp) / "beta_aligned.csv")), is_(2))

    def test_no_book_runs_all_and_creates_output_dir(self):
        books = [
            ("Alpha", FakeExtractor, "alpha_aligned.csv"),
            ("Beta", FakeExtractor, "beta_aligned.csv"),
        ]
        with given([]), tempfile.TemporaryDirectory() as tmp:
            out = str(Path(tmp) / "new" / "dir")
            with when("running without --book"):
                run_main(["--output-dir", out], books)
            with then("every book is written to the new folder"):
                written = sorted(p.name for p in Path(out).iterdir())
                assert_that(
                    written, contains_exactly("alpha_aligned.csv", "beta_aligned.csv")
                )

    def test_unknown_book_writes_nothing(self):
        with given([]), tempfile.TemporaryDirectory() as tmp:
            with when("asking for a book that is not registered"):
                run_main(
                    ["--book", "Nope", "--output-dir", tmp],
                    [("Alpha", FakeExtractor, "alpha_aligned.csv")],
                )
            with then("no CSV is written"):
                assert_that(list(Path(tmp).iterdir()), has_length(0))
