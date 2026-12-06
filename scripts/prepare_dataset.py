"""Builds the seeded 80/10/10 train/validation/test split from every parallel CSV.

Preprocessing steps:
1. Read every *.csv under the parallel data directory (Bible books and agriculture).
2. Clean both sides: turn macrons (ī/ū) into the tildes (ĩ/ũ) the Bible text uses,
   remove footnote marks (* † ‡ §) and collapse repeated whitespace.
3. Drop rows where either side is empty or the Kikuyu has words run together by
   PDF extraction (under 1% of pairs), and drop exact duplicate (Kikuyu, English)
   pairs so the same pair cannot land in both train and validation/test.
4. Assign each pair to train (80%), validation (10%) or test (10%) from a SHA-256
   hash of the seed (42) and the pair's text. The assignment is stable: adding a
   book never moves an existing pair to another split. Proportions are approximate.
5. Write each split as a TSV with a "kikuyu\\tenglish" header to data/splits/.

Train only on train.tsv, tune and compare on val.tsv, and keep test.tsv for final
comparisons. Rebuild the split after adding a book: uv run python -m scripts.prepare_dataset
"""

import argparse
import os
import re
from collections.abc import Iterable
from pathlib import Path

import pandas as pd

from app.api.split import split_by_hash
from app.shared import config
from app.shared.logger import setup_logger
from scripts.evaluate import load_all_parallel_csvs

logger = setup_logger(__name__)

SPLIT_SEED = 42

_MACRON_TO_TILDE = str.maketrans("īūĪŪ", "ĩũĨŨ")
_FOOTNOTE_MARKS = re.compile(r"[*†‡§]")
_GLUE_CAPITAL = re.compile(r"[a-zĩũ][A-ZĨŨ][a-zĩũ]")
_MAX_WORD_LENGTH = 24


def has_glued_words(text: str) -> bool:
    """True when PDF extraction ran words together (very long words or inner capitals)."""
    longest = max((len(w) for w in re.split(r"[\s-]+", text)), default=0)
    return longest > _MAX_WORD_LENGTH or bool(_GLUE_CAPITAL.search(text))


def clean_text(text: str) -> str:
    """Normalises one sentence: tildes instead of macrons, no footnote marks."""
    text = _FOOTNOTE_MARKS.sub("", text.translate(_MACRON_TO_TILDE))
    return " ".join(text.split())


_SPACE_BEFORE = re.compile(r"\s+([,.;:!?)\]%])")
_SPACE_AFTER = re.compile(r"([(\[])\s+")
_CONTRACTION = re.compile(r"\s+('(?:s|ll|re|ve|d|m)\b|n't\b)")
_SPACED_DQUOTE = re.compile(r'"\s+([^"]*?)\s+"')
_SPACED_SQUOTE = re.compile(r"^'\s+(.*?)\s+'$")


_WORD_HYPHEN = re.compile(r"(?<=[^\W\d_]) - (?=[^\W\d_])")
MIN_LENGTH_RATIO = 0.4
MAX_LENGTH_RATIO = 3.0


def is_misaligned(kikuyu: str, english: str) -> bool:
    """True when the Kikuyu/English word counts differ too much to be a translation."""
    ratio = max(len(kikuyu.split()), 1) / max(len(english.split()), 1)
    return not MIN_LENGTH_RATIO <= ratio <= MAX_LENGTH_RATIO


def detokenize(text: str) -> str:
    """Rejoins OPUS-style tokenised text ("word , word 's") into normal spacing.

    The Bible books use ordinary punctuation, so third-party text must too or the
    model learns to emit spaced punctuation. Already normal text is unchanged.
    """
    text = _SPACED_DQUOTE.sub(r'"\1"', text)
    text = _SPACED_SQUOTE.sub(r"'\1'", text)
    text = _CONTRACTION.sub(r"\1", text)
    text = _WORD_HYPHEN.sub("-", text)
    return _SPACE_AFTER.sub(r"\1", _SPACE_BEFORE.sub(r"\1", text))


def load_parallel_pairs(parallel_dir: str) -> list[tuple[str, str]]:
    """Loads all (kikuyu, english) pairs, dropping exact duplicates in file order."""
    ki_list, en_list = load_all_parallel_csvs(parallel_dir)
    cleaned = (
        (clean_text(ki), clean_text(en)) for ki, en in zip(ki_list, en_list, strict=True)
    )
    pairs = list(
        dict.fromkeys(p for p in cleaned if p[0] and p[1] and not has_glued_words(p[0]))
    )
    logger.info("Kept %d unique pairs of %d loaded", len(pairs), len(ki_list))
    return pairs


def write_split_tsv(pairs: list[tuple[str, str]], file_path: str) -> None:
    """Writes pairs to a TSV file, flattening tabs and newlines inside sentences."""
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, "w", encoding="utf-8") as f:
        f.write("kikuyu\tenglish\n")
        for ki, en in pairs:
            ki_clean = " ".join(ki.split())
            en_clean = " ".join(en.split())
            f.write(f"{ki_clean}\t{en_clean}\n")
    logger.info("Saved %d pairs to %s", len(pairs), file_path)


def build_splits(parallel_dir: str, splits_dir: str, seed: int = SPLIT_SEED) -> None:
    """Splits all parallel pairs about 80/10/10 by seeded hash and writes the TSVs."""
    pairs = load_parallel_pairs(parallel_dir)
    train, val, test = split_by_hash(
        pairs, train_ratio=0.8, val_ratio=0.1, test_ratio=0.1, seed=seed
    )
    for name, split_pairs in [("train", train), ("val", val), ("test", test)]:
        write_split_tsv(split_pairs, os.path.join(splits_dir, f"{name}.tsv"))


def _read_split_pairs(splits_dir: str, name: str) -> list[tuple[str, str]]:
    df = pd.read_csv(
        os.path.join(splits_dir, f"{name}.tsv"), sep="\t", dtype=str, quoting=3
    ).fillna("")
    return list(zip(df["kikuyu"], df["english"], strict=True))


def build_external_train(
    external_dir: str, splits_dir: str, exclude: Iterable[str] = ()
) -> int:
    """Writes train_external.tsv: external pairs not seen in val/test or train.

    External data (git-ignored, see scripts.fetch_external_data) is train-only.
    Any pair whose Kikuyu or English side appears in val/test is dropped so the
    held-out scores stay clean. Sources named in `exclude` (file stems,
    for ablations) are skipped. Returns the number of pairs written.
    """
    held_ki, held_en = set(), set()
    for name in ("val", "test"):
        for ki, en in _read_split_pairs(splits_dir, name):
            held_ki.add(ki)
            held_en.add(en)
    seen = set(_read_split_pairs(splits_dir, "train"))
    kept: list[tuple[str, str]] = []
    skipped = set(exclude)
    for path in sorted(Path(external_dir).glob("*.csv")):
        if path.stem in skipped:
            continue
        for en, ki in pd.read_csv(path, dtype=str).fillna("").itertuples(index=False):
            ki, en = detokenize(clean_text(ki)), detokenize(clean_text(en))
            pair = (ki, en)
            if (
                ki
                and en
                and not is_misaligned(ki, en)
                and ki not in held_ki
                and en not in held_en
                and pair not in seen
            ):
                seen.add(pair)
                kept.append(pair)
    write_split_tsv(kept, os.path.join(splits_dir, "train_external.tsv"))
    return len(kept)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--exclude-source",
        action="append",
        default=[],
        help="External source (file stem in data/external) to leave out; repeatable",
    )
    args = parser.parse_args()
    build_splits(config.PARALLEL_DATA_DIR, config.SPLITS_DIR)
    if Path(config.EXTERNAL_DATA_DIR).is_dir():
        build_external_train(
            config.EXTERNAL_DATA_DIR, config.SPLITS_DIR, exclude=args.exclude_source
        )


if __name__ == "__main__":
    main()
