"""
LinkShield AI — Phase 2 demo (Streamlit)
=========================================

Person 4 deliverable. Paste a URL and get a phishing risk score, a verdict
at the business-cost threshold chosen in Phase 2, and the top reasons from
SHAP. A second tab scores a CSV of URLs, and a third scores held-out URLs
the model never saw and compares the verdicts with their true labels.
Opening the app with ``?url=<url>`` pre-fills and scores that URL.

Safety: the demo treats every URL as text. It never opens, resolves,
previews or requests a URL, and it does not store what is pasted.

Run from the project root::

    streamlit run app/streamlit_app.py

Input errors are shown as short messages. Unexpected errors are logged with
their full traceback in the terminal that runs Streamlit; set the
environment variable ``LINKSHIELD_DEBUG=1`` to raise them in the app too.

Author: Person 4 (Remonda Louis)
"""

from __future__ import annotations

import logging
import os
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from src.explain import explain_url  # noqa: E402
from src.train_models import load_final_model  # noqa: E402
from src.url_features import _safe_parse  # noqa: E402  (the feature extractor's own URL parser)

MAX_URL_LENGTH = 2048
MAX_BATCH_ROWS = 5000
ALLOWED_SCHEMES = ("http", "https")
EXTERNAL_TEST = PROJECT_ROOT / "data/external/test.csv"
DEBUG = os.environ.get("LINKSHIELD_DEBUG") == "1"
LOG = logging.getLogger("linkshield.demo")

_SCHEME = re.compile(r"^([a-zA-Z][a-zA-Z0-9+.-]*)://")
_BARE_SCHEME = re.compile(r"^([a-zA-Z][a-zA-Z0-9+.-]*):(?!\d)")   # mailto:, javascript: (not host:port)


def validate_url(text: str) -> tuple[bool, str]:
    """Light offline checks on a pasted URL. Returns (ok, message)."""
    if not isinstance(text, str):
        return False, "Paste a URL to score."
    url = text.strip()
    if not url:
        return False, "Paste a URL to score."
    if len(url) > MAX_URL_LENGTH:
        return False, f"That is longer than {MAX_URL_LENGTH} characters."
    if any(ch.isspace() for ch in url):
        return False, "A URL cannot contain spaces or line breaks."
    if re.match(r"^hxxps?://", url, re.IGNORECASE) or "[.]" in url:
        return False, ("That URL looks defanged (hxxp or [.]). It is not changed automatically: "
                       "re-fang it yourself (hxxp → http, [.] → .) if you want to score it.")
    scheme = _SCHEME.match(url)
    if scheme and scheme.group(1).lower() not in ALLOWED_SCHEMES:
        return False, f"Only http and https links can be scored (this one starts with '{scheme.group(1)}://')."
    bare = None if scheme else _BARE_SCHEME.match(url)
    if bare and "." not in bare.group(1):
        return False, f"Only http and https links can be scored (this one starts with '{bare.group(1)}:')."
    host_part = re.sub(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", "", url).split("/")[0]
    if "." not in host_part and ":" not in host_part:
        return False, "That does not look like a web address (no domain found)."
    try:
        _safe_parse(url)      # the parser the model's feature extractor uses; offline, no lookup
    except ValueError:
        return False, "That URL is malformed (for example an unclosed or invalid [ ] host) and cannot be scored."
    return True, url


@st.cache_resource
def get_model():
    return load_final_model(PROJECT_ROOT)


def score_many(urls: pd.Series) -> pd.DataFrame:
    pipe, meta = get_model()
    proba = pipe.predict_proba(urls.astype(str).reset_index(drop=True))[:, 1]
    return pd.DataFrame({
        "url": urls.reset_index(drop=True),
        "phishing_score": proba.round(4),
        "verdict": ["phishing" if p >= meta["threshold"] else "legitimate" for p in proba],
    })


def score_batch(values: pd.Series) -> pd.DataFrame:
    """Check every row on its own, score only the valid ones, and return one row per input row, in input order.

    Empty cells are reported as missing and invalid URLs as invalid; neither is scored or dropped.
    """
    values = values.reset_index(drop=True)
    status, valid = [], {}
    for i, v in enumerate(values):
        if pd.isna(v) or not str(v).strip():
            status.append("missing: empty cell")
            continue
        ok, msg = validate_url(str(v))
        if ok:
            status.append("scored")
            valid[i] = msg
        else:
            status.append(f"invalid: {msg}")
    out = pd.DataFrame({
        "row": range(1, len(values) + 1),
        "url": values.where(values.notna(), ""),
        "status": status,
        "phishing_score": pd.Series([float("nan")] * len(values), dtype=float),
        "verdict": "not scored",
    })
    if valid:
        idx = list(valid)
        try:
            scored = score_many(pd.Series([valid[i] for i in idx]))
            out.loc[idx, "phishing_score"] = scored["phishing_score"].to_numpy()
            out.loc[idx, "verdict"] = scored["verdict"].to_numpy()
        except Exception:                           # safety net: one bad row must not stop the others
            LOG.exception("Batch scoring failed; scoring row by row")
            if DEBUG:
                raise
            for i in idx:
                try:
                    one = score_many(pd.Series([valid[i]]))
                    out.loc[i, "phishing_score"] = one["phishing_score"].iloc[0]
                    out.loc[i, "verdict"] = one["verdict"].iloc[0]
                except Exception:
                    LOG.exception("Could not score row %d", i + 1)
                    out.loc[i, "status"] = "error: could not be scored"
    return out


def main() -> None:
    st.set_page_config(page_title="LinkShield AI", page_icon="🛡️", layout="centered")
    try:
        pipe, meta = get_model()
    except FileNotFoundError:
        st.error("The final model is missing: `artifacts/linkshield_final_model.joblib` and "
                 "`artifacts/linkshield_final_model.json` must both exist. They are produced by "
                 "`python -m src.train_models` (see README, “Reproduce Phase 2”).")
        st.stop()
    st.title("LinkShield AI")
    st.caption(f"Phishing URL risk scoring for a bank security team · model: {meta['model']} · "
               f"threshold {meta['threshold']} (chosen for an assumed cost of 10 false alarms per missed phishing link)")
    st.info("The URL is analysed as text only. It is never opened, visited or looked up.", icon="🔒")

    single, batch, unseen = st.tabs(["Score one URL", "Score a CSV", "Unseen test URLs"])

    with single:
        preset = st.query_params.get("url", "")            # ?url=... pre-fills and scores (shareable links)
        text = st.text_input("URL", value=preset, placeholder="https://example.com/login")
        if st.button("Score", type="primary") or preset:
            ok, msg = validate_url(text)
            res = None
            if not ok:
                st.warning(msg)
            else:
                try:
                    res = explain_url(msg)
                except Exception:
                    LOG.exception("Could not score the pasted URL")
                    if DEBUG:
                        raise
                    st.error("This URL could not be scored. Check that it is a complete http or https address.")
            if res is not None:
                if res["verdict"] == "phishing":
                    st.error(f"**Likely phishing** — risk score {res['phishing_score']:.3f} "
                             f"(threshold {res['threshold']})")
                else:
                    st.success(f"**Likely legitimate** — risk score {res['phishing_score']:.3f} "
                               f"(threshold {res['threshold']})")
                st.subheader("Top reasons")
                for r in res["reasons"]:
                    arrow = "↑ phishing" if r["shap"] > 0 else "↓ legitimate"
                    st.write(f"- {r['text']} — {arrow} (SHAP {r['shap']:+.2f})")
                st.caption("A score is a triage aid for an analyst, not a final decision.")

    with batch:
        up = st.file_uploader("CSV with a column named `url`", type="csv")
        if up is not None:
            try:
                df = pd.read_csv(up, dtype={"url": str})
            except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError, ValueError):
                df = None
                st.warning("That file could not be read as a CSV (UTF-8 text with a header row is expected).")
            if df is None:
                pass
            elif "url" not in df.columns:
                st.warning("The CSV needs a column named `url`.")
            else:
                if len(df) > MAX_BATCH_ROWS:
                    st.warning(f"Scoring the first {MAX_BATCH_ROWS:,} rows only.")
                    df = df.head(MAX_BATCH_ROWS)
                scored = score_batch(df["url"])
                n_ok = int((scored.status == "scored").sum())
                st.write(f"{(scored.verdict == 'phishing').sum():,} of {n_ok:,} scored URLs flagged as phishing.")
                if n_ok < len(scored):
                    st.warning(f"{len(scored) - n_ok:,} of {len(scored):,} rows were not scored "
                               "(empty or invalid URL); see the `status` column.")
                st.dataframe(scored, use_container_width=True)
                st.download_button("Download results", scored.to_csv(index=False), "linkshield_scores.csv")

    with unseen:
        st.write("Held-out URLs from the external test set (Hannousse & Yahiouche, 2021). "
                 "The model never saw them in training or tuning.")
        if not EXTERNAL_TEST.exists():
            st.info("The external test set (`data/external/test.csv`) is not on this computer: it is not stored on "
                    "GitHub. To prepare it, run `python -m src.external_data` from the project root (it needs "
                    "`data/processed/cleaned_urls.csv` from notebooks 01–02, and it downloads the public dataset "
                    "files once if `data/external/raw/` is empty), then reload this page. The other two tabs work "
                    "without it.")
            return
        n = st.slider("How many", 10, 200, 25, step=5)
        if st.button("Score a random sample"):
            test = pd.read_csv(EXTERNAL_TEST).sample(n)
            scored = score_many(test["url"])
            scored["true_label"] = test["is_phishing"].map({1: "phishing", 0: "legitimate"}).to_numpy()
            scored["correct"] = scored["verdict"] == scored["true_label"]
            st.metric("Correct verdicts", f"{scored.correct.mean():.0%}", f"{scored.correct.sum()} of {len(scored)}")
            st.dataframe(scored, use_container_width=True)


if __name__ == "__main__":
    main()
