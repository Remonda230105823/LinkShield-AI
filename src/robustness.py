"""
LinkShield AI — Evasion Robustness Test (Phase 2)
=================================================

Person 2 deliverable. Simulates an attacker who rewrites a phishing URL so
that it looks safer, and measures how many of those rewritten URLs each
model still catches (recall on phishing URLs only).

The transforms are plain string edits made offline. They change how the
URL *looks*; they never visit, resolve or request anything, and they are
applied only to phishing URLs from the two held-out test sets.

Transforms (the brief names "lengthens or obfuscates")
-------------------------------------------------------
``add_https_www``    force ``https://`` and a ``www.`` host — the exact
                     shortcut the PhiUSIIL-trained baseline learned.
``lengthen_path``    append a long, harmless-looking path.
``percent_encode``   percent-encode letters in the path and query.
``subdomain_pad``    hide the real host behind extra subdomains.
``bare_landing``     drop the path and query, as if the attacker used a
                     clean landing page that redirects later.
``combined``         ``add_https_www`` + ``bare_landing``: the strongest
                     disguise against a model that trusts https+www home
                     pages.

Run from the project root, after ``python -m src.train_models``::

    python -m src.robustness

Author: Person 2 (Kevin Wael)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Callable, Dict
from urllib.parse import urlsplit, urlunsplit

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import joblib  # noqa: E402
import matplotlib  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROBUST_JSON = Path("reports/phase2/robustness_results.json")
ROBUST_PNG = Path("reports/phase2/robustness_recall.png")


def _split(url: str):
    """urlsplit with an http:// fallback for scheme-less strings (parsing only)."""
    has_scheme = "://" in url
    return urlsplit(url if has_scheme else "http://" + url)


def add_https_www(url: str) -> str:
    p = _split(url)
    host = p.netloc
    if host and not host.lower().startswith("www.") and not host.replace(".", "").isdigit():
        host = "www." + host
    return urlunsplit(("https", host, p.path, p.query, p.fragment))


def lengthen_path(url: str) -> str:
    p = _split(url)
    path = p.path.rstrip("/") + "/en/help-center/articles/getting-started/index.html"
    return urlunsplit((p.scheme, p.netloc, path, p.query, p.fragment))


def percent_encode(url: str) -> str:
    p = _split(url)
    enc = lambda s: "".join(f"%{ord(c):02X}" if c.isalpha() else c for c in s)  # noqa: E731
    return urlunsplit((p.scheme, p.netloc, enc(p.path), enc(p.query), p.fragment))


def subdomain_pad(url: str) -> str:
    p = _split(url)
    host = p.netloc
    if host and not host.replace(".", "").isdigit():
        host = "secure.account.service." + host
    return urlunsplit((p.scheme, host, p.path, p.query, p.fragment))


def bare_landing(url: str) -> str:
    """Scheme and host only, no trailing slash — the shape of PhiUSIIL's legitimate URLs."""
    p = _split(url)
    return urlunsplit((p.scheme, p.netloc, "", "", ""))


def combined(url: str) -> str:
    return bare_landing(add_https_www(url))


TRANSFORMS: Dict[str, Callable[[str], str]] = {
    "original": lambda u: u,
    "add_https_www": add_https_www,
    "lengthen_path": lengthen_path,
    "percent_encode": percent_encode,
    "subdomain_pad": subdomain_pad,
    "bare_landing": bare_landing,
    "combined": combined,
}


def load_models(project_root: Path = PROJECT_ROOT) -> Dict[str, Dict[str, Any]]:
    """Phase 1 baseline (0.50) and Person 3's three tuned models at their chosen thresholds."""
    results = json.loads((project_root / "reports/phase2/model_results.json").read_text(encoding="utf-8"))
    models = {"Phase1 baseline (LR)": {
        "pipe": joblib.load(project_root / "artifacts/linkshield_logreg_baseline.joblib"), "threshold": 0.5}}
    for name, m in results["models"].items():
        models[name] = {"pipe": joblib.load(project_root / f"reports/phase2/model_{name}.joblib"),
                        "threshold": m["threshold"]["chosen"]}
    models[results["final_model"]["name"]]["final"] = True
    return models


def evaluate_robustness(models: Dict[str, Dict[str, Any]], phishing_urls: Dict[str, pd.Series]) -> Dict[str, Any]:
    """Recall on phishing URLs, before and after each transform, per model and test set."""
    out: Dict[str, Any] = {}
    for set_name, urls in phishing_urls.items():
        urls = urls.reset_index(drop=True)
        variants = {t: urls.map(f) for t, f in TRANSFORMS.items()}
        for model_name, m in models.items():
            row = {}
            for t, v in variants.items():
                proba = m["pipe"].predict_proba(v)[:, 1]
                row[t] = {"recall": float((proba >= m["threshold"]).mean()),
                          "mean_score": float(proba.mean())}
            out.setdefault(set_name, {})[model_name] = {
                "threshold": m["threshold"], "final_model": bool(m.get("final")), "by_transform": row,
                "worst_transform": min((k for k in row if k != "original"), key=lambda k: row[k]["recall"]),
            }
    return out


def plot_robustness(out: Dict[str, Any], set_name: str, path: Path) -> None:
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    data = out[set_name]
    names = list(data)
    transforms = list(TRANSFORMS)
    x = np.arange(len(transforms))
    w = 0.8 / len(names)
    colors = ["#9aa5b1", "#5b8db8", "#e0a458", "#1f7a8c"]
    fig, ax = plt.subplots(figsize=(9, 3.8), dpi=150)
    for i, n in enumerate(names):
        vals = [data[n]["by_transform"][t]["recall"] for t in transforms]
        label = n + (" (final)" if data[n]["final_model"] else "")
        ax.bar(x - 0.4 + w / 2 + i * w, vals, w, label=label, color=colors[i % len(colors)])
    ax.set_xticks(x, [t.replace("_", "\n") for t in transforms], fontsize=8)
    ax.set_ylim(0, 1.05); ax.set_ylabel("Recall on phishing URLs")
    label = "PhiUSIIL test" if set_name == "phiusiil_test" else "external test"
    ax.set_title(f"Evasion test: phishing URLs from the {label}, rewritten by an attacker", fontsize=9)
    ax.legend(frameon=False, fontsize=8, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.2))
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout(); fig.savefig(path, bbox_inches="tight"); plt.close(fig)


def run_robustness(project_root: Path = PROJECT_ROOT, verbose: bool = True) -> Dict[str, Any]:
    log = print if verbose else (lambda *a, **k: None)
    from src.train_models import load_all_splits

    data = load_all_splits(project_root)
    phishing = {k: data[k2].loc[data[k2]["is_phishing"] == 1, "url"]
                for k, k2 in (("phiusiil_test", "p_test"), ("external_test", "e_test"))}
    log("Scoring original and rewritten phishing URLs ...")
    out = evaluate_robustness(load_models(project_root), phishing)
    out["_counts"] = {k: int(len(v)) for k, v in phishing.items()}
    out["_examples"] = {t: f(phishing["external_test"].iloc[0]) for t, f in TRANSFORMS.items()}
    (project_root / ROBUST_JSON).write_text(json.dumps(out, indent=2), encoding="utf-8")
    for k in phishing:
        plot_robustness(out, k, project_root / ROBUST_PNG.with_name(f"robustness_recall_{k}.png"))
        log(f"\nRecall on {k} phishing URLs ({len(phishing[k]):,})")
        table = pd.DataFrame({n: {t: v["recall"] for t, v in m["by_transform"].items()} for n, m in out[k].items()})
        log(table.to_string(float_format=lambda v: f"{v:.3f}"))
    return out


if __name__ == "__main__":
    run_robustness()
