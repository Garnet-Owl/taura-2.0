"""Tests for the dataset splitting helpers in app.api.split."""

import unittest

from givenpy import given, then, when
from hamcrest import assert_that, calling, contains_exactly, equal_to, raises

from app.api.split import split_by_hash, split_data


class TestSplitData(unittest.TestCase):
    def test_sizes_follow_the_ratios_and_nothing_is_lost(self) -> None:
        """A 100-item list splits 80/10/10 with every item used once."""
        with given([]):
            data = list(range(100))
        with when([]):
            train, val, test = split_data(data, seed=1)
        with then([]):
            assert_that((len(train), len(val), len(test)), equal_to((80, 10, 10)))
            assert_that(sorted(train + val + test), equal_to(data))

    def test_same_seed_gives_same_split(self) -> None:
        """A fixed seed makes the split reproducible."""
        with given([]):
            data = list(range(50))
        with when([]):
            first = split_data(data, seed=7)
            second = split_data(data, seed=7)
        with then([]):
            assert_that(first, equal_to(second))

    def test_input_list_is_not_modified(self) -> None:
        """Splitting shuffles a copy, not the caller's list."""
        with given([]):
            data = list(range(20))
        with when([]):
            split_data(data, seed=3)
        with then([]):
            assert_that(data, equal_to(list(range(20))))

    def test_ratios_must_sum_to_one(self) -> None:
        """Ratios that do not add up to 1 are rejected."""
        with then([]):
            assert_that(
                calling(split_data).with_args([1], 0.5, 0.1, 0.1), raises(ValueError)
            )


class TestSplitByHash(unittest.TestCase):
    def test_pair_stays_in_same_split_when_data_grows(self) -> None:
        """Adding new pairs never moves an existing pair to another split."""
        with given([]):
            base = [(f"ki{i}", f"en{i}") for i in range(200)]
            more = base + [(f"ki{i}", f"en{i}") for i in range(200, 400)]
        with when([]):
            small = split_by_hash(base)
            large = split_by_hash(more)
        with then([]):
            for part_small, part_large in zip(small, large, strict=False):
                assert_that(set(part_small) <= set(part_large), equal_to(True))

    def test_keeps_input_order_and_covers_all_pairs(self) -> None:
        """Each split keeps input order and together they hold every pair."""
        with given([]):
            data = [(f"ki{i}", f"en{i}") for i in range(100)]
        with when([]):
            train, val, test = split_by_hash(data)
        with then([]):
            assert_that(sorted(train + val + test), equal_to(sorted(data)))
            assert_that(train, contains_exactly(*[d for d in data if d in set(train)]))

    def test_different_seed_changes_the_split(self) -> None:
        """A different seed produces a different assignment."""
        with given([]):
            data = [(f"ki{i}", f"en{i}") for i in range(200)]
        with then([]):
            assert_that(
                split_by_hash(data, seed=1) != split_by_hash(data, seed=2), equal_to(True)
            )

    def test_ratios_must_sum_to_one(self) -> None:
        """Ratios that do not add up to 1 are rejected."""
        with then([]):
            assert_that(
                calling(split_by_hash).with_args([("a", "b")], 0.9, 0.9, 0.9),
                raises(ValueError),
            )
