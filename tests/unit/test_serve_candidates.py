"""Unit tests for candidate retrieval and the translators-missing API paths."""

import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import numpy as np
from fastapi.testclient import TestClient
from givenpy import given, then, when
from hamcrest import assert_that, contains_exactly, empty, equal_to, is_

from app.serve import main


def _fake_translator(projection: np.ndarray) -> SimpleNamespace:
    return SimpleNamespace(
        src_model=MagicMock(),
        projection_matrix=projection,
        tgt_sentences=["alpha", "beta", "gamma"],
        tgt_embeddings=np.array([[1.0, 0.0], [0.0, 1.0], [0.7, 0.7]]),
    )


class TestRetrieveTopK(unittest.TestCase):
    def test_returns_best_candidates_first(self) -> None:
        """Candidates are ordered by cosine similarity to the projected sentence."""
        translator = _fake_translator(np.eye(2))
        with given([]):
            pass

        with when("the source embedding points along the first axis"):
            with patch.object(
                main, "get_sentence_embedding", return_value=np.array([1.0, 0.0])
            ):
                result = main._retrieve_top_k(translator, "hi", 2)

        with then("the closest sentences come first"):
            assert_that([c.text for c in result], contains_exactly("alpha", "gamma"))

    def test_k_larger_than_corpus_is_clamped(self) -> None:
        """Asking for more candidates than sentences returns every sentence once."""
        translator = _fake_translator(np.eye(2))
        with given([]):
            pass

        with when("k exceeds the number of target sentences"):
            with patch.object(
                main, "get_sentence_embedding", return_value=np.array([1.0, 0.0])
            ):
                result = main._retrieve_top_k(translator, "hi", 10)

        with then("only three candidates are returned"):
            assert_that(len(result), is_(equal_to(3)))

    def test_zero_projection_returns_first_sentence(self) -> None:
        """A zero-norm projection falls back to the first target with score 0."""
        translator = _fake_translator(np.zeros((2, 2)))
        with given([]):
            pass

        with when("the projected vector has no direction"):
            with patch.object(
                main, "get_sentence_embedding", return_value=np.array([1.0, 0.0])
            ):
                result = main._retrieve_top_k(translator, "hi", 3)

        with then("one zero-score candidate is returned"):
            assert_that([c.text for c in result], contains_exactly("alpha"))
            assert_that(result[0].score, is_(equal_to(0.0)))

    def test_empty_corpus_returns_no_candidates(self) -> None:
        """No target sentences means no candidates."""
        translator = _fake_translator(np.eye(2))
        with given([]):
            translator.tgt_sentences = []

        with when("retrieving candidates"):
            result = main._retrieve_top_k(translator, "hi", 3)

        with then("the list is empty"):
            assert_that(result, is_(empty()))

    def test_csls_penalty_and_segmenter_are_applied(self) -> None:
        """The source segmenter runs first and the CSLS penalty reshapes scores."""
        translator = _fake_translator(np.eye(2))
        with given([]):
            translator.src_segment_fn = lambda text: text.upper()
            translator.tgt_csls_penalty = np.array([0.0, 0.0, 5.0])

        with when("the penalty heavily punishes the third sentence"):
            with patch.object(
                main, "get_sentence_embedding", return_value=np.array([1.0, 0.0])
            ) as embed:
                result = main._retrieve_top_k(translator, "hi", 3)

        with then("it is ranked last and the segmented text was embedded"):
            assert_that(result[-1].text, is_(equal_to("gamma")))
            assert_that(embed.call_args.args[1], is_(equal_to("HI")))


class TestTranslatorsMissing(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(main.app)

    def _post(self, path: str, extra: dict | None = None):
        payload = {"text": "hi", "source_lang": "en", "target_lang": "ki"}
        payload.update(extra or {})
        return self.client.post(path, json=payload)

    def test_candidates_503_when_not_loaded(self) -> None:
        translators = None
        with given([]):
            main.app.state.translators = translators

        with when("requesting candidates"):
            response = self._post("/translate/candidates")

        with then("the API answers 503"):
            assert_that(response.status_code, is_(equal_to(503)))

    def test_candidates_500_when_direction_missing(self) -> None:
        translators = {"ki_en": object()}
        with given([]):
            main.app.state.translators = translators

        with when("requesting a direction that is not loaded"):
            response = self._post("/translate/candidates")

        with then("the API answers 500"):
            assert_that(response.status_code, is_(equal_to(500)))

    def test_translate_500_when_direction_missing(self) -> None:
        translators = {"ki_en": object()}
        with given([]):
            main.app.state.translators = translators

        with when("translating a direction that is not loaded"):
            response = self._post("/translate", {"method": "retrieval"})

        with then("the API answers 500"):
            assert_that(response.status_code, is_(equal_to(500)))

    def test_translate_dispatches_each_fasttext_method(self) -> None:
        translator = MagicMock()
        with given([]):
            translator.translate_sentence_retrieval.return_value = "R"
            translator.translate_word_by_word.return_value = "W"
            main.app.state.translators = {"en_ki": translator}

        with when("translating with both methods"):
            retrieval = self._post("/translate", {"method": "retrieval"})
            word = self._post("/translate", {"method": "word-by-word"})

        with then("each method calls its own translator function"):
            assert_that(retrieval.json()["translated_text"], is_(equal_to("R")))
            assert_that(word.json()["translated_text"], is_(equal_to("W")))

    def tearDown(self) -> None:
        main.app.state.translators = None
