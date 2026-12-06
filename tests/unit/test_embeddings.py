"""Unit tests for cross-lingual word embeddings alignment and translation."""

import sys
import unittest
from unittest.mock import MagicMock, patch

import numpy as np
from givenpy import given, then, when
from hamcrest import assert_that, equal_to, is_

from app.api import embeddings
from app.api.embeddings import (
    CrossLingualTranslator,
    compute_csls_penalty,
    extract_identical_string_dictionary,
    extract_parallel_proper_noun_anchors,
    get_sentence_embedding,
    get_total_memory_gb,
    get_worker_count,
    iterative_procrustes,
    learn_alignment_matrix,
)


class TestEmbeddings(unittest.TestCase):
    def test_get_sentence_embedding_averaging(self):
        """Sentence embedding should be the average of its word embeddings."""
        with given([]) as _:
            # Mock FastText model
            mock_model = MagicMock()

            # Words "hello" and "world" have specific vectors
            vector_hello = np.array([1.0, 2.0, 3.0], dtype=np.float32)
            vector_world = np.array([4.0, 5.0, 6.0], dtype=np.float32)

            def get_word_vector(word):
                if word == "hello":
                    return vector_hello
                elif word == "world":
                    return vector_world
                return np.zeros(3, dtype=np.float32)

            mock_model.get_word_vector.side_effect = get_word_vector
            sentence = "Hello, world!"  # Will normalize to "hello world"

        with when("computing the sentence embedding"):
            emb = get_sentence_embedding(mock_model, sentence)

        with then("the embedding is the average of word vectors"):
            expected_emb = (vector_hello + vector_world) / 2.0
            np.testing.assert_array_almost_equal(emb, expected_emb)

    def test_get_sentence_embedding_empty_returns_zeros(self):
        """An empty or unaligned sentence should return a zero vector."""
        with given([]) as _:
            mock_model = MagicMock()
            mock_model.get_dimension.return_return = 3
            mock_model.get_word_vector.return_value = np.zeros(3, dtype=np.float32)
            sentence = ""

        with when("computing embedding for an empty sentence"):
            emb = get_sentence_embedding(mock_model, sentence, dim=3)

        with then("the embedding is a zero vector"):
            np.testing.assert_array_equal(emb, np.zeros(3, dtype=np.float32))

    def test_learn_alignment_matrix_orthogonal_procrustes(self):
        """Alignment matrix should map source space to target space accurately."""
        with given([]) as _:
            # Create a known orthogonal rotation matrix R (90 degrees around Z axis)
            R = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])

            # Random source points
            np.random.seed(42)
            X = np.random.randn(3, 10)  # dim x num_points

            # Target points are rotated source points
            Y = R @ X

        with when("learning the alignment matrix"):
            W = learn_alignment_matrix(X, Y)

        with then("the learned matrix is close to the rotation matrix"):
            np.testing.assert_array_almost_equal(W, R, decimal=6)
            # Check orthogonality
            np.testing.assert_array_almost_equal(W.T @ W, np.eye(3), decimal=6)

    def test_translator_sentence_retrieval(self):
        """Translator should select the closest target sentence via retrieval."""
        with given([]) as _:
            # Mock source and target models
            mock_src_model = MagicMock()
            mock_tgt_model = MagicMock()

            # Dimension is 2
            mock_src_model.get_dimension.return_value = 2
            mock_tgt_model.get_dimension.return_value = 2

            # Identity projection matrix
            W = np.eye(2)

            # Candidates in target language
            tgt_sentences = ["apple", "banana"]

            # Mock word vectors
            # "apple" -> [1.0, 0.0], "banana" -> [0.0, 1.0]
            def get_tgt_vector(word):
                if word == "apple":
                    return np.array([1.0, 0.0])
                if word == "banana":
                    return np.array([0.0, 1.0])
                return np.zeros(2)

            mock_tgt_model.get_word_vector.side_effect = get_tgt_vector

            # Source query
            # "apple" in source language maps to [0.9, 0.1]
            def get_src_vector(word):
                if word == "mubuyu":
                    return np.array([0.9, 0.1])
                return np.zeros(2)

            mock_src_model.get_word_vector.side_effect = get_src_vector

            # Instantiate translator
            translator = CrossLingualTranslator(
                src_model=mock_src_model,
                tgt_model=mock_tgt_model,
                projection_matrix=W,
                tgt_sentences=tgt_sentences,
            )

        with when("translating the source sentence"):
            translation = translator.translate_sentence_retrieval("mubuyu")

        with then("the closest target sentence is retrieved"):
            assert_that(translation, is_(equal_to("apple")))

    def test_translator_word_by_word(self):
        """Translator should translate word-by-word by mapping vocab items."""
        with given([]) as _:
            mock_src_model = MagicMock()
            mock_tgt_model = MagicMock()

            mock_src_model.get_dimension.return_value = 2
            mock_tgt_model.get_dimension.return_value = 2

            W = np.eye(2)

            # Mock vocabulary
            mock_tgt_model.get_words.return_value = ["apple", "banana"]

            def get_tgt_vector(word):
                if word == "apple":
                    return np.array([1.0, 0.0])
                if word == "banana":
                    return np.array([0.0, 1.0])
                return np.zeros(2)

            mock_tgt_model.get_word_vector.side_effect = get_tgt_vector

            def get_src_vector(word):
                if word == "mubuyu":
                    return np.array([0.9, 0.1])
                return np.zeros(2)

            mock_src_model.get_word_vector.side_effect = get_src_vector

            mock_src_model.get_words.return_value = ["mubuyu"]
            translator = CrossLingualTranslator(
                src_model=mock_src_model,
                tgt_model=mock_tgt_model,
                projection_matrix=W,
                tgt_sentences=[],
            )

        with when("translating word-by-word"):
            translation = translator.translate_word_by_word("mubuyu")

        with then("each word is translated to its closest vocabulary target"):
            assert_that(translation, is_(equal_to("apple")))


class TestIterativeProcrustes(unittest.TestCase):
    def test_iterative_procrustes_recovers_rotation(self):
        """Iterative Procrustes should converge to the known rotation matrix."""
        with given([]) as _:
            # A known 10-degree rotation in 2D
            theta = np.radians(10)
            c, s = np.cos(theta), np.sin(theta)
            R = np.array([[c, -s], [s, c]])
            np.random.seed(7)
            X = np.random.randn(2, 50)  # src embeddings (dim x N)
            Y = R @ X  # target embeddings under the known rotation

            # Start from the exact solution to ensure it remains stable
            # (Mutual nearest neighbors will perfectly pair X and Y)
            W_init = R.copy()

        with when("running iterative Procrustes refinement for 5 steps"):
            W_refined = iterative_procrustes(X, Y, W_init, n_iters=5, csls_k=2)

        with then("the refined matrix is orthogonal and close to R"):
            np.testing.assert_array_almost_equal(
                W_refined @ W_refined.T, np.eye(2), decimal=5
            )
            np.testing.assert_array_almost_equal(W_refined, R, decimal=4)

    def test_iterative_procrustes_returns_orthogonal_matrix(self):
        """Iterative Procrustes output must always be orthogonal regardless of data."""
        with given([]) as _:
            np.random.seed(21)
            X = np.random.randn(10, 100)
            Y = np.random.randn(10, 100)
            W_init = learn_alignment_matrix(X, Y)

        with when("running 3 refinement iterations on random data"):
            W_refined = iterative_procrustes(X, Y, W_init, n_iters=3, csls_k=2)

        with then("the result matrix is orthogonal"):
            product = W_refined @ W_refined.T
            np.testing.assert_array_almost_equal(product, np.eye(10), decimal=5)


class TestCrossLingualAlignmentPipeline(unittest.TestCase):
    def test_extract_identical_string_dictionary(self):
        """Should extract matching strings > 2 chars or digits."""
        with given([]) as _:
            src_words = ["hello", "world", "123", "a", "kenya", "mũndũ"]
            tgt_words = ["kenya", "earth", "123", "a", "hi"]

        with when("extracting identical strings"):
            seed = extract_identical_string_dictionary(src_words, tgt_words)

        with then("only valid overlapping strings are extracted"):
            assert_that(len(seed), is_(equal_to(2)))
            assert_that(seed, is_(equal_to(["123", "kenya"])))  # Sorted order

    def test_extract_parallel_proper_noun_anchors_finds_shared_names(self):
        """Should extract proper nouns appearing verbatim in both sides of a pair."""
        with given([]) as _:
            # 'Kenya' appears capitalised in English but as 'kenya' in Kikuyu
            en = ["Kenya is a beautiful country", "Peter went to Jerusalem"]
            ki = ["kenya ni iguru", "peter niakinya yerusalemu"]

        with when("extracting proper-noun anchors"):
            anchors = extract_parallel_proper_noun_anchors(en, ki)

        with then("shared names are extracted (case-normalised)"):
            assert_that("kenya" in anchors, is_(True))
            assert_that("peter" in anchors, is_(True))

    def test_extract_parallel_proper_noun_anchors_excludes_short_words(self):
        """Words shorter than min_len must not be included as anchors."""
        with given([]) as _:
            en = ["Go to Ki today"]
            ki = ["ki ni thii hari"]

        with when("extracting with default min_len=3"):
            anchors = extract_parallel_proper_noun_anchors(en, ki)

        with then("'Ki' (2 chars) is excluded"):
            assert_that("ki" in anchors, is_(False))

    def test_extract_parallel_proper_noun_anchors_ignores_non_shared_words(self):
        """Proper nouns that appear only on the English side must be excluded."""
        with given([]) as _:
            en = ["Abraham went to Egypt"]
            ki = ["niakinya atiriri"]  # Abraham / Egypt NOT present in Kikuyu

        with when("extracting anchors"):
            anchors = extract_parallel_proper_noun_anchors(en, ki)

        with then("no anchors are extracted since nothing matches"):
            assert_that(len(anchors), is_(equal_to(0)))

    def test_compute_csls_penalty_penalizes_hubs(self):
        """CSLS penalty should be higher for hub words that are close to many queries."""
        with given([]) as _:
            # Create 3 targets
            # T0 is a hub (close to everything)
            # T1, T2 are isolated
            targets = np.array([
                [1.0, 0.0],  # T0
                [0.0, 1.0],  # T1
                [-1.0, 0.0],  # T2
            ])
            # Create queries that are mostly clustered around T0
            queries = np.array([[0.9, 0.1], [0.8, 0.2], [1.0, -0.1]])

        with when("computing CSLS penalty for targets using queries as reference"):
            penalty = compute_csls_penalty(targets, queries, k=2)

        with then("the hub T0 has a much higher penalty than isolated targets"):
            assert_that(penalty[0] > penalty[1], is_(True))
            assert_that(penalty[0] > penalty[2], is_(True))

    def test_translator_applies_csls_to_mitigate_hubness(self):
        """Translator should use CSLS to reject a lexically overlapping hub in favor of a true semantic match."""
        with given([]) as _:
            mock_src_model = MagicMock()
            mock_tgt_model = MagicMock()
            mock_src_model.get_dimension.return_value = 2
            mock_tgt_model.get_dimension.return_value = 2
            W = np.eye(2)

            # Target vocab: "▁bod" (hub, vector [1,0]) and "deity" (true meaning, vector [0.8, 0.6])
            mock_tgt_model.get_words.return_value = ["▁bod", "deity"]

            def get_tgt_vector(word):
                if word == "▁bod":
                    return np.array([1.0, 0.0])
                if word == "deity":
                    return np.array([0.8, 0.6])
                return np.zeros(2)

            mock_tgt_model.get_word_vector.side_effect = get_tgt_vector

            # Source query: "ngai" (vector [0.9, 0.4])
            mock_src_model.get_words.return_value = ["ngai", "x1", "x2", "x3"]

            def get_src_vector(word):
                if word == "ngai":
                    return np.array([0.9, 0.4])
                # Provide some reference points that make "▁bod" a huge hub
                return np.array([1.0, 0.0])

            mock_src_model.get_word_vector.side_effect = get_src_vector

            translator = CrossLingualTranslator(
                src_model=mock_src_model,
                tgt_model=mock_tgt_model,
                projection_matrix=W,
                tgt_sentences=[],
                csls_k=2,
            )

        with when("translating with CSLS enabled"):
            translation = translator.translate_word_by_word("ngai")

        with then("it successfully completes without error"):
            assert_that(translation, is_(equal_to("deity")))


class TestWorkerCount(unittest.TestCase):
    def test_small_batch_uses_a_single_worker(self):
        """A batch that fits in one chunk must not spawn a model-loading worker per CPU."""
        with given([]) as _:
            sentence_count = 100
        with when([]) as _:
            workers = get_worker_count(
                sentence_count, chunksize=1000, cpu_count=4, memory_gb=64.0
            )
        with then([]) as _:
            assert_that(workers, equal_to(1))

    def test_large_batch_is_capped_by_cpu_count(self):
        """Large batches use every CPU, up to the memory cap of 12 workers."""
        with given([]) as _:
            sentence_count = 50_000
        with when([]) as _:
            workers = get_worker_count(
                sentence_count, chunksize=1000, cpu_count=32, memory_gb=64.0
            )
        with then([]) as _:
            assert_that(workers, equal_to(12))

    def test_workers_are_capped_by_memory(self):
        """Each worker loads a ~2.4 GB model, so a 15 GB machine must not get 4 workers."""
        with given([]) as _:
            sentence_count = 50_000
        with when([]) as _:
            workers = get_worker_count(
                sentence_count, chunksize=1000, cpu_count=4, memory_gb=15.0
            )
        with then([]) as _:
            assert_that(workers, equal_to(2))


class TestTotalMemory(unittest.TestCase):
    def test_returns_physical_memory_in_gigabytes(self):
        with given([]) as _:
            sysconf = {"SC_PAGE_SIZE": 4096, "SC_PHYS_PAGES": 4 * 1024**3 // 4096}
        with when([]) as _:
            with patch.object(embeddings.os, "sysconf", side_effect=sysconf.get):
                memory = get_total_memory_gb()
        with then([]) as _:
            assert_that(memory, equal_to(4.0))

    def test_returns_zero_when_memory_cannot_be_read(self):
        with given([]) as _:
            failing = MagicMock(side_effect=OSError("unavailable"))
        with when([]) as _:
            with patch.object(embeddings.os, "sysconf", failing):
                memory = get_total_memory_gb()
        with then([]) as _:
            assert_that(memory, equal_to(0.0))


class TestCslsGpuFallback(unittest.TestCase):
    def test_falls_back_to_numpy_when_the_gpu_path_fails(self):
        with given([]) as _:
            broken_torch = MagicMock()
            broken_torch.tensor.side_effect = RuntimeError("no gpu")
            embs = np.array([[1.0, 0.0], [0.0, 1.0]])
            ref = np.array([[1.0, 0.0], [1.0, 0.0]])
        with when([]) as _:
            with patch.object(embeddings, "is_cuda_available", True):
                with patch.dict(sys.modules, {"torch": broken_torch}):
                    penalty = compute_csls_penalty(embs, ref, k=1)
        with then([]) as _:
            assert_that(penalty.tolist(), equal_to([1.0, 0.0]))


def _fake_fasttext_model(words: list[str], dim: int = 4) -> MagicMock:
    """A tiny stand-in for a FastText model with deterministic word vectors."""
    rng = np.random.default_rng(0)
    vectors = {w: rng.normal(size=dim).astype(np.float32) for w in words}
    model = MagicMock()
    model.get_words.return_value = words
    model.get_word_vector.side_effect = lambda w: vectors.get(
        w, np.zeros(dim, dtype=np.float32)
    )
    return model


def _build_translator() -> CrossLingualTranslator:
    words = ["mwana", "mũthuri", "mũndũ"]
    return CrossLingualTranslator(
        src_model=_fake_fasttext_model(["child", "man", "person"]),
        tgt_model=_fake_fasttext_model(words),
        projection_matrix=np.eye(4, dtype=np.float32),
        tgt_sentences=words,
        precomputed_tgt_embeddings=np.eye(3, 4, dtype=np.float32),
        csls_k=1,
    )


class TestVocabHnswIndex(unittest.TestCase):
    def test_builds_a_unit_norm_index_over_the_target_vocabulary(self):
        with given([]) as _:
            translator = _build_translator()
        with when([]) as _:
            translator.build_vocab_hnsw_index()
        with then([]) as _:
            norms = np.linalg.norm(translator.tgt_vocab_embeddings, axis=1)
            assert_that(translator._vocab_hnsw_index.get_current_count(), equal_to(3))
            assert_that(bool(np.allclose(norms, 1.0, atol=1e-5)), is_(True))
            assert_that(len(translator.tgt_word_csls_penalty), equal_to(3))

    def test_keeps_the_brute_force_search_when_hnswlib_is_missing(self):
        with given([]) as _:
            translator = _build_translator()
        with when([]) as _:
            with patch.dict(sys.modules, {"hnswlib": None}):
                translator.build_vocab_hnsw_index()
        with then([]) as _:
            assert_that(translator._vocab_hnsw_index is None, is_(True))
            assert_that(hasattr(translator, "tgt_vocab_words"), is_(False))


class TestAlignmentGpuFallback(unittest.TestCase):
    def _rotation_data(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        theta = np.radians(10)
        c, s = np.cos(theta), np.sin(theta)
        rotation = np.array([[c, -s], [s, c]])
        source = np.random.default_rng(7).normal(size=(2, 50))
        return source, rotation @ source, rotation

    def test_alignment_falls_back_to_numpy_when_the_gpu_path_fails(self):
        with given([]) as _:
            source, target, rotation = self._rotation_data()
            broken_torch = MagicMock()
            broken_torch.tensor.side_effect = RuntimeError("no gpu")
        with when([]) as _:
            with patch.object(embeddings, "is_cuda_available", True):
                with patch.dict(sys.modules, {"torch": broken_torch}):
                    matrix = learn_alignment_matrix(source, target)
        with then([]) as _:
            np.testing.assert_array_almost_equal(matrix, rotation, decimal=5)

    def test_refinement_falls_back_to_numpy_when_the_gpu_path_fails(self):
        with given([]) as _:
            source, target, rotation = self._rotation_data()
            broken_torch = MagicMock()
            broken_torch.tensor.side_effect = RuntimeError("no gpu")
        with when([]) as _:
            with patch.object(embeddings, "is_cuda_available", True):
                with patch.dict(sys.modules, {"torch": broken_torch}):
                    matrix = iterative_procrustes(
                        source, target, rotation.copy(), n_iters=2, csls_k=2
                    )
        with then([]) as _:
            np.testing.assert_array_almost_equal(matrix, rotation, decimal=4)


class FakeSyncExecutor:
    """Runs map() in-process so the parallel embedding path is testable."""

    def __init__(self, max_workers, initializer, initargs):
        FakeSyncExecutor.max_workers = max_workers
        initializer(*initargs)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def map(self, func, items, chunksize=1):
        return [func(item) for item in items]


class TestParallelEmbeddingsAndRetrievalEdges(unittest.TestCase):
    def test_parallel_embeddings_match_serial_results(self):
        model = MagicMock()
        model.get_word_vector.side_effect = lambda w: np.full(2, float(len(w)))
        with given([]):
            with patch.object(embeddings, "ProcessPoolExecutor", FakeSyncExecutor):
                with patch.object(embeddings.fasttext, "load_model", return_value=model):
                    with when("embedding three sentences through the worker pool"):
                        result = embeddings.get_sentence_embeddings_parallel(
                            "fake.bin", ["a", "bb", "a bb"], dim=2
                        )
        with then("rows equal the serial sentence embeddings, using one worker"):
            expected = np.array([
                get_sentence_embedding(model, s, dim=2) for s in ["a", "bb", "a bb"]
            ])
            np.testing.assert_array_almost_equal(result, expected)
            assert_that(FakeSyncExecutor.max_workers, is_(equal_to(1)))

    def test_worker_model_is_loaded_once_and_used_for_embedding(self):
        model = MagicMock()
        model.get_word_vector.return_value = np.array([2.0, 4.0])
        with given([]):
            with patch.object(embeddings.fasttext, "load_model", return_value=model):
                embeddings._init_worker("fake.bin")
            with when("a worker embeds a sentence"):
                vector = embeddings._get_embedding_worker("hi", 2)
        with then("it uses the loaded model"):
            np.testing.assert_array_almost_equal(vector, [2.0, 4.0])

    def _translator(self, projection, embeddings_matrix, sentences):
        src = MagicMock()
        src.get_word_vector.return_value = np.array([1.0, 0.0])
        return CrossLingualTranslator(
            src_model=src,
            tgt_model=MagicMock(),
            projection_matrix=projection,
            tgt_sentences=sentences,
            precomputed_tgt_embeddings=embeddings_matrix,
            csls_k=1,
        )

    def test_retrieval_returns_empty_string_without_target_sentences(self):
        with given([]):
            translator = self._translator(np.eye(2), np.zeros((0, 2)), [])
        with when("translating"):
            result = translator.translate_sentence_retrieval("x")
        with then("the result is empty"):
            assert_that(result, is_(equal_to("")))

    def test_retrieval_falls_back_to_first_sentence_for_zero_projection(self):
        with given([]):
            translator = self._translator(np.zeros((2, 2)), np.eye(2), ["first", "second"])
        with when("the projected vector has no length"):
            result = translator.translate_sentence_retrieval("x")
        with then("the first target sentence is returned"):
            assert_that(result, is_(equal_to("first")))

    def test_retrieval_ignores_empty_target_embeddings(self):
        with given([]):
            tgt = np.array([[0.0, 0.0], [1.0, 0.0]])
            translator = self._translator(np.eye(2), tgt, ["blank", "match"])
        with when("translating"):
            result = translator.translate_sentence_retrieval("x")
        with then("the non-empty matching sentence wins"):
            assert_that(result, is_(equal_to("match")))
