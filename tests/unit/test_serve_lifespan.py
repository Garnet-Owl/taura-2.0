"""Tests for the server start-up (lifespan) model loading."""

import asyncio
import unittest
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import numpy as np
from givenpy import given, then, when
from hamcrest import assert_that, contains_exactly, equal_to, has_length, is_, none

from app.serve import main


def _run_lifespan(app: SimpleNamespace) -> None:
    async def run() -> None:
        async with main.lifespan(app):
            pass

    asyncio.run(run())


class TestLifespanWithoutModels(unittest.TestCase):
    def test_missing_models_leave_translators_unset(self) -> None:
        """With no deployed FastText files, translators and neural stay unset."""
        with given([]):
            app = SimpleNamespace(state=SimpleNamespace())
            with TemporaryDirectory() as tmp:
                with (
                    patch.object(main, "_sync_deployed_models"),
                    patch.object(main, "_load_neural_translator", return_value=None),
                    patch.object(main.config, "DEPLOYED_KI_MODEL_PATH", f"{tmp}/a"),
                    patch.object(main.config, "DEPLOYED_EN_MODEL_PATH", f"{tmp}/b"),
                    patch.object(main.config, "DEPLOYED_PROJ_KI_EN_PATH", f"{tmp}/c"),
                    patch.object(main.config, "DEPLOYED_PROJ_EN_KI_PATH", f"{tmp}/d"),
                ):
                    with when([]):
                        _run_lifespan(app)

        with then([]):
            assert_that(app.state.translators, is_(none()))
            assert_that(app.state.neural, is_(none()))


class TestLifespanWithModels(unittest.TestCase):
    def _start(self, tgt_rows: int) -> tuple[SimpleNamespace, MagicMock]:
        with TemporaryDirectory() as tmp:
            names = ["ki", "en", "ki_en", "en_ki", "tgt_ki", "tgt_en"]
            paths = {n: f"{tmp}/{n}" for n in names}
            for n in ("ki", "en"):
                open(paths[n], "w").close()
            for n in ("ki_en", "en_ki"):
                np.save(f"{paths[n]}.npy", np.eye(2))
            for n in ("tgt_ki", "tgt_en"):
                np.save(f"{paths[n]}.npy", np.zeros((tgt_rows, 2)))
            app = SimpleNamespace(state=SimpleNamespace())
            translator = MagicMock()
            with (
                patch.object(main, "_sync_deployed_models"),
                patch.object(main, "_load_neural_translator", return_value=None),
                patch.object(main.fasttext, "load_model", return_value=MagicMock()),
                patch.object(
                    main,
                    "_load_parallel_sentences",
                    return_value=(["k1", "k2", "k3"], ["e1", "e2", "e3"]),
                ),
                patch.object(
                    main, "CrossLingualTranslator", return_value=translator
                ) as cls,
                patch.object(main.config, "DEPLOYED_KI_MODEL_PATH", paths["ki"]),
                patch.object(main.config, "DEPLOYED_EN_MODEL_PATH", paths["en"]),
                patch.object(
                    main.config, "DEPLOYED_PROJ_KI_EN_PATH", f"{paths['ki_en']}.npy"
                ),
                patch.object(
                    main.config, "DEPLOYED_PROJ_EN_KI_PATH", f"{paths['en_ki']}.npy"
                ),
                patch.object(
                    main.config, "DEPLOYED_TGT_EMBS_KI_PATH", f"{paths['tgt_ki']}.npy"
                ),
                patch.object(
                    main.config, "DEPLOYED_TGT_EMBS_EN_PATH", f"{paths['tgt_en']}.npy"
                ),
            ):
                _run_lifespan(app)
        return app, cls

    def test_both_directions_are_built_and_indexed(self) -> None:
        """Both translation directions are built and get a vocabulary index."""
        with given([]):
            with when([]):
                app, cls = self._start(tgt_rows=3)

        with then([]):
            assert_that(list(app.state.translators), contains_exactly("ki_en", "en_ki"))
            assert_that(cls.call_count, equal_to(2))
            translator = app.state.translators["ki_en"]
            assert_that(translator.build_vocab_hnsw_index.call_count, equal_to(2))

    def test_sentences_are_trimmed_to_the_precomputed_embeddings(self) -> None:
        """Retrieval corpora are cut to the number of precomputed embeddings."""
        with given([]):
            with when([]):
                _, cls = self._start(tgt_rows=2)

        with then([]):
            ki_en_call, en_ki_call = cls.call_args_list
            assert_that(ki_en_call.args[3], has_length(2))
            assert_that(en_ki_call.args[3], has_length(2))


if __name__ == "__main__":
    unittest.main()
