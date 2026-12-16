# Phase 2 Requirement Traceability

Every Phase 2 requirement from the brief, the marking scheme and the shared rules, with its owner and evidence.

**Status:** *Verified* = the code was run and produced the evidence named. *Open* = still needs a person.

**Verification:** 2026-12-13, all Phase 2 scripts and notebooks 04, 05, 06 and the Phase 2 end-to-end notebook ran top to bottom without errors, and the full test suite passes.

## Marking scheme — Phase 2 (12 marks)

| # | Requirement | Owner | Evidence | Status | Notes |
|---|---|---|---|---|---|
| 1 | At least 3 algorithms compared | P3 | `src/train_models.py`, `reports/phase2/model_comparison.csv` | Verified | Logistic Regression, Random Forest, HistGradientBoosting |
| 2 | Cross-validated tuning (training data only) | P3 | `reports/phase2/model_results.json` → `cv` | Verified | 5-fold stratified grid search on a training subsample of 49,107 rows; refitted on all training data |
| 3 | Measurable gain over the baseline | P3, P1 | Report §7, `drift_f1.png` | Verified | External test F1 0.665 (baseline) → 0.858 (final), 0.900 at 0.50 |
| 4 | Threshold chosen for the business cost | P3 | `threshold_cost.png`, `model_results.json` → `threshold` | Verified | 0.16 minimises FN×10 + FP×1 on out-of-fold training predictions; sensitivity for 1, 5, 20, 50 |
| 5 | SHAP or LIME explanation | P2 | `src/explain.py`, `shap_global.png` | Verified | SHAP TreeExplainer |
| 6 | One adversarial or drift test | P2, P1 | `robustness_results.json`, `drift_results.json` | Verified | Both: evasion (6 rewrites) and drift (external data) |
| 7 | Working demo on unseen data | P4 | `app/streamlit_app.py`, `tests/test_phase2.py`, `demo_screenshot.png` | Verified | Scores pasted URLs, CSVs and held-out external URLs |
| 8 | Report: write-up, limitations, deployment and cost, ethics | P4, all | `reports/LinkShield_AI_Final_Report.docx` | Verified | §12 deployment and cost, §13 limitations, §14 ethics |
| 9 | Oral: each member answers on their own part | All | `docs/oral_defense_questions_phase2.md` | Open | Rehearse |
| 10 | Commit history matches the claimed work | All | `docs/contribution_log.md` | Open | Each member commits their own part from their own account |

## Project 1 brief — Phase 2

| # | Requirement | Owner | Evidence | Status |
|---|---|---|---|---|
| 11 | Tuned ensemble | P3 | Random Forest and HistGradientBoosting, both tuned | Verified |
| 12 | SHAP on missed phishing URLs | P2 | `shap_results.json` → `missed_phishing_external` (all 26) | Verified |
| 13 | Evasion test: attacker lengthens or obfuscates URLs | P2 | `lengthen_path`, `percent_encode`, `subdomain_pad`, `add_https_www`, `bare_landing`, `combined` | Verified |
| 14 | Flask or Streamlit demo that scores a pasted URL | P4 | `app/streamlit_app.py` | Verified |
| 15 | Low false-positive cut-off (pipeline diagram) | P3 | Threshold sensitivity table; at a 1:1 cost ratio the threshold is 0.63 | Verified |

## Shared rules

| # | Requirement | Evidence | Status |
|---|---|---|---|
| 16 | Public datasets, source and licence cited | `docs/dataset_card.md`, `docs/dataset_card_external.md` (both CC BY 4.0) | Verified |
| 17 | One Pipeline per model, split before fit, fixed seed | `model_pipeline()`, `full_pipeline()`; seed 42 | Verified |
| 18 | Documented leakage check | `load_all_splits()` asserts no train URL in any test set; external URLs in PhiUSIIL removed | Verified |
| 19 | Every model choice justified in the report | Report §6, `ModelSpec.why` | Verified |
| 20 | Precision, recall, F1, confusion matrix and a business metric for the final model | Report §7–8, `confusion_matrix_final_*.png`, analyst hours | Verified |
| 21 | SHAP for at least one FN and one FP | `shap_false_negative_*.png`, `shap_false_positive_*.png` | Verified |
| 22 | Colab notebook | `notebooks/LinkShield_Phase2_End_to_End.ipynb` (clones the repo in Colab) | Verified locally; Colab run by a teammate is open |
| 23 | GitHub repo with README | `README.md` Phase 2 section | Verified |
| 24 | 10-minute talk | `presentations/LinkShield_Phase2.pptx` | Verified; rehearsal is open |
| 25 | Individual contribution log | `docs/contribution_log.md` | Verified; each member's own commit is open |
| 26 | Stretch: email-body TF-IDF, character-level CNN | — | Not done (optional) |
