"""Unit tests for the server's startup and model-info helpers."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from givenpy import given, then, when
from hamcrest import assert_that, contains_exactly, equal_to, has_entries, is_, none

from app.serve import main
from app.shared.model_sync import SyncResult


class TestLoadParallelSentences(unittest.TestCase):
    def test_skips_rows_with_a_missing_side(self) -> None:
        with given([]) as _:
            tmp = TemporaryDirectory()
            self.addCleanup(tmp.cleanup)
            csv_path = Path(tmp.name) / "book.csv"
            csv_path.write_text(
                "English,Kikuyu\nIn the beginning,Mwambĩrĩria\nOnly English,\n",
                encoding="utf-8",
            )
        with when("loading the folder"):
            with patch.object(main.config, "PARALLEL_DATA_DIR", tmp.name):
                ki, en = main._load_parallel_sentences()
        with then("only complete pairs are returned"):
            assert_that(ki, contains_exactly("Mwambĩrĩria"))
            assert_that(en, contains_exactly("In the beginning"))


class TestLoadNeuralTranslator(unittest.TestCase):
    def test_returns_none_without_a_model_directory(self) -> None:
        with given([]) as _:
            missing = "/nonexistent/taura-neural"
        with when("loading the neural translator"):
            with patch.object(main.config, "NEURAL_MODEL_DIR", missing):
                result = main._load_neural_translator()
        with then("the neural method is disabled"):
            assert_that(result, is_(none()))

    def test_loads_the_model_when_the_directory_exists(self) -> None:
        with given([]) as _:
            tmp = TemporaryDirectory()
            self.addCleanup(tmp.cleanup)
        with when("loading the neural translator"):
            with (
                patch.object(main.config, "NEURAL_MODEL_DIR", tmp.name),
                patch.object(main.NeuralTranslator, "load", return_value="model") as load,
            ):
                result = main._load_neural_translator()
        with then("the loaded translator is returned"):
            assert_that(result, equal_to("model"))
            load.assert_called_once_with(tmp.name)


class TestSyncDeployedModels(unittest.TestCase):
    def test_sync_errors_and_updates_are_logged_not_raised(self) -> None:
        with given([]) as _:
            results = [
                SyncResult("fasttext", False, error="offline"),
                SyncResult("marian", True, "abc"),
            ]
        with when("syncing at startup"):
            with (
                patch.object(main.model_sync, "cleanup_legacy_downloads"),
                patch.object(main.model_sync, "cleanup_stale_snapshot_dirs"),
                patch.object(
                    main.model_sync, "sync_all_deployed_models", return_value=results
                ),
                patch.object(main, "logger") as log,
            ):
                main._sync_deployed_models()
        with then("one warning and one info message are logged"):
            assert_that(log.warning.call_count, equal_to(1))
            assert_that(log.info.call_count, equal_to(1))


class TestModelInfo(unittest.TestCase):
    def _info(self, metrics_path: str) -> dict:
        with (
            patch.object(main.config, "DEPLOYED_METRICS_JSON_PATH", metrics_path),
            patch.object(main.model_sync, "sync_all_deployed_models", return_value=[]),
            patch.object(main.model_sync, "cleanup_legacy_downloads"),
            patch.object(main.model_sync, "cleanup_stale_snapshot_dirs"),
            patch.object(main, "_load_neural_translator", return_value=MagicMock()),
        ):
            with TestClient(main.app) as client:
                return client.get("/model/info").json()

    def test_reads_metrics_and_reports_neural_availability(self) -> None:
        with given([]) as _:
            tmp = TemporaryDirectory()
            self.addCleanup(tmp.cleanup)
            path = Path(tmp.name) / "metrics.json"
            path.write_text(json.dumps({"bleu": 41.5}), encoding="utf-8")
        with when("requesting model info"):
            info = self._info(str(path))
        with then("metrics are returned"):
            assert_that(info, has_entries(metrics={"bleu": 41.5}))

    def test_corrupt_metrics_file_yields_empty_metrics(self) -> None:
        with given([]) as _:
            tmp = TemporaryDirectory()
            self.addCleanup(tmp.cleanup)
            path = Path(tmp.name) / "metrics.json"
            path.write_text("{not json", encoding="utf-8")
        with when("requesting model info"):
            info = self._info(str(path))
        with then("metrics are empty instead of an error"):
            assert_that(info, has_entries(metrics={}))
