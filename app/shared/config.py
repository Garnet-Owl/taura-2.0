"""Reads config.yaml from the project root and exposes typed settings."""

import os
from pathlib import Path

import yaml

_ROOT = Path(__file__).resolve().parent.parent.parent
_CONFIG_PATH = _ROOT / "config.yaml"


def _load() -> dict:
    with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _abs(rel: str) -> str:
    """Resolve a path relative to the project root."""
    p = Path(rel)
    return str(p if p.is_absolute() else _ROOT / p)


# Expose root for consumers that need it
BASE_DIR: str = str(_ROOT)
DATA_DIR: str = str(_ROOT / "data")

_cfg = _load()
_paths = _cfg["paths"]
_train = _cfg["training"]
_ds = _cfg.get("datasets", {})

# ── Directories & files ───────────────────────────────────────────────────
PARALLEL_DATA_DIR: str = _abs(_paths["parallel_data_dir"])
SPLITS_DIR: str = _abs(_paths["splits_dir"])
MODELS_DIR: str = _abs(_paths["models_dir"])
NEURAL_MODEL_DIR: str = _abs(_paths["neural_model_dir"])
FASTTEXT_DEPLOY_DIR: str = _abs(_paths["fasttext_deploy_dir"])
MONOLINGUAL_DIR: str = _abs(_paths["monolingual_dir"])
EXTERNAL_DATA_DIR: str = str(_ROOT / "data" / "external")
SEED_DICTIONARY_PATH: str = _abs(_paths["seed_dictionary"])
FEEDBACK_FILE_PATH: str = _abs(_paths["feedback_file"])

TRAIN_KI_TXT: str = str(Path(MONOLINGUAL_DIR) / "train.kikuyu")
TRAIN_EN_TXT: str = str(Path(MONOLINGUAL_DIR) / "train.english")

TRAIN_TSV_PATH: str = str(Path(SPLITS_DIR) / "train.tsv")
VAL_TSV_PATH: str = str(Path(SPLITS_DIR) / "val.tsv")
TEST_TSV_PATH: str = str(Path(SPLITS_DIR) / "test.tsv")

# ── Training hyperparameters ──────────────────────────────────────────────
EMBEDDING_DIM: int = int(_train["embedding_dim"])
FASTTEXT_MODEL_TYPE: str = str(_train["fasttext_model_type"])
FASTTEXT_EPOCH: int = int(_train["fasttext_epoch"])
FASTTEXT_LR: float = float(_train["fasttext_lr"])
FASTTEXT_WS: int = int(_train["fasttext_ws"])
FASTTEXT_MIN_COUNT: int = int(_train["fasttext_min_count"])
ALIGNMENT_REFINEMENT_ITERS: int = int(_train["alignment_refinement_iters"])
FASTTEXT_MINN: int = int(_train.get("fasttext_minn", 3))
FASTTEXT_MAXN: int = int(_train.get("fasttext_maxn", 6))

# ── HuggingFace repos ─────────────────────────────────────────────────────
REPO_CGIAR: str = str(_ds.get("repo_cgiar", "CGIAR/KikuyuEnglish_translation"))
REPO_MICH: str = str(_ds.get("repo_mich", "michsethowusu/english-kikuyu_sentence-pairs"))

_models_cfg = _cfg.get("models", {})
HF_MODEL_REPO: str = str(
    _models_cfg.get("hf_repo", "Garnet-Owl/taura-marian-kikuyu-english")
)

# ── Deployed (served) FastText model paths — always the single copy synced
# from HF_MODEL_REPO by app.shared.model_sync; never a run_* training dir ──
DEPLOYED_KI_MODEL_PATH: str = os.path.join(FASTTEXT_DEPLOY_DIR, "ki.bin")
DEPLOYED_EN_MODEL_PATH: str = os.path.join(FASTTEXT_DEPLOY_DIR, "en.bin")
DEPLOYED_PROJ_KI_EN_PATH: str = os.path.join(FASTTEXT_DEPLOY_DIR, "proj_ki_en.npy")
DEPLOYED_PROJ_EN_KI_PATH: str = os.path.join(FASTTEXT_DEPLOY_DIR, "proj_en_ki.npy")
DEPLOYED_TGT_EMBS_KI_PATH: str = os.path.join(FASTTEXT_DEPLOY_DIR, "tgt_embs_ki.npy")
DEPLOYED_TGT_EMBS_EN_PATH: str = os.path.join(FASTTEXT_DEPLOY_DIR, "tgt_embs_en.npy")
DEPLOYED_METRICS_JSON_PATH: str = os.path.join(
    FASTTEXT_DEPLOY_DIR, "evaluation_metrics.json"
)


# ── Latest run helpers (derived at import time, mutable by scripts) ───────
_REQUIRED_RUN_FILES = ("en.bin", "ki.bin", "proj_ki_en.npy", "proj_en_ki.npy")


def _is_complete_run(run_dir: str) -> bool:
    return all(os.path.isfile(os.path.join(run_dir, f)) for f in _REQUIRED_RUN_FILES)


def get_latest_run_dir() -> str:
    if not os.path.exists(MODELS_DIR):
        return MODELS_DIR
    runs = [
        d
        for d in os.listdir(MODELS_DIR)
        if d.startswith("run_") and os.path.isdir(os.path.join(MODELS_DIR, d))
    ]
    complete_runs = [d for d in runs if _is_complete_run(os.path.join(MODELS_DIR, d))]
    candidates = complete_runs or runs
    if not candidates:
        return MODELS_DIR
    candidates.sort(
        key=lambda d: os.path.getmtime(os.path.join(MODELS_DIR, d)), reverse=True
    )
    return os.path.join(MODELS_DIR, candidates[0])


LATEST_RUN_DIR: str = get_latest_run_dir()

KI_MODEL_PATH: str = os.path.join(LATEST_RUN_DIR, "ki.bin")
EN_MODEL_PATH: str = os.path.join(LATEST_RUN_DIR, "en.bin")
PROJ_KI_EN_PATH: str = os.path.join(LATEST_RUN_DIR, "proj_ki_en.npy")
PROJ_EN_KI_PATH: str = os.path.join(LATEST_RUN_DIR, "proj_en_ki.npy")
TGT_EMBS_KI_PATH: str = os.path.join(LATEST_RUN_DIR, "tgt_embs_ki.npy")
TGT_EMBS_EN_PATH: str = os.path.join(LATEST_RUN_DIR, "tgt_embs_en.npy")
METRICS_JSON_PATH: str = os.path.join(LATEST_RUN_DIR, "evaluation_metrics.json")
SP_MODEL_PATH: str = os.path.join(LATEST_RUN_DIR, "sentencepiece.model")
