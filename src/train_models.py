"""
LinkShield AI — Phase 2 Model Tuning, Comparison and Threshold
================================================================

Person 3 deliverable. Trains and compares three algorithms, each in its own
scikit-learn Pipeline, tuned by cross-validation on training data only:

1. Logistic Regression (the Phase 1 baseline, now tuned)
2. Random Forest (tree ensemble)
3. HistGradientBoosting (boosting)

Training data
-------------
Phase 2 trains on PhiUSIIL's training split **plus** the external dataset's
training split (Person 1, ``src/external_data.py``). PhiUSIIL alone is too
easy (every legitimate URL is a bare home page), so the external URLs teach
the models what ordinary legitimate deep links look like. Both test splits
stay untouched until the single final evaluation.

Leakage controls
----------------
* Splits come from Phase 1 (PhiUSIIL, seed 42) and Person 1 (external, seed
  42); external URLs that also occur in PhiUSIIL were removed by Person 1.
* ``URLFeatureExtractor`` is stateless (``fit`` is a no-op), so its output is
  computed once per URL list to save time. Everything that learns — TLD
  encoding, scaling, the classifier — sits inside a Pipeline that is fitted
  inside each cross-validation fold.
* Hyperparameters are tuned by 5-fold stratified CV on a stratified
  subsample of the training data (for run time); the chosen settings are
  then refitted on the full training data.
* The decision threshold is chosen from out-of-fold training predictions,
  never from a test set.

Source balancing
----------------
External rows are only about 5% of the training data, so on their own they
barely change what the models learn. Every training row therefore gets a
sample weight so that each source carries half of the total weight
(``source_weights``). The same weights are used when the threshold's
expected cost is computed, so realistic URLs count as much as PhiUSIIL ones.
* Each final model is scored once on each test set.

Business cost (stated assumption)
---------------------------------
cost = FN × COST_FN + FP × COST_FP with COST_FN = 10 and COST_FP = 1, i.e. a
missed phishing link is assumed to cost ten times an unnecessary analyst
review. This ratio is an illustrative assumption, not a bank figure; the
threshold is also reported for ratios 1, 5, 20 and 50.

URLs are inert text: nothing here opens, resolves or requests them.

Run from the project root::

    python -m src.train_models

Author: Person 3 (Seif Badreldin)
"""

from __future__ import annotations

import json
import platform
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import joblib  # noqa: E402
import matplotlib  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import sklearn  # noqa: E402
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import (  # noqa: E402
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_predict, train_test_split  # noqa: E402
from sklearn.pipeline import Pipeline  # noqa: E402

from src.external_data import load_external_split  # noqa: E402
from src.preprocessing import build_preprocessor  # noqa: E402
from src.url_features import URLFeatureExtractor  # noqa: E402

RANDOM_STATE = 42
CV_FOLDS = 5
MAX_TLD_CATEGORIES = 30
TUNING_SAMPLE_PHIUSIIL = 40_000      # PhiUSIIL training rows used for tuning
COST_FN, COST_FP = 10.0, 1.0         # stated assumption, see module docstring
SENSITIVITY_RATIOS = [1, 5, 10, 20, 50]
THRESHOLD_GRID = np.round(np.arange(0.02, 0.99, 0.01), 2)

OUT_DIR = Path("reports/phase2")
FINAL_MODEL = Path("artifacts/linkshield_final_model.joblib")
FINAL_META = Path("artifacts/linkshield_final_model.json")
PHASE1_MODEL = Path("artifacts/linkshield_logreg_baseline.joblib")


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------

def load_all_splits(project_root: Path = PROJECT_ROOT) -> Dict[str, pd.DataFrame]:
    """PhiUSIIL train/test (Phase 1 split) and external train/test (Person 1)."""
    p_train = pd.read_csv(project_root / "data/processed/train.csv")
    p_test = pd.read_csv(project_root / "data/processed/test.csv")
    e_train, e_test = load_external_split(project_root)
    for name, df in (("p_train", p_train), ("p_test", p_test), ("e_train", e_train), ("e_test", e_test)):
        if list(df.columns) != ["url", "is_phishing"]:
            raise ValueError(f"{name} must have columns url, is_phishing")
    p_train["source"], e_train["source"] = "phiusiil", "external"
    train = pd.concat([p_train, e_train], ignore_index=True)
    overlap = set(train["url"]) & (set(p_test["url"]) | set(e_test["url"]))
    if overlap:
        raise AssertionError(f"{len(overlap)} training URLs also appear in a test set")
    return {"train": train, "p_train": p_train, "p_test": p_test, "e_test": e_test}


def extract_features(urls: pd.Series) -> pd.DataFrame:
    """Stateless feature extraction (Person 2's extractor), computed once."""
    return URLFeatureExtractor().transform(urls.reset_index(drop=True))


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

@dataclass
class ModelSpec:
    name: str
    estimator: Any
    param_grid: Dict[str, List[Any]]
    search_jobs: int = -1
    why: str = ""


def build_model_specs(fast: bool = False) -> List[ModelSpec]:
    """The three Phase 2 algorithms and their (small) tuning grids."""
    trees = 50 if fast else 300
    return [
        ModelSpec(
            name="LogisticRegression",
            estimator=LogisticRegression(class_weight="balanced", max_iter=2000, random_state=RANDOM_STATE),
            param_grid={"classifier__C": [0.1, 1.0, 10.0]},
            why="Phase 1 baseline, now tuned: linear, fast, easy to explain.",
        ),
        ModelSpec(
            name="RandomForest",
            estimator=RandomForestClassifier(
                n_estimators=trees, max_features="sqrt", class_weight="balanced_subsample",
                n_jobs=-1, random_state=RANDOM_STATE),
            param_grid={"classifier__max_depth": [None, 20], "classifier__min_samples_leaf": [1, 5]},
            search_jobs=1,
            why="Tree ensemble preferred by the brief: captures feature interactions, robust, works with SHAP.",
        ),
        ModelSpec(
            name="HistGradientBoosting",
            estimator=HistGradientBoostingClassifier(
                max_iter=100 if fast else 300, class_weight="balanced", random_state=RANDOM_STATE),
            param_grid={"classifier__learning_rate": [0.05, 0.1], "classifier__max_leaf_nodes": [31, 63]},
            search_jobs=4,
            why="Gradient boosting preferred by the brief: usually the strongest on tabular features, fast.",
        ),
    ]


def model_pipeline(estimator: Any) -> Pipeline:
    """Learned steps only (features are precomputed): encoding + scaling + classifier."""
    return Pipeline([
        ("preprocessor", build_preprocessor(max_tld_categories=MAX_TLD_CATEGORIES)),
        ("classifier", estimator),
    ])


def full_pipeline(fitted_model: Pipeline) -> Pipeline:
    """Prepend the stateless extractor so the saved model takes raw URL strings."""
    return Pipeline([("url_features", URLFeatureExtractor())] + list(fitted_model.steps))


def tuning_subsample(train: pd.DataFrame, n_phiusiil: int = TUNING_SAMPLE_PHIUSIIL) -> pd.DataFrame:
    """Stratified PhiUSIIL subsample + all external training rows (for run time)."""
    p = train[train["source"] == "phiusiil"]
    e = train[train["source"] == "external"]
    if len(p) > n_phiusiil:
        p, _ = train_test_split(p, train_size=n_phiusiil, random_state=RANDOM_STATE, stratify=p["is_phishing"])
    return pd.concat([p, e]).reset_index(drop=True)


def source_weights(source: pd.Series) -> np.ndarray:
    """Per-row weights giving each data source half of the total weight (mean 1)."""
    counts = source.value_counts()
    w = source.map(lambda s: len(source) / (len(counts) * counts[s])).to_numpy(dtype=float)
    return w


def tune(spec: ModelSpec, X: pd.DataFrame, y: pd.Series, weights: Optional[np.ndarray] = None) -> GridSearchCV:
    """5-fold stratified CV grid search on training data only."""
    search = GridSearchCV(
        model_pipeline(spec.estimator),
        param_grid=spec.param_grid,
        scoring={"f1": "f1", "recall": "recall", "precision": "precision"},
        refit="f1",
        cv=StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_STATE),
        n_jobs=spec.search_jobs,
    )
    if weights is None:
        search.fit(X, y)
    else:
        search.fit(X, y, classifier__sample_weight=weights)
    return search


# ---------------------------------------------------------------------------
# Threshold and metrics
# ---------------------------------------------------------------------------

def expected_cost(y: np.ndarray, proba: np.ndarray, threshold: float, cost_fn: float = COST_FN,
                  cost_fp: float = COST_FP, weights: Optional[np.ndarray] = None) -> float:
    """FN × cost_fn + FP × cost_fp, each error counted with its sample weight."""
    w = np.ones(len(y)) if weights is None else weights
    pred = (proba >= threshold).astype(int)
    fn = float(w[(pred == 0) & (y == 1)].sum())
    fp = float(w[(pred == 1) & (y == 0)].sum())
    return fn * cost_fn + fp * cost_fp


def choose_threshold(y: np.ndarray, proba: np.ndarray, cost_fn: float = COST_FN,
                     cost_fp: float = COST_FP, grid: np.ndarray = THRESHOLD_GRID,
                     weights: Optional[np.ndarray] = None) -> Tuple[float, List[float]]:
    """Threshold with the lowest expected cost; ties go to the threshold closest to 0.5."""
    costs = [expected_cost(y, proba, t, cost_fn, cost_fp, weights) for t in grid]
    best = min(range(len(grid)), key=lambda i: (costs[i], abs(grid[i] - 0.5)))
    return float(grid[best]), [float(c) for c in costs]


def metrics_at(y: np.ndarray, proba: np.ndarray, threshold: float) -> Dict[str, Any]:
    pred = (proba >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {
        "threshold": float(threshold),
        "precision": float(precision_score(y, pred, zero_division=0)),
        "recall": float(recall_score(y, pred, zero_division=0)),
        "f1": float(f1_score(y, pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(y, proba)),
        "average_precision": float(average_precision_score(y, proba)),
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
        "rows": int(len(y)),
        "cost": float(fn * COST_FN + fp * COST_FP),
    }


def analyst_hours(m: Dict[str, Any], minutes=(1, 3, 5)) -> Dict[str, float]:
    """Phase 1 business proxy per 10,000 URLs at this test set's class mix."""
    scale = 10_000 / m["rows"]
    alerts = (m["tp"] + m["fp"]) * scale
    out = {"alerts_per_10k": alerts, "false_alarms_per_10k": m["fp"] * scale,
           "missed_phishing_per_10k": m["fn"] * scale}
    out.update({f"hours_{k}min": alerts * k / 60 for k in minutes})
    return out


def trivial_rule_proba(urls: pd.Series) -> np.ndarray:
    """Phase 1 reference: phishing unless the URL is https AND starts with www."""
    f = extract_features(urls)
    return ((f["has_https"] == 0) | (f["has_www"] == 0)).astype(float).to_numpy()


# ---------------------------------------------------------------------------
# Plots
# ---------------------------------------------------------------------------

def plot_confusion(m: Dict[str, Any], title: str, path: Path) -> None:
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    cm = np.array([[m["tn"], m["fp"]], [m["fn"], m["tp"]]])
    names = np.array([["TN", "FP"], ["FN", "TP"]])
    fig, ax = plt.subplots(figsize=(5.6, 4.8), dpi=150)
    ax.imshow(cm, cmap="Blues")
    ax.set_xticks([0, 1], labels=["Legitimate (0)", "Phishing (1)"])
    ax.set_yticks([0, 1], labels=["Legitimate (0)", "Phishing (1)"])
    ax.set_xlabel("Predicted class"); ax.set_ylabel("Actual class")
    ax.set_title(title, fontsize=9)
    for i in range(2):
        for j in range(2):
            ax.text(j, i, f"{names[i, j]}\n{cm[i, j]:,}", ha="center", va="center", fontsize=12,
                    color="white" if cm[i, j] > cm.max() / 2 else "black")
    fig.tight_layout(); path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, bbox_inches="tight"); plt.close(fig)


def plot_threshold_cost(curves: Dict[str, List[float]], chosen: Dict[str, float], path: Path) -> None:
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7, 4), dpi=150)
    for name, costs in curves.items():
        line, = ax.plot(THRESHOLD_GRID, costs, label=name, linewidth=1.6)
        ax.axvline(chosen[name], color=line.get_color(), linestyle=":", linewidth=1)
    ax.set_xlabel("Decision threshold")
    ax.set_ylabel(f"Expected cost (FN×{COST_FN:g} + FP×{COST_FP:g})")
    ax.set_title("Out-of-fold training predictions: cost by threshold (dotted = chosen)", fontsize=9)
    ax.set_yscale("log"); ax.legend(frameon=False, fontsize=8)
    fig.tight_layout(); fig.savefig(path, bbox_inches="tight"); plt.close(fig)


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

def run_phase2(project_root: Path = PROJECT_ROOT, fast: bool = False, verbose: bool = True) -> Dict[str, Any]:
    log = print if verbose else (lambda *a, **k: None)
    out = project_root / OUT_DIR
    out.mkdir(parents=True, exist_ok=True)

    log("[1/7] Loading splits ...")
    data = load_all_splits(project_root)
    train = data["train"]

    log("[2/7] Extracting features once per URL list (stateless) ...")
    F_train = extract_features(train["url"])
    y_train = train["is_phishing"].to_numpy()
    w_train = source_weights(train["source"])
    tests = {"phiusiil_test": data["p_test"], "external_test": data["e_test"]}
    F_tests = {k: extract_features(v["url"]) for k, v in tests.items()}

    log("[3/7] Tuning with 5-fold CV on a training subsample ...")
    tune_df = tuning_subsample(train, 5_000 if fast else TUNING_SAMPLE_PHIUSIIL)
    F_tune = extract_features(tune_df["url"])
    y_tune = tune_df["is_phishing"]
    w_tune = source_weights(tune_df["source"])

    specs = build_model_specs(fast)
    results: Dict[str, Any] = {"models": {}}
    fitted: Dict[str, Pipeline] = {}
    oof_curves, chosen = {}, {}
    for spec in specs:
        t0 = time.time()
        search = tune(spec, F_tune, y_tune, w_tune)
        cv = search.cv_results_
        i = search.best_index_
        best_params = {k.replace("classifier__", ""): v for k, v in search.best_params_.items()}
        log(f"      {spec.name}: best {best_params}, CV F1 {cv['mean_test_f1'][i]:.4f}")

        best_est = model_pipeline(spec.estimator).set_params(**search.best_params_)
        log(f"      {spec.name}: out-of-fold predictions on the full training data ...")
        oof = cross_val_predict(best_est, F_train, y_train, method="predict_proba",
                                cv=StratifiedKFold(CV_FOLDS, shuffle=True, random_state=RANDOM_STATE),
                                n_jobs=1, params={"classifier__sample_weight": w_train})[:, 1]
        thr, costs = choose_threshold(y_train, oof, weights=w_train)
        oof_curves[spec.name], chosen[spec.name] = costs, thr
        sens = {f"FN:FP={r}:1": choose_threshold(y_train, oof, cost_fn=float(r), cost_fp=1.0, weights=w_train)[0]
                for r in SENSITIVITY_RATIOS}
        ext = (train["source"] == "external").to_numpy()
        oof_by_source = {src: metrics_at(y_train[mask], oof[mask], thr)
                         for src, mask in (("phiusiil", ~ext), ("external", ext))}

        model = best_est.fit(F_train, y_train, classifier__sample_weight=w_train)
        fitted[spec.name] = model
        train_secs = time.time() - t0

        evals = {}
        for k, F in F_tests.items():
            proba = model.predict_proba(F)[:, 1]
            y = tests[k]["is_phishing"].to_numpy()
            evals[k] = {"chosen_threshold": metrics_at(y, proba, thr), "threshold_0.5": metrics_at(y, proba, 0.5)}
            evals[k]["business"] = analyst_hours(evals[k]["chosen_threshold"])

        results["models"][spec.name] = {
            "why": spec.why,
            "param_grid": {k.replace("classifier__", ""): v for k, v in spec.param_grid.items()},
            "best_params": best_params,
            "cv": {
                "folds": CV_FOLDS, "tuning_rows": int(len(tune_df)),
                "f1_mean": float(cv["mean_test_f1"][i]), "f1_std": float(cv["std_test_f1"][i]),
                "recall_mean": float(cv["mean_test_recall"][i]), "precision_mean": float(cv["mean_test_precision"][i]),
                "all_candidates": [
                    {"params": {k.replace("classifier__", ""): v for k, v in p.items()},
                     "f1_mean": float(f), "f1_std": float(s)}
                    for p, f, s in zip(cv["params"], cv["mean_test_f1"], cv["std_test_f1"])],
            },
            "threshold": {"chosen": thr, "oof_cost_at_chosen": float(min(costs)),
                          "oof_f1_at_chosen": float(f1_score(y_train, (oof >= thr).astype(int))),
                          "oof_by_source": oof_by_source,
                          "sensitivity": sens},
            "test": evals,
            "fit_and_tune_seconds": round(train_secs, 1),
        }

    log("[4/7] Reference rows: Phase 1 baseline and the one-line rule ...")
    refs = {}
    base = joblib.load(project_root / PHASE1_MODEL)
    for k, df in tests.items():
        y = df["is_phishing"].to_numpy()
        refs.setdefault("Phase1_LogisticRegression_baseline", {})[k] = metrics_at(
            y, base.predict_proba(df["url"])[:, 1], 0.5)
        refs.setdefault("One-line rule (https AND www)", {})[k] = metrics_at(y, trivial_rule_proba(df["url"]), 0.5)
    results["references"] = refs

    log("[5/7] Choosing the final model by lowest out-of-fold business cost ...")
    final_name = min(results["models"], key=lambda n: (
        results["models"][n]["threshold"]["oof_cost_at_chosen"], -results["models"][n]["cv"]["f1_mean"]))
    final_thr = chosen[final_name]
    results["final_model"] = {"name": final_name, "threshold": final_thr,
                              "selection_rule": "lowest out-of-fold expected cost on training data (FN×10 + FP×1, sources weighted equally)"}
    log(f"      Final model: {final_name} at threshold {final_thr}")

    log("[6/7] Saving tables, plots and the final model ...")
    rows = []
    for name, m in results["models"].items():
        for k in tests:
            r = m["test"][k]["chosen_threshold"]
            rows.append({"model": name, "eval_set": k, "threshold": r["threshold"], "cv_f1_mean": m["cv"]["f1_mean"],
                         "cv_f1_std": m["cv"]["f1_std"], "precision": r["precision"], "recall": r["recall"],
                         "f1": r["f1"], "roc_auc": r["roc_auc"], "fp": r["fp"], "fn": r["fn"],
                         "cost": r["cost"], "fit_and_tune_seconds": m["fit_and_tune_seconds"]})
    for name, sets in refs.items():
        for k, r in sets.items():
            rows.append({"model": name, "eval_set": k, "threshold": r["threshold"], "precision": r["precision"],
                         "recall": r["recall"], "f1": r["f1"], "roc_auc": r["roc_auc"], "fp": r["fp"],
                         "fn": r["fn"], "cost": r["cost"]})
    table = pd.DataFrame(rows)
    table.to_csv(out / "model_comparison.csv", index=False)

    for k in tests:
        m = results["models"][final_name]["test"][k]["chosen_threshold"]
        label = "PhiUSIIL test" if k == "phiusiil_test" else "External test (Hannousse & Yahiouche)"
        plot_confusion(m, f"Final model: {final_name}, threshold {final_thr}\n{label} (n = {m['rows']:,})",
                       out / f"confusion_matrix_final_{k}.png")
    plot_threshold_cost(oof_curves, chosen, out / "threshold_cost.png")

    final_pipe = full_pipeline(fitted[final_name])
    (project_root / FINAL_MODEL).parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(final_pipe, project_root / FINAL_MODEL, compress=3)
    for name, model in fitted.items():
        joblib.dump(full_pipeline(model), out / f"model_{name}.joblib", compress=3)

    meta = {
        "model": final_name, "threshold": final_thr, "positive_label": 1, "positive_class": "phishing",
        "best_params": results["models"][final_name]["best_params"],
        "cost_assumption": {"cost_fn": COST_FN, "cost_fp": COST_FP, "note": "illustrative assumption"},
        "source_weighting": "each source (PhiUSIIL, external) carries half of the training weight",
        "trained_on": {"phiusiil_train": int((train.source == "phiusiil").sum()),
                       "external_train": int((train.source == "external").sum())},
        "max_tld_categories": MAX_TLD_CATEGORIES,
        "package_versions": {"python": platform.python_version(), "scikit-learn": sklearn.__version__,
                             "pandas": pd.__version__, "numpy": np.__version__},
    }
    (project_root / FINAL_META).write_text(json.dumps(meta, indent=2), encoding="utf-8")

    log("[7/7] Writing the results JSON ...")
    results["data"] = {"train_rows": int(len(train)), "phiusiil_train": meta["trained_on"]["phiusiil_train"],
                       "external_train": meta["trained_on"]["external_train"],
                       "phiusiil_test": int(len(tests["phiusiil_test"])), "external_test": int(len(tests["external_test"])),
                       "tuning_rows": int(len(tune_df))}
    results["cost_assumption"] = meta["cost_assumption"]
    (out / "model_results.json").write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
    log("\n" + table.to_string(index=False, float_format=lambda v: f"{v:.4f}"))
    return results


def load_final_model(project_root: Path = PROJECT_ROOT) -> Tuple[Pipeline, Dict[str, Any]]:
    """The saved final Pipeline (takes raw URL strings) and its metadata."""
    meta = json.loads((project_root / FINAL_META).read_text(encoding="utf-8"))
    return joblib.load(project_root / FINAL_MODEL), meta


if __name__ == "__main__":
    run_phase2(fast="--fast" in sys.argv)
