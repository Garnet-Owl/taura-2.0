"""Downloads public Kikuyu-English datasets into data/external/ for training.

The text is NOT stored in git and is never redistributed by this project: each
source stays at its original link (see EXTERNAL_SOURCES) and is fetched on demand.
Output: data/external/<name>.csv with columns English,Kikuyu, cleaned and with
pairs already in data/parallel removed. Use it as train-only data, never for
validation or test.

Run: uv run python -m scripts.fetch_external_data
"""

import re
from pathlib import Path

import pandas as pd

from app.shared.logger import setup_logger

logger = setup_logger(__name__)

HUB = "https://huggingface.co/datasets"
EXTERNAL_SOURCES: dict[str, dict[str, str]] = {
    "mt560": {
        "url": f"{HUB}/michsethowusu/english-gikuyu_sentence-pairs_mt560/resolve/main/data/train-00000-of-00001.parquet",
        "english": "eng",
        "kikuyu": "kik",
        "note": "OPUS MT560, publication text; owner-approved use, not redistributed",
    },
    "njeri": {
        "url": f"{HUB}/NjeriKahoro/kikuyu-english-multilingual-text/resolve/main/data/train-00000-of-00001.parquet",
        "english": "english",
        "kikuyu": "kikuyu",
        "note": "No licence stated; owner-approved use, not redistributed",
    },
}
PARALLEL_DIR = Path("data/parallel")
EXTERNAL_DIR = Path("data/external")


def normalise(text: str) -> str:
    """Lowercases and strips punctuation so near-identical sentences match."""
    return re.sub(r"\W+", " ", str(text).lower()).strip()


def clean_pairs(df: pd.DataFrame) -> pd.DataFrame:
    """Strips whitespace, drops empty rows and exact duplicates."""
    out = df[["English", "Kikuyu"]].dropna().astype(str)
    out = out.apply(lambda col: col.str.strip())
    out = out[(out["English"] != "") & (out["Kikuyu"] != "")]
    return out.drop_duplicates().reset_index(drop=True)


def drop_known_pairs(df: pd.DataFrame, known_kikuyu: set[str]) -> pd.DataFrame:
    """Removes rows whose normalised Kikuyu side is already in the corpus."""
    keep = ~df["Kikuyu"].map(normalise).isin(known_kikuyu)
    return df[keep].reset_index(drop=True)


def load_known_kikuyu(parallel_dir: Path = PARALLEL_DIR) -> set[str]:
    """Normalised Kikuyu sentences from every CSV under data/parallel."""
    known: set[str] = set()
    for path in parallel_dir.rglob("*.csv"):
        known.update(normalise(k) for k in pd.read_csv(path)["Kikuyu"].dropna())
    return known


def fetch_source(name: str, spec: dict[str, str], known: set[str]) -> int:
    """Downloads one source and writes its cleaned CSV; returns the pair count."""
    raw = pd.read_parquet(spec["url"])
    df = raw.rename(columns={spec["english"]: "English", spec["kikuyu"]: "Kikuyu"})
    df = drop_known_pairs(clean_pairs(df), known)
    EXTERNAL_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(EXTERNAL_DIR / f"{name}.csv", index=False, encoding="utf-8")
    logger.info(f"{name}: {len(df)} new pairs ({spec['note']})")
    return len(df)


def main() -> None:
    known = load_known_kikuyu()
    for name, spec in EXTERNAL_SOURCES.items():
        fetch_source(name, spec, known)


if __name__ == "__main__":
    main()
