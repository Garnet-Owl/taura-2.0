"""Unit tests for the seed dictionary builder."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
from givenpy import given, then, when
from hamcrest import (
    assert_that,
    calling,
    contains_inanyorder,
    equal_to,
    is_in,
    raises,
)

from app.preprocessing.seed.core import build_seed_dictionary, normalize_word


class TestNormalizeWord(unittest.TestCase):
    def test_lowercases_strips_punctuation_and_maps_macrons(self) -> None:
        with given([]) as _:
            word = "“Mūtī,”"
        with when("normalizing"):
            result = normalize_word(word)
        with then("the word is lowercase, unquoted and uses tildes"):
            assert_that(result, equal_to("mũtĩ"))


class TestBuildSeedDictionary(unittest.TestCase):
    def _build(self, rows: list[tuple[str, str]], top_k: int = 1000) -> pd.DataFrame:
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        src = Path(tmp.name) / "pairs.csv"
        out = Path(tmp.name) / "nested" / "seed.csv"
        pd.DataFrame(rows, columns=["English", "Kikuyu"]).to_csv(src, index=False)
        build_seed_dictionary(str(src), str(out), top_k)
        return pd.read_csv(out)

    def test_pairs_cooccurring_three_times_are_matched(self) -> None:
        with given([]) as _:
            rows = [("mountain", "kĩrĩma")] * 3
        with when("building the dictionary"):
            result = self._build(rows)
        with then("manual pairs and the co-occurring words are included"):
            pairs = set(zip(result["English"], result["Kikuyu"], strict=False))
            assert_that(("water", "maĩ"), is_in(pairs))
            assert_that(("mountain", "kĩrĩma"), is_in(pairs))

    def test_identical_tokens_and_stopwords(self) -> None:
        with given([]) as _:
            rows = [("visit Ruiru and the town", "ũka Ruiru and the itũũra")] * 2
        with when("building the dictionary"):
            result = self._build(rows, top_k=6)
        with then("repeated identical words map to themselves, stopwords do not"):
            pairs = set(zip(result["English"], result["Kikuyu"], strict=False))
            assert_that(("ruiru", "ruiru"), is_in(pairs))
            assert_that(("the", "the") in pairs, equal_to(False))

    def test_top_k_limits_statistical_matches(self) -> None:
        with given([]) as _:
            rows = [("alpha beta gamma", "aaa bbb ccc")] * 3
        with when("building with a tiny top_k"):
            result = self._build(rows, top_k=7)
        with then("output stops at top_k rows (6 manual + 1 statistical)"):
            assert_that(len(result), equal_to(7))
            assert_that(
                list(result["English"][:6]),
                contains_inanyorder(*["water", "god", "hello", "coffee", "tree", "food"]),
            )


class TestBuildSeedDictionaryFromExcel(unittest.TestCase):
    def test_reads_only_sheets_with_both_columns(self) -> None:
        with given([]) as _:
            tmp = TemporaryDirectory()
            src = Path(tmp.name) / "d.xlsx"
            out = Path(tmp.name) / "o" / "seed.csv"
            good = pd.DataFrame({"English": ["mountain"] * 3, "Kikuyu": ["kĩrĩma"] * 3})
            other = pd.DataFrame({"Notes": ["x"]})
            with pd.ExcelWriter(src) as writer:
                good.to_excel(writer, sheet_name="good", index=False)
                other.to_excel(writer, sheet_name="other", index=False)
        with when("building from the workbook"):
            build_seed_dictionary(str(src), str(out), 1000)
            result = pd.read_csv(out)
        with then("the sheet with both columns is used and the folder is created"):
            pairs = set(zip(result["English"], result["Kikuyu"], strict=False))
            assert_that(("mountain", "kĩrĩma"), is_in(pairs))
            tmp.cleanup()

    def test_workbook_without_required_columns_raises(self) -> None:
        with given([]) as _:
            tmp = TemporaryDirectory()
            src = Path(tmp.name) / "d.xlsx"
            pd.DataFrame({"Notes": ["x"]}).to_excel(src, index=False)
        with then("a clear error is raised"):
            assert_that(
                calling(build_seed_dictionary).with_args(
                    str(src), str(Path(tmp.name) / "o.csv"), 10
                ),
                raises(ValueError, "English"),
            )
            tmp.cleanup()
