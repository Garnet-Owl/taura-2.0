"""Unit tests for picking the latest FastText training run directory."""

import os
import tempfile
import unittest
from unittest.mock import patch

from givenpy import given, then, when
from hamcrest import assert_that, equal_to

from app.shared import config


def _make_run(models_dir: str, name: str, mtime: int, complete: bool) -> str:
    run_dir = os.path.join(models_dir, name)
    os.makedirs(run_dir)
    files = config._REQUIRED_RUN_FILES if complete else ("ki.bin",)
    for file_name in files:
        with open(os.path.join(run_dir, file_name), "wb") as f:
            f.write(b"x")
    os.utime(run_dir, (mtime, mtime))
    return run_dir


class TestLatestRunDir(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="taura-test-")
        self.models_dir = self._tmp.name

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _latest(self) -> str:
        with patch.object(config, "MODELS_DIR", self.models_dir):
            return config.get_latest_run_dir()

    def test_missing_models_dir_returns_it(self) -> None:
        with given([]):
            self.models_dir = os.path.join(self.models_dir, "absent")
        with when("the latest run is looked up"):
            result = self._latest()
        with then("the models directory itself is returned"):
            assert_that(result, equal_to(self.models_dir))

    def test_no_runs_returns_models_dir(self) -> None:
        with given([]):
            os.makedirs(os.path.join(self.models_dir, "fasttext-deployed"))
        with when("the latest run is looked up"):
            result = self._latest()
        with then("the models directory itself is returned"):
            assert_that(result, equal_to(self.models_dir))

    def test_newest_complete_run_wins_over_newer_incomplete_run(self) -> None:
        with given([]):
            older = _make_run(self.models_dir, "run_1", 1_000, complete=True)
            _make_run(self.models_dir, "run_2", 2_000, complete=False)
        with when("the latest run is looked up"):
            result = self._latest()
        with then("the complete run is chosen"):
            assert_that(result, equal_to(older))

    def test_incomplete_runs_are_used_when_none_is_complete(self) -> None:
        with given([]):
            _make_run(self.models_dir, "run_1", 1_000, complete=False)
            newer = _make_run(self.models_dir, "run_2", 2_000, complete=False)
        with when("the latest run is looked up"):
            result = self._latest()
        with then("the newest incomplete run is chosen"):
            assert_that(result, equal_to(newer))
