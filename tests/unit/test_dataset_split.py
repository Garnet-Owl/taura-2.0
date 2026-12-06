"""Unit tests for building the seeded train/validation/test split and loading it."""

import csv
import re
import tempfile
import unittest
from pathlib import Path

from givenpy import given, then, when
from hamcrest import assert_that, close_to, empty, equal_to, greater_than, is_

from scripts.prepare_dataset import (
    build_external_train,
    build_splits,
    clean_text,
    detokenize,
    has_glued_words,
    is_misaligned,
    load_parallel_pairs,
    write_split_tsv,
)
from scripts.train_embeddings import load_sentences, load_train_and_val

LEADING_NUMBER = re.compile(r"^\d+\s")


def _write_csv(path: Path, rows: list[tuple[str, str]]) -> None:
    lines = ["Reference,Kikuyu,English"]
    lines += [f"1:{i},{ki},{en}" for i, (ki, en) in enumerate(rows, start=1)]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class TestLoadParallelPairs(unittest.TestCase):
    def test_reads_all_csvs_and_drops_duplicate_pairs(self):
        """Exact duplicate pairs across books must not leak between splits."""
        with given([]) as _:
            tmp = Path(tempfile.mkdtemp())
            (tmp / "sub").mkdir()
            _write_csv(tmp / "a.csv", [("ki1", "en1"), ("ki2", "en2")])
            _write_csv(tmp / "sub" / "b.csv", [("ki1", "en1"), ("ki3", "en3")])

        with when("loading every parallel CSV"):
            pairs = load_parallel_pairs(str(tmp))

        with then("each unique pair appears once, in file order"):
            assert_that(
                pairs, is_(equal_to([("ki1", "en1"), ("ki2", "en2"), ("ki3", "en3")]))
            )


class TestCleanText(unittest.TestCase):
    def test_macrons_become_tildes_in_kikuyu(self):
        """Agriculture CSVs use ī/ū where the Bible uses ĩ/ũ; both must match."""
        with given([]) as _:
            text = "Nī mīthemba īrīkū"

        with when("cleaning it"):
            cleaned = clean_text(text)

        with then("macrons are replaced by tildes"):
            assert_that(cleaned, is_(equal_to("Nĩ mĩthemba ĩrĩkũ")))

    def test_footnote_marks_are_removed(self):
        """Footnote markers (* † ‡ §) are not part of the sentence."""
        with given([]) as _:
            text = "God† made it,* and said ‘yes’.*  Done§"

        with when("cleaning it"):
            cleaned = clean_text(text)

        with then("the marks and extra spaces are gone"):
            assert_that(cleaned, is_(equal_to("God made it, and said ‘yes’. Done")))


class TestHasGluedWords(unittest.TestCase):
    def test_flags_words_run_together_by_pdf_extraction(self):
        """Sentences with spaces lost between words are unusable for training."""
        with given([]) as _:
            glued = "Mũraikaũcioagĩcookaakĩmwĩraatĩrĩ, “Wĩhumbenguociakunawĩkĩreiraatũ.”"
            capital_glue = "Nĩ wega. NakePeteroagĩĩka o ũguo."
            normal = "Nĩ mĩthemba ĩrĩkũ ya CaSO4 ĩhandagũo ũguo-inĩ?"

        with when("checking each sentence"):
            results = [has_glued_words(t) for t in (glued, capital_glue, normal)]

        with then("only the run-together sentences are flagged"):
            assert_that(results, is_(equal_to([True, True, False])))


class TestBuildSplits(unittest.TestCase):
    def test_writes_disjoint_80_10_10_split(self):
        """The split covers every pair once with roughly 80/10/10 proportions."""
        with given([]) as _:
            tmp = Path(tempfile.mkdtemp())
            rows = [(f"ki{i}", f"en{i}") for i in range(2000)]
            _write_csv(tmp / "book.csv", rows)
            splits_dir = tmp / "splits"

        with when("building the splits"):
            build_splits(str(tmp), str(splits_dir), seed=42)
            train_ki, _, val_ki, _ = load_train_and_val(
                str(splits_dir / "train.tsv"), str(splits_dir / "val.tsv")
            )
            test_ki, _ = load_sentences(str(splits_dir / "test.tsv"))

        with then("every pair lands once and no sentence is shared between splits"):
            assert_that(len(train_ki) + len(val_ki) + len(test_ki), is_(2000))
            assert_that(len(train_ki), is_(close_to(1600, 60)))
            assert_that(len(val_ki), is_(close_to(200, 40)))
            assert_that(len(test_ki), is_(close_to(200, 40)))
            assert_that(set(train_ki) & set(val_ki), is_(empty()))
            assert_that(set(train_ki) & set(test_ki), is_(empty()))
            assert_that(set(val_ki) & set(test_ki), is_(empty()))

    def test_adding_a_book_keeps_existing_pairs_in_place(self):
        """A new book only adds pairs; no existing pair changes split."""
        with given([]) as _:
            tmp = Path(tempfile.mkdtemp())
            _write_csv(tmp / "a.csv", [(f"ki{i}", f"en{i}") for i in range(300)])
            build_splits(str(tmp), str(tmp / "before"), seed=42)
            _write_csv(tmp / "b.csv", [(f"new{i}", f"neu{i}") for i in range(300)])

        with when("rebuilding the splits with the new book"):
            build_splits(str(tmp), str(tmp / "after"), seed=42)

        with then("each old split is contained in the new one"):
            for name in ["train", "val", "test"]:
                before, _ = load_sentences(str(tmp / "before" / f"{name}.tsv"))
                after, _ = load_sentences(str(tmp / "after" / f"{name}.tsv"))
                assert_that(set(before) - set(after), is_(empty()))
                assert_that(len(after), is_(greater_than(len(before))))

    def test_split_is_reproducible_with_seed(self):
        """Rebuilding with the same seed gives an identical validation file."""
        with given([]) as _:
            tmp = Path(tempfile.mkdtemp())
            _write_csv(tmp / "book.csv", [(f"ki{i}", f"en{i}") for i in range(50)])

        with when("building the splits twice"):
            build_splits(str(tmp), str(tmp / "s1"), seed=42)
            build_splits(str(tmp), str(tmp / "s2"), seed=42)

        with then("the validation files are identical"):
            first = (tmp / "s1" / "val.tsv").read_text(encoding="utf-8")
            second = (tmp / "s2" / "val.tsv").read_text(encoding="utf-8")
            assert_that(first, is_(equal_to(second)))


class TestLoadSentencesQuotes(unittest.TestCase):
    def test_sentences_starting_with_quotes_are_kept_whole(self):
        """Quote marks are text in the split TSVs, not CSV field delimiters."""
        with given([]) as _:
            tmp = Path(tempfile.mkdtemp())
            tsv = tmp / "val.tsv"
            tsv.write_text(
                'kikuyu\tenglish\n"Ũkĩrĩ, mũtumia\t"Woman, rise\nki2\ten2\n',
                encoding="utf-8",
            )

        with when("loading the TSV"):
            ki, en = load_sentences(str(tsv))

        with then("both rows load with the quote mark intact"):
            assert_that(ki, is_(equal_to(['"Ũkĩrĩ, mũtumia', "ki2"])))
            assert_that(en, is_(equal_to(['"Woman, rise', "en2"])))


class TestCorpusHasNoLeadingVerseNumbers(unittest.TestCase):
    def test_no_aligned_pair_starts_with_a_verse_number(self):
        """A leading '20 ' means the extractor left a verse number in the text."""
        with given([]) as _:
            csv_paths = sorted(Path("data/parallel").glob("*_aligned.csv"))

        with when("scanning every aligned CSV"):
            offenders = _pairs_with_leading_number(csv_paths)

        with then("no pair starts with a verse number"):
            assert_that(offenders, is_(empty()))


def _pairs_with_leading_number(csv_paths: list[Path]) -> list[str]:
    offenders = []
    for path in csv_paths:
        with open(path, encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                if LEADING_NUMBER.match(row["Kikuyu"]) or LEADING_NUMBER.match(
                    row["English"]
                ):
                    offenders.append(f"{path.name} {row['Reference']}")
    return offenders


class TestWriteSplitTsv(unittest.TestCase):
    def test_tabs_and_newlines_inside_sentences_are_flattened(self):
        with given([]) as _:
            pairs = [("Ũhoro\tmwega", "good\nnews  today")]
            path = Path(tempfile.mkdtemp()) / "nested" / "out.tsv"

        with when("the split file is written"):
            write_split_tsv(pairs, str(path))
            lines = path.read_text(encoding="utf-8").splitlines()

        with then("it has a header and one two-column row with single spaces"):
            assert_that(
                lines, equal_to(["kikuyu\tenglish", "Ũhoro mwega\tgood news today"])
            )


class TestBuildExternalTrain(unittest.TestCase):
    def test_external_pairs_never_overlap_validation_or_test(self):
        """External data is train-only: pairs seen in val/test on either side are dropped."""
        with given([]) as _:
            tmp = Path(tempfile.mkdtemp())
            ext = tmp / "external"
            ext.mkdir()
            (ext / "src.csv").write_text(
                "English,Kikuyu\nhello,ki-a\nbye,ki-b\nfresh,ki-held\nheld out,ki-new\n"
                "hello,ki-a\n",
                encoding="utf-8",
            )
            splits = tmp / "splits"
            write_split_tsv([("ki-x", "x")], str(splits / "train.tsv"))
            write_split_tsv([("ki-held", "other")], str(splits / "val.tsv"))
            write_split_tsv([("ki-t", "held out")], str(splits / "test.tsv"))

        with when("building the external train file"):
            count = build_external_train(str(ext), str(splits))

        with then("only unseen, unique pairs are kept"):
            lines = (splits / "train_external.tsv").read_text(encoding="utf-8").splitlines()
            assert_that(count, is_(equal_to(2)))
            assert_that(
                lines,
                is_(equal_to(["kikuyu\tenglish", "ki-a\thello", "ki-b\tbye"])),
            )

    def test_excluded_source_is_left_out(self):
        """An ablation can skip one external source by file name."""
        with given([]) as _:
            tmp = Path(tempfile.mkdtemp())
            ext = tmp / "external"
            ext.mkdir()
            (ext / "keep.csv").write_text("English,Kikuyu\nhello,ki-a\n", encoding="utf-8")
            (ext / "noisy.csv").write_text("English,Kikuyu\nbye,ki-b\n", encoding="utf-8")
            splits = tmp / "splits"
            write_split_tsv([("ki-x", "x")], str(splits / "train.tsv"))
            write_split_tsv([("ki-y", "y")], str(splits / "val.tsv"))
            write_split_tsv([("ki-z", "z")], str(splits / "test.tsv"))

        with when("building the external train file without the noisy source"):
            count = build_external_train(str(ext), str(splits), exclude=("noisy",))

        with then("only the other source is kept"):
            lines = (splits / "train_external.tsv").read_text(encoding="utf-8").splitlines()
            assert_that(count, is_(equal_to(1)))
            assert_that(lines, is_(equal_to(["kikuyu\tenglish", "ki-a\thello"])))


class TestDetokenize(unittest.TestCase):
    def test_tokenised_punctuation_is_rejoined(self):
        """OPUS-style spaced punctuation becomes ordinary running text."""
        with given([]) as _:
            text = "Eliashib 's son said , \" We do n't know ( Neh . 6 : 17 ) \" !"

        with when("it is detokenised"):
            result = detokenize(text)

        with then("punctuation, apostrophes and quotes touch their words"):
            assert_that(
                result, equal_to("Eliashib's son said, \"We don't know (Neh. 6: 17)\"!")
            )

    def test_plain_text_is_unchanged(self):
        """Text that is already normal is left alone."""
        with given([]) as _:
            text = 'Nĩ ndĩrona mũndũ, na akĩnjĩra: "Ĩ!"'

        with when("it is detokenised"):
            result = detokenize(text)

        with then("nothing changes"):
            assert_that(result, equal_to(text))


class TestHyphenAndAlignment(unittest.TestCase):
    def test_spaced_hyphens_between_words_are_joined(self):
        """ "house - to - house" becomes "house-to-house"; number ranges stay spaced."""
        with given([]) as _:
            text = "house - to - house work, verses 17 - 19 and Ũmũthĩ - inĩ"

        with when("it is detokenised"):
            result = detokenize(text)

        with then("only letter-hyphen-letter gaps close"):
            assert_that(
                result, equal_to("house-to-house work, verses 17 - 19 and Ũmũthĩ-inĩ")
            )

    def test_length_mismatched_pairs_are_flagged(self):
        """Pairs whose word counts differ wildly are treated as misaligned."""
        with given([]) as _:
            good = ("Nĩ ndĩrona mũndũ ũcio", "I see that person")
            short_ki = ("Kwoguo ngĩrega", "So I turned down that offer and left")
            short_en = ("Nake Jehova akamanyita guoko kwao kwa ũrĩo", "I help")

        with when("each pair is checked"):
            results = [is_misaligned(*p) for p in (good, short_ki, short_en)]

        with then("only the lopsided ones are flagged"):
            assert_that(results, equal_to([False, True, True]))
