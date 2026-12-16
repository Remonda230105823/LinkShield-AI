"""
LinkShield AI — SHAP Explanations (Phase 2)
===========================================

Person 2 deliverable. Explains the final model's decisions with SHAP:

* **Global:** which features push URLs towards "phishing" across a sample of
  both test sets (``reports/phase2/shap_global.png``).
* **Local:** one false negative (a missed phishing URL) and one false
  positive (a legitimate URL flagged), each with its own waterfall plot —
  the rulebook asks for at least one of each — plus the top reasons for
  every missed phishing URL in the external test set (the Project 1 brief
  asks for "SHAP on missed phishing URLs").
* ``explain_url(url)``: the top reasons for one URL, used by the demo.

SHAP values are computed on the model's own inputs (the 25 lexical features
after TLD encoding and scaling), so each reason maps back to a feature of
the URL text. Tree models use ``shap.TreeExplainer``; a linear model uses
``shap.LinearExplainer``.

URLs are inert text: nothing here opens, resolves or requests them.

Run from the project root, after ``python -m src.train_models``::

    python -m src.explain

Author: Person 2 (Kevin Wael)
"""

from __future__ import annotations

import json
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import matplotlib  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

OUT_DIR = Path("reports/phase2")
SAMPLE_PER_SET = 1000
SEED = 42

#: Plain-English names for the features, used in reasons shown to people.
FEATURE_TEXT = {
    "url_length": "URL length", "domain_length": "hostname length", "path_length": "path length",
    "query_length": "query length", "fragment_length": "fragment length", "num_dots": "number of dots",
    "num_hyphens": "number of hyphens", "num_underscores": "number of underscores",
    "num_slashes": "number of slashes", "num_at_symbols": "'@' symbols", "num_question_marks": "'?' marks",
    "num_ampersands": "'&' signs", "num_equal_signs": "'=' signs", "num_percent_signs": "'%' signs",
    "num_digits": "number of digits", "num_special_chars": "special characters",
    "num_subdomains": "number of subdomains", "has_ip": "IP address as host", "has_https": "uses https",
    "has_www": "host starts with www", "has_fragment": "has a #fragment", "has_query": "has a query string",
    "url_entropy": "character randomness (entropy)", "suspicious_keyword_count": "suspicious words (login, verify...)",
}


def _clean_name(raw: str) -> str:
    """'num__url_length' -> 'url_length'; 'cat__tld_com' -> 'tld = com'."""
    name = raw.split("__", 1)[-1]
    if name.startswith("tld_"):
        val = name[4:]
        return "tld = other (rare)" if val.startswith("infrequent") else f"tld = {val}"
    return name


def model_inputs(pipe, urls: pd.Series) -> Tuple[pd.DataFrame, np.ndarray, List[str]]:
    """Raw features (readable values) and the transformed matrix the classifier sees."""
    raw = pipe.named_steps["url_features"].transform(urls.reset_index(drop=True))
    Xt = pipe.named_steps["preprocessor"].transform(raw)
    names = [_clean_name(n) for n in pipe.named_steps["preprocessor"].get_feature_names_out()]
    return raw, np.asarray(Xt, dtype=float), names


def make_explainer(pipe, background_urls: Optional[pd.Series] = None):
    import shap

    clf = pipe.named_steps["classifier"]
    if hasattr(clf, "coef_"):
        if background_urls is None:
            raise ValueError("A linear model needs background URLs for SHAP.")
        _, bg, _ = model_inputs(pipe, background_urls)
        return shap.LinearExplainer(clf, bg)
    return shap.TreeExplainer(clf)


def shap_matrix(explainer, Xt: np.ndarray) -> Tuple[np.ndarray, float]:
    """SHAP values for the phishing class, as an (n, features) matrix, and the base value."""
    sv = explainer(Xt)
    vals, base = sv.values, np.asarray(sv.base_values)
    if vals.ndim == 3:                      # (n, features, classes) from RandomForest
        vals, base = vals[:, :, 1], base[..., 1]
    return vals, float(np.ravel(base)[0])


def reasons_for(raw_row: pd.Series, shap_row: np.ndarray, names: List[str], top_k: int = 3) -> List[Dict[str, Any]]:
    """Top-k features by absolute SHAP value, with readable text."""
    order = np.argsort(-np.abs(shap_row))[:top_k]
    out = []
    for i in order:
        name = names[i]
        if name.startswith("tld = "):
            text, value = f"top-level domain ({name[6:]})", name[6:]
        else:
            value = raw_row.get(name)
            value = round(float(value), 2) if isinstance(value, (float, np.floating)) else value
            text = f"{FEATURE_TEXT.get(name, name)} = {value}"
        out.append({"feature": name, "value": value if not isinstance(value, np.generic) else value.item(),
                    "shap": float(shap_row[i]),
                    "direction": "towards phishing" if shap_row[i] > 0 else "towards legitimate",
                    "text": text})
    return out


@lru_cache(maxsize=1)
def _final():
    from src.train_models import load_final_model

    pipe, meta = load_final_model(PROJECT_ROOT)
    bg = pd.read_csv(PROJECT_ROOT / "data/external/train.csv")["url"].sample(200, random_state=SEED) \
        if hasattr(pipe.named_steps["classifier"], "coef_") else None
    return pipe, meta, make_explainer(pipe, bg)


def explain_url(url: str, top_k: int = 3) -> Dict[str, Any]:
    """Score one URL with the final model and return its top reasons (for the demo)."""
    pipe, meta, explainer = _final()
    urls = pd.Series([url])
    raw, Xt, names = model_inputs(pipe, urls)
    score = float(pipe.predict_proba(urls)[:, 1][0])
    vals, _ = shap_matrix(explainer, Xt)
    return {"url": url, "phishing_score": score, "threshold": meta["threshold"],
            "verdict": "phishing" if score >= meta["threshold"] else "legitimate",
            "reasons": reasons_for(raw.iloc[0], vals[0], names, top_k)}


def _waterfall(raw_row: pd.Series, shap_row: np.ndarray, base: float, names: List[str], title: str, path: Path,
               top_k: int = 10) -> None:
    """A compact horizontal waterfall-style bar chart of the top SHAP contributions."""
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rs = reasons_for(raw_row, shap_row, names, top_k)[::-1]
    fig, ax = plt.subplots(figsize=(7, 0.38 * len(rs) + 1.2), dpi=150)
    ax.barh([r["text"] for r in rs], [r["shap"] for r in rs],
            color=["#c0392b" if r["shap"] > 0 else "#1f7a8c" for r in rs])
    ax.axvline(0, color="#555", linewidth=0.8)
    ax.set_xlabel("SHAP value (log-odds; red pushes towards phishing, teal towards legitimate)", fontsize=8)
    ax.set_title(title, fontsize=9); ax.tick_params(axis="y", labelsize=8)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout(); fig.savefig(path, bbox_inches="tight"); plt.close(fig)


def _defang(url: str) -> str:
    return url.replace("http", "hxxp", 1).replace(".", "[.]")


def run_explainability(project_root: Path = PROJECT_ROOT, verbose: bool = True) -> Dict[str, Any]:
    log = print if verbose else (lambda *a, **k: None)
    import shap
    from src.train_models import load_all_splits, load_final_model

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    pipe, meta = load_final_model(project_root)
    thr = meta["threshold"]
    data = load_all_splits(project_root)
    tests = {"phiusiil_test": data["p_test"], "external_test": data["e_test"]}
    bg = data["train"]["url"].sample(200, random_state=SEED) if hasattr(pipe.named_steps["classifier"], "coef_") else None
    explainer = make_explainer(pipe, bg)
    out_dir = project_root / OUT_DIR
    result: Dict[str, Any] = {"model": meta["model"], "threshold": thr, "local": {}}

    log("Global SHAP on a sample of both test sets ...")
    sample = pd.concat([v.sample(min(SAMPLE_PER_SET, len(v)), random_state=SEED) for v in tests.values()])
    raw, Xt, names = model_inputs(pipe, sample["url"])
    vals, base = shap_matrix(explainer, Xt)
    order = np.argsort(-np.abs(vals).mean(axis=0))
    result["global_mean_abs_shap"] = [{"feature": names[i], "mean_abs_shap": float(np.abs(vals[:, i]).mean())}
                                      for i in order[:15]]
    plt.figure()
    shap.summary_plot(vals, Xt, feature_names=[FEATURE_TEXT.get(n, n) for n in names],
                      max_display=15, show=False, plot_size=(8, 6))
    plt.title(f"SHAP summary — final model ({meta['model']}), {len(sample):,} test URLs", fontsize=10)
    plt.savefig(out_dir / "shap_global.png", bbox_inches="tight", dpi=150); plt.close("all")

    log("Finding false negatives and false positives at the chosen threshold ...")
    for set_name, df in tests.items():
        proba = pipe.predict_proba(df["url"])[:, 1]
        y = df["is_phishing"].to_numpy()
        fn_idx = np.where((y == 1) & (proba < thr))[0]
        fp_idx = np.where((y == 0) & (proba >= thr))[0]
        entry = {"false_negatives": int(len(fn_idx)), "false_positives": int(len(fp_idx))}
        for kind, idx in (("false_negative", fn_idx), ("false_positive", fp_idx)):
            if len(idx) == 0:
                continue
            # the most confident mistake is the most instructive one
            pick = idx[np.argmin(proba[idx])] if kind == "false_negative" else idx[np.argmax(proba[idx])]
            url = df["url"].iloc[pick]
            r, X1, nm = model_inputs(pipe, pd.Series([url]))
            v1, b1 = shap_matrix(explainer, X1)
            entry[kind] = {"url_defanged": _defang(url), "phishing_score": float(proba[pick]),
                           "base_value": b1, "reasons": reasons_for(r.iloc[0], v1[0], nm, 5)}
            label = "missed phishing URL" if kind == "false_negative" else "legitimate URL flagged as phishing"
            _waterfall(r.iloc[0], v1[0], b1, nm,
                       f"{kind.replace('_', ' ').title()} ({set_name.replace('_', ' ')}): {label}\n"
                       f"score {proba[pick]:.3f} vs threshold {thr}", out_dir / f"shap_{kind}_{set_name}.png")
        if set_name == "external_test" and len(fn_idx):
            rr, Xm, nm = model_inputs(pipe, df["url"].iloc[fn_idx])
            vm, _ = shap_matrix(explainer, Xm)
            result["missed_phishing_external"] = [
                {"url_defanged": _defang(df["url"].iloc[j]), "phishing_score": float(proba[j]),
                 "top_reasons": [x["text"] + f" ({x['direction']})" for x in reasons_for(rr.iloc[k], vm[k], nm, 3)]}
                for k, j in enumerate(fn_idx)]
            pushes = pd.Series([n for k in range(len(fn_idx)) for n in
                                [names[i] for i in np.argsort(vm[k])[:3]]]).value_counts().head(5)
            result["missed_phishing_common_legit_pushes"] = pushes.to_dict()
        result["local"][set_name] = entry

    (out_dir / "shap_results.json").write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    log("Top global features: " + ", ".join(f"{g['feature']} ({g['mean_abs_shap']:.3f})"
                                             for g in result["global_mean_abs_shap"][:6]))
    for k, e in result["local"].items():
        log(f"{k}: FN {e['false_negatives']}, FP {e['false_positives']}")
    return result


if __name__ == "__main__":
    run_explainability()
