"""Unit tests for the CTranslate2 Marian neural translator wrapper."""

import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from givenpy import given, then, when
from hamcrest import assert_that, equal_to, is_

from app.api.neural import DirectionModel, NeuralTranslator, load_direction


def _fake_sentencepiece() -> MagicMock:
    sp = MagicMock()
    sp.encode.side_effect = lambda texts, out_type: [t.split() for t in texts]
    sp.decode.side_effect = lambda pieces: [" ".join(p) for p in pieces]
    return sp


def _direction(output_tokens: list[str], prefix: list[str]) -> DirectionModel:
    ct2 = MagicMock()
    ct2.translate_batch.return_value = [SimpleNamespace(hypotheses=[output_tokens])]
    return DirectionModel(ct2, _fake_sentencepiece(), _fake_sentencepiece(), prefix)


class TestNeuralTranslator(unittest.TestCase):
    def test_kikuyu_to_english_uses_ki_en_model(self):
        """Ki->En encodes the source with </s> and decodes the hypothesis."""
        with given([]) as _:
            ki_en = _direction(["In", "the", "beginning"], [])
            en_ki = _direction(["unused"], [">>swh<<"])
            translator = NeuralTranslator({"ki_en": ki_en, "en_ki": en_ki}, beam_size=2)

        with when("translating Kikuyu to English"):
            result = translator.translate("Kĩambĩrĩria-inĩ", "ki", "en")

        with then("the ki_en model sees the tokens and the result is clean text"):
            args, kwargs = ki_en.translator.translate_batch.call_args
            assert_that(args[0], is_(equal_to([["Kĩambĩrĩria-inĩ", "</s>"]])))
            assert_that(kwargs["beam_size"], is_(equal_to(2)))
            assert_that(result, is_(equal_to("In the beginning")))
            en_ki.translator.translate_batch.assert_not_called()

    def test_english_to_kikuyu_adds_target_language_tag(self):
        """En->Ki prefixes the source with the language tag used in fine-tuning."""
        with given([]) as _:
            en_ki = _direction(["Mwathani"], [">>swh<<"])
            translator = NeuralTranslator({"ki_en": _direction([], []), "en_ki": en_ki})

        with when("translating English to Kikuyu"):
            result = translator.translate("Lord", "en", "ki")

        with then("the tag leads the source tokens"):
            args, _ = en_ki.translator.translate_batch.call_args
            assert_that(args[0], is_(equal_to([[">>swh<<", "Lord", "</s>"]])))
            assert_that(result, is_(equal_to("Mwathani")))

    def test_rejects_unsupported_direction(self):
        """Only Kikuyu <-> English is supported."""
        with given([]) as _:
            translator = NeuralTranslator({"ki_en": _direction([], [])})

        with when("translating from French"):

            def action():
                translator.translate("Bonjour", "fr", "en")

        with then("a ValueError is raised"):
            self.assertRaises(ValueError, action)


class TestNeuralTranslatorLoading(unittest.TestCase):
    def test_load_only_directions_present_on_disk(self):
        """load() builds a model for each direction folder that exists."""
        with given([]) as _:
            with tempfile.TemporaryDirectory() as model_dir:
                os.makedirs(os.path.join(model_dir, "ki_en"))
                sentinel = object()

                with patch(
                    "app.api.neural.load_direction", return_value=sentinel
                ) as loader:
                    with when("loading a directory that holds only ki_en"):
                        translator = NeuralTranslator.load(model_dir, threads=2)

                with then("only that direction is loaded, with its prefix and threads"):
                    assert_that(list(translator.models), is_(equal_to(["ki_en"])))
                    loader.assert_called_once_with(os.path.join(model_dir, "ki_en"), [], 2)

    def test_load_direction_uses_cpu_int8_and_both_tokenizers(self):
        """load_direction() runs on CPU in int8 and reads source/target .spm files."""
        with given([]) as _:
            with (
                patch("app.api.neural.ctranslate2.Translator") as ct2,
                patch("app.api.neural.spm.SentencePieceProcessor") as spm_cls,
            ):
                with when("loading one direction"):
                    model = load_direction("/m/en_ki", [">>swh<<"], threads=3)

                with then("CPU int8 is requested and both tokenizers are loaded"):
                    ct2.assert_called_once_with(
                        "/m/en_ki", device="cpu", compute_type="int8", intra_threads=3
                    )
                    files = [c.kwargs["model_file"] for c in spm_cls.call_args_list]
                    assert_that(
                        files,
                        is_(equal_to(["/m/en_ki/source.spm", "/m/en_ki/target.spm"])),
                    )
                    assert_that(model.prefix, is_(equal_to([">>swh<<"])))
