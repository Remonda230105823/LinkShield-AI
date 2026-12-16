"""
Unit tests for the Phase 2 code (all four members).

Small, offline tests: they use synthetic inert URL strings and never touch
the network. Tests that need the trained Phase 2 artifacts skip themselves
until ``python -m src.train_models`` has been run.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import external_data as ed
from src import robustness as rb
from src import train_models as tm

ROOT = Path(__file__).resolve().parents[1]
HAVE_FINAL = (ROOT / tm.FINAL_MODEL).exists() and (ROOT / tm.FINAL_META).exists()


# ---------------------------------------------------------------- Person 1

def test_external_label_mapping():
    assert ed.LABEL_MAP == {"phishing": 1, "legitimate": 0}


def test_remove_phiusiil_overlap_uses_normalized_urls():
    ext = pd.DataFrame({"url": ["HTTP://Example.COM:80/a", "https://new.example.org/x"], "is_phishing": [0, 1]})
    kept, removed = ed.remove_phiusiil_overlap(ext, pd.Series(["http://example.com/a"]))
    assert removed == 1
    assert kept["url"].tolist() == ["https://new.example.org/x"]


def test_url_shape_shares():
    s = ed._shares(pd.Series(["https://www.a.com", "http://b.org/path/x"]))
    assert s["https"] == 0.5 and s["www"] == 0.5 and s["path_beyond_slash"] == 0.5


# ---------------------------------------------------------------- Person 3

def test_three_model_families():
    names = [s.name for s in tm.build_model_specs(fast=True)]
    assert names == ["LogisticRegression", "RandomForest", "HistGradientBoosting"]
    for spec in tm.build_model_specs(fast=True):
        assert spec.param_grid, f"{spec.name} must be tuned"
        assert spec.why


def test_model_pipeline_keeps_learning_inside():
    pipe = tm.model_pipeline(tm.build_model_specs(fast=True)[0].estimator)
    assert [n for n, _ in pipe.steps] == ["preprocessor", "classifier"]
    full = tm.full_pipeline(pipe)
    assert [n for n, _ in full.steps] == ["url_features", "preprocessor", "classifier"]


def test_source_weights_give_each_source_half():
    src = pd.Series(["phiusiil"] * 90 + ["external"] * 10)
    w = tm.source_weights(src)
    assert w[:90].sum() == pytest.approx(w[90:].sum())
    assert w.mean() == pytest.approx(1.0)


def test_expected_cost_and_threshold_choice():
    y = np.array([0, 0, 0, 1, 1])
    p = np.array([0.1, 0.2, 0.6, 0.4, 0.9])
    # at 0.5: FP=1 (0.6), FN=1 (0.4) -> 1*1 + 1*10
    assert tm.expected_cost(y, p, 0.5) == 11
    thr, costs = tm.choose_threshold(y, p, grid=np.array([0.3, 0.5, 0.7]))
    assert thr == 0.3 and min(costs) == 1          # FN=0, FP=1


def test_metrics_and_business_hours():
    y = np.array([0, 0, 1, 1])
    m = tm.metrics_at(y, np.array([0.1, 0.8, 0.9, 0.2]), 0.5)
    assert (m["tn"], m["fp"], m["fn"], m["tp"]) == (1, 1, 1, 1)
    h = tm.analyst_hours(m)
    assert h["alerts_per_10k"] == pytest.approx(5000)
    assert h["hours_3min"] == pytest.approx(5000 * 3 / 60)


def test_trivial_rule():
    p = tm.trivial_rule_proba(pd.Series(["https://www.example.com", "http://example.com/login"]))
    assert p.tolist() == [0.0, 1.0]


# ---------------------------------------------------------------- Person 2

def test_transforms_are_offline_string_edits():
    url = "http://login-check.example.net/account/verify.php?id=7"
    assert rb.add_https_www(url).startswith("https://www.login-check.example.net/")
    assert rb.bare_landing(url) == "http://login-check.example.net"
    assert rb.combined(url) == "https://www.login-check.example.net"
    assert "%" in rb.percent_encode(url) and "example.net" in rb.percent_encode(url)
    assert rb.subdomain_pad(url).startswith("http://secure.account.service.login-check")
    assert len(rb.lengthen_path(url)) > len(url)


def test_transforms_leave_ip_hosts_alone():
    assert rb.add_https_www("http://192.0.2.10/x") == "https://192.0.2.10/x"
    assert rb.subdomain_pad("http://192.0.2.10/x") == "http://192.0.2.10/x"


def test_transform_list_covers_brief():
    assert {"lengthen_path", "percent_encode", "original", "combined"} <= set(rb.TRANSFORMS)


def test_explain_name_cleaning_and_reasons():
    from src.explain import _clean_name, reasons_for

    assert _clean_name("num__url_length") == "url_length"
    assert _clean_name("cat__tld_com") == "tld = com"
    assert _clean_name("cat__tld_infrequent_sklearn") == "tld = other (rare)"
    raw = pd.Series({"url_length": 80, "has_https": 0})
    r = reasons_for(raw, np.array([0.2, -1.5, 0.9]), ["url_length", "has_https", "tld = xyz"], top_k=2)
    assert [x["feature"] for x in r] == ["has_https", "tld = xyz"]
    assert r[0]["direction"] == "towards legitimate"


@pytest.mark.skipif(not HAVE_FINAL, reason="run `python -m src.train_models` first")
def test_explain_url_on_final_model():
    from src.explain import explain_url

    res = explain_url("https://www.example.com/about/team")
    assert 0.0 <= res["phishing_score"] <= 1.0
    assert res["verdict"] in {"phishing", "legitimate"}
    assert len(res["reasons"]) == 3


# ---------------------------------------------------------------- Person 4

def test_demo_input_validation():
    import importlib.util

    spec = importlib.util.spec_from_file_location("demo", ROOT / "app" / "streamlit_app.py")
    demo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(demo)
    assert demo.validate_url("")[0] is False
    assert demo.validate_url("not a url")[0] is False
    assert demo.validate_url("localhost")[0] is False
    assert demo.validate_url("x" * 3000 + ".com")[0] is False
    assert demo.validate_url("  https://www.example.com/a  ") == (True, "https://www.example.com/a")
    assert demo.validate_url("192.0.2.10/admin")[0] is True


@pytest.mark.skipif(not HAVE_FINAL, reason="run `python -m src.train_models` first")
def test_demo_scores_a_url_end_to_end():
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(ROOT / "app" / "streamlit_app.py"), default_timeout=120)
    at.run()
    assert not at.exception
    at.text_input[0].input("https://www.example.com/about/team")
    at.button[0].click()
    at.run()
    assert not at.exception
    shown = " ".join(m.value for m in list(at.success) + list(at.error))
    assert "risk score" in shown
