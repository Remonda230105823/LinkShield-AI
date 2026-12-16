"""
LinkShield AI — Drift Test (Phase 2)
====================================

Person 1 deliverable. Answers one question: **does a model trained only on
PhiUSIIL still work on URLs that look like real traffic?**

For each of Person 3's three algorithms (with the hyperparameters Person 3
tuned), a copy is trained on PhiUSIIL training data only and scored on:

* the PhiUSIIL test set (same distribution as training), and
* the external test set (Hannousse & Yahiouche, 2021 — a shifted
  distribution: 61% of its legitimate URLs have a path, against 0% in
  PhiUSIIL).

The drop between the two is the drift. The same algorithms trained by
Person 3 on PhiUSIIL **plus** the external training split are shown next to
them, so the table also measures how much of the gap realistic training
data closes. Every model is compared at the same 0.50 threshold so that the
comparison is like for like; the business-cost threshold is Person 3's.

Run from the project root, after ``python -m src.train_models``::

    python -m src.drift

Author: Person 1 (Omar Abdelaziz)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import joblib  # noqa: E402
import matplotlib  # noqa: E402
import numpy as np  # noqa: E402

from src.train_models import (  # noqa: E402
    OUT_DIR,
    PHASE1_MODEL,
    build_model_specs,
    extract_features,
    load_all_splits,
    metrics_at,
    model_pipeline,
)

DRIFT_JSON = OUT_DIR / "drift_results.json"
DRIFT_PNG = OUT_DIR / "drift_f1.png"


def run_drift(project_root: Path = PROJECT_ROOT, verbose: bool = True) -> Dict[str, Any]:
    log = print if verbose else (lambda *a, **k: None)
    results_path = project_root / OUT_DIR / "model_results.json"
    if not results_path.exists():
        raise FileNotFoundError("Run `python -m src.train_models` first (Person 3's tuned settings).")
    tuned = json.loads(results_path.read_text(encoding="utf-8"))

    data = load_all_splits(project_root)
    p_train = data["p_train"]
    F_p_train = extract_features(p_train["url"])
    y_p_train = p_train["is_phishing"].to_numpy()
    tests = {"phiusiil_test": data["p_test"], "external_test": data["e_test"]}
    F_tests = {k: extract_features(v["url"]) for k, v in tests.items()}

    out: Dict[str, Any] = {"threshold": 0.5, "models": {}}
    for spec in build_model_specs():
        params = {f"classifier__{k}": v for k, v in tuned["models"][spec.name]["best_params"].items()}
        log(f"Training {spec.name} on PhiUSIIL only ...")
        model = model_pipeline(spec.estimator).set_params(**params).fit(F_p_train, y_p_train)
        row = {}
        for k, F in F_tests.items():
            y = tests[k]["is_phishing"].to_numpy()
            row[k] = metrics_at(y, model.predict_proba(F)[:, 1], 0.5)
        combined = {k: tuned["models"][spec.name]["test"][k]["threshold_0.5"] for k in tests}
        out["models"][spec.name] = {
            "trained_on_phiusiil_only": row,
            "trained_on_phiusiil_plus_external": combined,
            "f1_drop_phiusiil_only": row["phiusiil_test"]["f1"] - row["external_test"]["f1"],
            "f1_drop_with_external_training": combined["phiusiil_test"]["f1"] - combined["external_test"]["f1"],
        }

    base = joblib.load(project_root / PHASE1_MODEL)
    base_row = {k: metrics_at(v["is_phishing"].to_numpy(), base.predict_proba(v["url"])[:, 1], 0.5)
                for k, v in tests.items()}
    out["phase1_baseline"] = {"metrics": base_row,
                              "f1_drop": base_row["phiusiil_test"]["f1"] - base_row["external_test"]["f1"]}

    (project_root / DRIFT_JSON).write_text(json.dumps(out, indent=2), encoding="utf-8")
    plot_drift(out, project_root / DRIFT_PNG)

    log("\nF1 at threshold 0.50          PhiUSIIL test   External test   Drop")
    log(f"  {'Phase 1 baseline (LR)':<28} {base_row['phiusiil_test']['f1']:.4f}          "
        f"{base_row['external_test']['f1']:.4f}          {out['phase1_baseline']['f1_drop']:.4f}")
    for name, m in out["models"].items():
        for label, key, drop in (("PhiUSIIL only", "trained_on_phiusiil_only", "f1_drop_phiusiil_only"),
                                 ("+ external", "trained_on_phiusiil_plus_external", "f1_drop_with_external_training")):
            r = m[key]
            log(f"  {name + ' ' + label:<28} {r['phiusiil_test']['f1']:.4f}          "
                f"{r['external_test']['f1']:.4f}          {m[drop]:.4f}")
    return out


def plot_drift(out: Dict[str, Any], path: Path) -> None:
    """External-test F1 per algorithm: trained on PhiUSIIL only vs with external data."""
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    names = list(out["models"])
    only = [out["models"][n]["trained_on_phiusiil_only"]["external_test"]["f1"] for n in names]
    plus = [out["models"][n]["trained_on_phiusiil_plus_external"]["external_test"]["f1"] for n in names]
    x = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(7, 3.8), dpi=150)
    b1 = ax.bar(x - 0.18, only, 0.36, label="Trained on PhiUSIIL only", color="#9aa5b1")
    b2 = ax.bar(x + 0.18, plus, 0.36, label="Trained on PhiUSIIL + external", color="#1f7a8c")
    base = out["phase1_baseline"]["metrics"]["external_test"]["f1"]
    ax.axhline(base, color="#c0392b", linestyle="--", linewidth=1, label=f"Phase 1 baseline ({base:.3f})")
    for bars in (b1, b2):
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.01, f"{b.get_height():.3f}",
                    ha="center", fontsize=8)
    ax.set_xticks(x, names); ax.set_ylim(0, 1.1); ax.set_ylabel("F1 on external test (threshold 0.50)")
    ax.set_title("Drift: realistic URLs the PhiUSIIL-only models never saw", fontsize=9)
    ax.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout(); fig.savefig(path, bbox_inches="tight"); plt.close(fig)


if __name__ == "__main__":
    run_drift()
