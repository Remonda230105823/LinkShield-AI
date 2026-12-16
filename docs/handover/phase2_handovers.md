# Phase 2 Handovers

One section per member: what they delivered, how to run it, the result to quote, and what to be ready to explain in the oral. Every number comes from the files named; re-running the commands reproduces them (seed 42 everywhere).

Run order from a fresh clone (after `pip install -r requirements.txt`, and notebooks 01–02 or `LinkShield_Phase2_End_to_End.ipynb` to rebuild PhiUSIIL):

```bash
python -m src.external_data
python -m src.train_models
python -m src.drift
python -m src.explain
python -m src.robustness
```

---

## Person 1 — Omar Abdelaziz: external data, drift test, business case

**Delivered:** `src/external_data.py`, `src/drift.py`, `notebooks/04_external_data_drift.ipynb`, `docs/dataset_card_external.md`, `reports/external_data_summary.json`, `reports/phase2/drift_results.json`, `reports/phase2/drift_f1.png`, report sections 2, 12, 14.

**Result:** the second dataset (Hannousse & Yahiouche 2021, CC BY 4.0): 11,430 → 11,384 URLs after cleaning and removing 44 URLs also in PhiUSIIL; split 9,107 / 2,277. Its legitimate URLs have a path 61.3% of the time (PhiUSIIL: 0%).

Drift (F1 at 0.50): every model trained on PhiUSIIL only scores about 0.998 on PhiUSIIL but **0.66** on the external test set. Trained with the external data, HistGradientBoosting reaches **0.90**.

**Be ready to explain:** why PhiUSIIL alone could not show a real gain; why overlapping URLs were removed; what drift means and why the PhiUSIIL-only models flag almost every legitimate deep link; deployment cost drivers; the ethics statement.

## Person 2 — Kevin Wael: SHAP and the evasion test

**Delivered:** `src/explain.py` (including `explain_url()` used by the demo), `src/robustness.py`, `notebooks/05_explainability_robustness.ipynb`, `reports/phase2/shap_*.png`, `reports/phase2/shap_results.json`, `reports/phase2/robustness_*.png`, `reports/phase2/robustness_results.json`.

**Result:** SHAP (TreeExplainer) on 2,000 test URLs: the top features are `has_https`, `has_www`, `num_digits`, `path_length`, `domain_length`. One false negative and one false positive are explained on each test set, plus all 26 missed phishing URLs in the external test set.

Evasion (recall on rewritten phishing URLs, external test): lengthening, percent-encoding and subdomain padding barely matter. Disguising the link as a bare `https://www.` home page drops recall to **0.23** for the final model and **0.15** for the Phase 1 baseline.

**Be ready to explain:** what a SHAP value is; why https and www dominate; the FN and FP examples; why the "combined" rewrite works; that the rewrites are offline string edits on held-out data.

## Person 3 — Seif Badreldin: models, comparison, threshold

**Delivered:** `src/train_models.py`, `notebooks/06_model_comparison.ipynb`, `reports/phase2/model_comparison.csv`, `reports/phase2/model_results.json`, `reports/phase2/threshold_cost.png`, `reports/phase2/confusion_matrix_final_*.png`, `artifacts/linkshield_final_model.joblib` + `.json`.

**Result:** three algorithms tuned by 5-fold CV on training data only:

| Model | Best settings | CV F1 |
|---|---|---|
| Logistic Regression | C = 0.1 | 0.837 |
| Random Forest | max_depth 20, min_samples_leaf 1 | 0.967 |
| HistGradientBoosting (final) | learning_rate 0.1, max_leaf_nodes 63 | 0.966 |

Final model: HistGradientBoosting at threshold **0.16**. The threshold minimises FN × 10 + FP × 1 on out-of-fold training predictions; the cost ratio is an assumption.

External test F1: **0.858**, against 0.665 for the Phase 1 baseline (0.900 at threshold 0.50). PhiUSIIL test F1: 0.994.

**Be ready to explain:** why these three models; why tuning used CV on training data only; why the external rows carry half the weight; how the threshold was chosen and why it is low (10:1 cost ratio, see the sensitivity table); why the comparison is honest (the same splits, each test set scored once).

## Person 4 — Remonda Louis: demo, integration, report, slides

**Delivered:** `app/streamlit_app.py`, `notebooks/LinkShield_Phase2_End_to_End.ipynb`, `reports/LinkShield_AI_Final_Report.docx` (built by `reports/build_final_report.py`), `presentations/LinkShield_Phase2.pptx`, README Phase 2 section, `docs/phase2_*.md`, `tests/test_phase2.py`.

**Result:** the demo scores a pasted URL with the final model at 0.16 and shows the top three SHAP reasons. It also scores a CSV and a random sample of unseen external test URLs against their true labels. The URL is never opened. An automated test (Streamlit AppTest) scores a URL end to end.

**Be ready to explain:** how to run the demo; why it never opens the URL; what "unseen data" means here; how the end-to-end notebook reproduces everything in Colab.

---

**Not yet done (people only):** each member commits their own part from their own GitHub account; a teammate who did not write it runs the Phase 2 end-to-end notebook in a fresh Colab runtime; the talk is rehearsed to 10 minutes.
