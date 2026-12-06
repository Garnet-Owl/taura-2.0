"""Tests for scripts.fetch_external_data cleaning helpers."""

import unittest

import pandas as pd
from givenpy import given, then, when
from hamcrest import assert_that, contains_exactly, equal_to

from scripts.fetch_external_data import clean_pairs, drop_known_pairs, filter_multi_open


class TestCleanPairs(unittest.TestCase):
    def test_empty_and_duplicate_rows_are_dropped(self) -> None:
        with given([]):
            df = pd.DataFrame({
                "English": [" a ", "a", "", "b", None],
                "Kikuyu": ["x", "x", "y", " ", "z"],
            })
        with when([]):
            result = clean_pairs(df)
        with then([]):
            assert_that(list(result["English"]), contains_exactly("a"))
            assert_that(list(result["Kikuyu"]), contains_exactly("x"))


class TestDropKnownPairs(unittest.TestCase):
    def test_pairs_already_in_the_corpus_are_removed_ignoring_case_and_punctuation(
        self,
    ) -> None:
        with given([]):
            df = pd.DataFrame({
                "English": ["Hello!", "Bye"],
                "Kikuyu": ["Wĩ mwega", "Tigana"],
            })
            known = {"wĩ mwega"}
        with when([]):
            result = drop_known_pairs(df, known)
        with then([]):
            assert_that(len(result), equal_to(1))
            assert_that(result.iloc[0]["Kikuyu"], equal_to("Tigana"))


class TestFilterMultiOpen(unittest.TestCase):
    def test_low_scores_duplicates_and_bad_ratios_are_dropped(self) -> None:
        with given([]):
            df = pd.DataFrame({
                "english": [
                    "one two three",
                    "one two three",
                    "four five six",
                    "seven eight nine",
                    "ten eleven twelve",
                ],
                "kikuyu": ["a b c", "a b c", "d e f", "g h i", "j k l"],
                "english_token_count": [3, 3, 3, 3, 3],
                "kikuyu_token_count": [3, 3, 3, 30, 3],
                "translation_quality_score": [10, 10, 5, 10, 9],
            })
        with when([]):
            result = filter_multi_open(df)
        with then([]):
            assert_that(
                list(result["english"]),
                contains_exactly("one two three", "ten eleven twelve"),
            )
