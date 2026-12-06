"""Tests for the data loading and saving helpers in scripts.train_embeddings."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from givenpy import given, then, when
from hamcrest import assert_that, contains_exactly, equal_to, has_entries

from scripts import train_embeddings as te


def _write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


class TestLoadSentences(unittest.TestCase):
    def test_skips_rows_with_a_blank_or_missing_side(self) -> None:
        """Only rows with both a Kikuyu and an English sentence are kept."""
        with TemporaryDirectory() as tmp:
            tsv = Path(tmp) / "s.tsv"
            _write(tsv, "kikuyu\tenglish\nwega\tgood\n \tempty\nnoside\t\n")
            with given([]):
                pass
            with when([]):
                ki, en = te.load_sentences(str(tsv))

        with then([]):
            assert_that(ki, contains_exactly("wega"))
            assert_that(en, contains_exactly("good"))

    def test_quotes_are_kept_verbatim(self) -> None:
        """A double quote inside a sentence is not treated as CSV quoting."""
        with TemporaryDirectory() as tmp:
            tsv = Path(tmp) / "s.tsv"
            _write(tsv, 'kikuyu\tenglish\n"a\t"b"\n')
            with given([]):
                pass
            with when([]):
                ki, en = te.load_sentences(str(tsv))

        with then([]):
            assert_that(ki, contains_exactly('"a'))
            assert_that(en, contains_exactly('"b"'))

    def test_load_train_and_val_returns_both_splits(self) -> None:
        """The train and validation files are returned in order."""
        with TemporaryDirectory() as tmp:
            tr, va = Path(tmp) / "t.tsv", Path(tmp) / "v.tsv"
            _write(tr, "kikuyu\tenglish\nk1\te1\n")
            _write(va, "kikuyu\tenglish\nk2\te2\n")
            with given([]):
                pass
            with when([]):
                result = te.load_train_and_val(str(tr), str(va))

        with then([]):
            assert_that(
                result,
                equal_to((["k1"], ["e1"], ["k2"], ["e2"])),
            )


class TestLoadAllParallelCsvs(unittest.TestCase):
    def test_reads_nested_csvs_and_skips_incomplete_rows(self) -> None:
        """CSVs in sub-folders are read; rows missing a side are dropped."""
        with TemporaryDirectory() as tmp:
            sub = Path(tmp) / "sub"
            sub.mkdir()
            _write(Path(tmp) / "a.csv", "English,Kikuyu\nhello,thaa\nonly,\n")
            _write(sub / "b.csv", "English,Kikuyu\nbye,tigwo\n")
            with given([]):
                pass
            with when([]):
                ki, en = te.load_all_parallel_csvs(tmp)

        with then([]):
            assert_that(ki, contains_exactly("thaa", "tigwo"))
            assert_that(en, contains_exactly("hello", "bye"))

    def test_empty_directory_raises(self) -> None:
        """A directory without CSVs is an error, not an empty corpus."""
        with TemporaryDirectory() as tmp:
            with given([]):
                pass
            with when([]):
                with self.assertRaises(FileNotFoundError):
                    te.load_all_parallel_csvs(tmp)


class TestWriteMonolingualTxt(unittest.TestCase):
    def test_writes_one_sentence_per_line_and_creates_folders(self) -> None:
        """Parent folders are created and each sentence gets its own line."""
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "deep" / "ki.txt"
            with given([]):
                pass
            with when([]):
                te.write_monolingual_txt(["a b", "c"], str(path))
                text = path.read_text(encoding="utf-8")

        with then([]):
            assert_that(text, equal_to("a b\nc\n"))


class TestSaveMetrics(unittest.TestCase):
    def test_metrics_are_written_as_json(self) -> None:
        """The metrics dictionary round-trips through the JSON file."""
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "m.json"
            with given([]):
                pass
            with when([]):
                with patch.object(te, "logger"):
                    te.save_metrics({"ki_en": {"bleu": 1.5}}, str(path))
                saved = json.loads(path.read_text(encoding="utf-8"))

        with then([]):
            assert_that(saved, has_entries(ki_en={"bleu": 1.5}))

    def test_existing_scores_are_kept_when_new_ones_are_merged(self) -> None:
        """Saving new training metrics keeps earlier offline evaluation scores."""
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "m.json"
            existing = {"kikuyu_to_english": {"bleu": 30.0, "chrf": 50.0}}
            _write(path, json.dumps(existing))
            with given([]):
                pass
            with when([]):
                with patch.object(te, "logger"):
                    te.save_metrics({"kikuyu_to_english": {"bleu": 31.0}}, str(path))
                saved = json.loads(path.read_text(encoding="utf-8"))

        with then([]):
            assert_that(saved["kikuyu_to_english"], equal_to({"bleu": 31.0, "chrf": 50.0}))
            assert_that(saved["english_to_kikuyu"], equal_to({}))

    def test_corrupt_existing_file_is_overwritten(self) -> None:
        """An unreadable metrics file does not stop the new scores being saved."""
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "m.json"
            _write(path, "{not json")
            with given([]):
                pass
            with when([]):
                with patch.object(te, "logger"):
                    te.save_metrics({"english_to_kikuyu": {"bleu": 2.0}}, str(path))
                saved = json.loads(path.read_text(encoding="utf-8"))

        with then([]):
            assert_that(saved, equal_to({"english_to_kikuyu": {"bleu": 2.0}}))


if __name__ == "__main__":
    unittest.main()
