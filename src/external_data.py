"""
LinkShield AI — External Dataset (Phase 2)
===========================================

Person 1 deliverable. Prepares a second, independent public dataset whose
legitimate URLs look like real browsing traffic (deep links with paths and
query strings), so Phase 2 can test whether the models generalise beyond
PhiUSIIL, where every legitimate URL is a bare ``https://www.<host>`` page.

Dataset
-------
Hannousse, A. & Yahiouche, S. (2021). *Web page phishing detection*
[Dataset]. Mendeley Data, V3. https://doi.org/10.17632/c2gw7fy2j4.3
Licence: CC BY 4.0. Retrieved from the Hugging Face mirror
``pirocheto/phishing-url`` (files ``data/train.parquet`` and
``data/test.parquet``). Only the ``url`` and ``status`` columns are used;
the 87 precomputed features (some need page content or external lookups)
are ignored, exactly as with PhiUSIIL in Phase 1.

Rules applied (same as Phase 1)
-------------------------------
1. ``status`` "phishing" -> ``is_phishing = 1``, "legitimate" -> 0.
2. Person 2's ``run_cleaning_pipeline`` (validation, whitespace,
   normalized de-duplication, conflicting-label quarantine).
3. Any URL whose normalized form also occurs anywhere in PhiUSIIL is
   removed, so no external URL was ever seen in Phase 1 training or test.
4. Stratified 80/20 split with seed 42 — the 80% may be added to training
   in Phase 2, the 20% is a held-out test set used once.

URLs are inert text: nothing here opens, resolves or requests them.

Run from the project root::

    python -m src.external_data

Author: Person 1 (Omar Abdelaziz)
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd  # noqa: E402
from sklearn.model_selection import train_test_split  # noqa: E402

from src.data_cleaning import normalize_url, run_cleaning_pipeline  # noqa: E402

RANDOM_STATE = 42
TEST_SIZE = 0.20

HF_BASE = "https://huggingface.co/datasets/pirocheto/phishing-url/resolve/main/data/"
RAW_DIR = Path("data/external/raw")
RAW_FILES = {"train": "hy2021_train.parquet", "test": "hy2021_test.parquet"}
OUT_DIR = Path("data/external")
PHIUSIIL_CLEAN = Path("data/processed/cleaned_urls.csv")
SUMMARY_JSON = Path("reports/external_data_summary.json")

LABEL_MAP = {"phishing": 1, "legitimate": 0}

CITATION = (
    "Hannousse, A. & Yahiouche, S. (2021). Web page phishing detection "
    "[Dataset]. Mendeley Data, V3. https://doi.org/10.17632/c2gw7fy2j4.3"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def download_raw(project_root: Path = PROJECT_ROOT) -> Dict[str, Path]:
    """Download the two parquet files if they are not on disk yet."""
    import urllib.request

    paths = {}
    raw_dir = project_root / RAW_DIR
    raw_dir.mkdir(parents=True, exist_ok=True)
    for split, name in RAW_FILES.items():
        target = raw_dir / name
        if not target.exists():
            urllib.request.urlretrieve(HF_BASE + f"{split}.parquet", target)
        paths[split] = target
    return paths


def load_raw(project_root: Path = PROJECT_ROOT) -> pd.DataFrame:
    """Load both raw files, keep ``url`` and ``status`` only, map the label."""
    paths = download_raw(project_root)
    frames = [pd.read_parquet(p, columns=["url", "status"]) for p in paths.values()]
    raw = pd.concat(frames, ignore_index=True)
    unknown = set(raw["status"].unique()) - set(LABEL_MAP)
    if unknown:
        raise ValueError(f"Unexpected status values: {sorted(unknown)}")
    return pd.DataFrame({
        "url": raw["url"].astype(str),
        "is_phishing": raw["status"].map(LABEL_MAP).astype(int),
    })


def remove_phiusiil_overlap(
    df: pd.DataFrame, phiusiil_urls: pd.Series
) -> Tuple[pd.DataFrame, int]:
    """Drop external rows whose normalized URL also occurs in PhiUSIIL."""
    seen = set(phiusiil_urls.map(normalize_url))
    mask = df["url"].map(normalize_url).isin(seen)
    return df[~mask].reset_index(drop=True), int(mask.sum())


def _shares(urls: pd.Series) -> Dict[str, float]:
    """Share of URLs with https, www. and a path — the PhiUSIIL shortcut."""
    from src.url_features import _safe_parse

    parsed = urls.map(lambda u: _safe_parse(u)[0])
    return {
        "https": float(urls.str.lower().str.startswith("https://").mean()),
        "www": float(parsed.map(lambda p: (p.hostname or "").startswith("www.")).mean()),
        "path_beyond_slash": float(parsed.map(lambda p: len(p.path or "") > 1).mean()),
        "mean_length": float(urls.str.len().mean()),
    }


def prepare_external(project_root: Path = PROJECT_ROOT, verbose: bool = True) -> Dict[str, Any]:
    """Clean, de-overlap and split the external dataset; save CSVs and a summary."""
    log = print if verbose else (lambda *a, **k: None)

    raw = load_raw(project_root)
    log(f"Raw external rows: {len(raw):,}")

    clean, quarantined, report = run_cleaning_pipeline(raw)
    log(f"After cleaning: {len(clean):,} (quarantined {len(quarantined)})")

    phiusiil = pd.read_csv(project_root / PHIUSIIL_CLEAN)
    clean, overlap = remove_phiusiil_overlap(clean, phiusiil["url"])
    log(f"Removed {overlap} URLs that also occur in PhiUSIIL -> {len(clean):,}")

    train, test = train_test_split(
        clean, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=clean["is_phishing"]
    )
    train, test = train.reset_index(drop=True), test.reset_index(drop=True)

    out = project_root / OUT_DIR
    out.mkdir(parents=True, exist_ok=True)
    clean.to_csv(out / "cleaned_urls.csv", index=False)
    train.to_csv(out / "train.csv", index=False)
    test.to_csv(out / "test.csv", index=False)

    legit_ext = clean.loc[clean["is_phishing"] == 0, "url"]
    phish_ext = clean.loc[clean["is_phishing"] == 1, "url"]
    legit_phi = phiusiil.loc[phiusiil["is_phishing"] == 0, "url"]
    phish_phi = phiusiil.loc[phiusiil["is_phishing"] == 1, "url"]

    summary = {
        "dataset": "Web page phishing detection (Hannousse & Yahiouche, 2021)",
        "citation": CITATION,
        "licence": "CC BY 4.0",
        "source": "Hugging Face mirror pirocheto/phishing-url (data/train.parquet, data/test.parquet)",
        "raw_sha256": {n: _sha256(project_root / RAW_DIR / n) for n in RAW_FILES.values()},
        "columns_used": ["url", "status"],
        "label_mapping": {"phishing": 1, "legitimate": 0},
        "raw_rows": int(len(raw)),
        "raw_class_counts": {"legitimate_0": int((raw.is_phishing == 0).sum()),
                             "phishing_1": int((raw.is_phishing == 1).sum())},
        "cleaning": {
            "duplicates_removed": int(report["stages"]["duplicate_handling"]["same_label_dups_removed"]),
            "quarantined_conflicting": int(len(quarantined)),
            "removed_overlap_with_phiusiil": overlap,
        },
        "final_rows": int(len(clean)),
        "split": {"method": "stratified 80/20", "seed": RANDOM_STATE,
                  "train_rows": int(len(train)), "test_rows": int(len(test)),
                  "train_phishing_share": float(train.is_phishing.mean()),
                  "test_phishing_share": float(test.is_phishing.mean())},
        "url_shape_comparison": {
            "external_legitimate": _shares(legit_ext),
            "external_phishing": _shares(phish_ext),
            "phiusiil_legitimate": _shares(legit_phi),
            "phiusiil_phishing": _shares(phish_phi),
        },
    }
    (project_root / SUMMARY_JSON).write_text(json.dumps(summary, indent=2), encoding="utf-8")
    log(f"Train {len(train):,} / test {len(test):,}; summary -> {SUMMARY_JSON.as_posix()}")
    return summary


def load_external_split(project_root: Path = PROJECT_ROOT) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Load the prepared external train/test split, preparing it if missing."""
    out = project_root / OUT_DIR
    if not (out / "test.csv").exists():
        prepare_external(project_root, verbose=False)
    return pd.read_csv(out / "train.csv"), pd.read_csv(out / "test.csv")


if __name__ == "__main__":
    prepare_external()
