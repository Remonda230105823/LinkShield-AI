# Phase 1 Requirement Traceability

Maps every Phase 1 requirement from the project brief and marking scheme to its
owner, evidence, status and reviewer.

**Status values:** *Verified* = a reviewer opened the file or ran the code and it
does what the requirement says. *In progress* = exists but something is still
open. *Not started* = missing.

**Verification run:** 2026-11-18, by Person 3, on a fresh clone of the GitHub
repository (commit `45ee6ae` plus the fixes listed in
`docs/handover/phase1_release.md`, Section 9): 76 unit tests passed; notebooks
01 → 02 → 03 and the end-to-end notebook ran top to bottom with no errors,
downloading the dataset from UCI. Same metrics in every run.

## Marking scheme — Phase 1 (8 marks)

| # | Requirement | Owner | Evidence | Status | Reviewer | Notes / limitations |
|---|---|---|---|---|---|---|
| 1 | Named customer | P1, P4 | `docs/problem_market_case.md` | Verified | P3 | Retail bank security operations / email-security team. No real bank is named or interviewed. |
| 2 | Cost of the threat, why AI helps | P1, P4 | `docs/problem_market_case.md`, `docs/business_metric_assumptions.md` | Verified | P3 | Threat cost described qualitatively; no fraud-loss figure invented. |
| 3 | Success metric defined up front | P1 | `docs/problem_market_case.md` (recall primary; precision, F1; analyst-hours proxy; threshold 0.50) | Verified | P3 | Written before training. |
| 4 | Dataset source and licence | P1 | `docs/dataset_card.md`, `data/manifest.json`, `data/README.md` | Verified | P3 | UCI ID 967; CC BY 4.0 confirmed on the UCI page 2026-11-16. |
| 5 | EDA | P1 | `notebooks/01_data_audit_eda.ipynb`, `reports/eda_summary.json`, `reports/eda_*.png`, `reports/eda_observations.md` | Verified | P3 | Descriptive only. |
| 6 | Cleaning | P2 | `src/data_cleaning.py`, `reports/data_quality_summary.json` | Verified | P3 | 235,795 → 235,356 rows; 439 duplicates; 0 label conflicts. |
| 7 | Encoding and scaling | P2 | `src/preprocessing.py` | Verified | P3 | `StandardScaler` and `OneHotEncoder(handle_unknown="ignore")` inside the Pipeline. |
| 8 | Split before fit | P2 | `notebooks/02_feature_pipeline.ipynb`, `artifacts/split_manifest.json` | Verified | P3 | Stratified 80/20, seed 42. |
| 9 | Class-imbalance handling | P3 | `src/train_baseline.py`, `reports/phase1_baseline_metrics.json` | Verified | P4 | `class_weight="balanced"`; no SMOTE. |
| 10 | One Pipeline per model | P2, P3 | `src/train_baseline.py::build_baseline_pipeline`, `artifacts/linkshield_logreg_baseline.joblib` | Verified | P4 | Feature extractor, preprocessing and classifier in one object. |
| 11 | Leakage check | P2 | `reports/leakage_check.md` | Verified | P3 | 0 URL overlap; hostname overlap (7.96% of test rows) reported as a limitation. |
| 12 | Working baseline | P3 | `src/train_baseline.py`, `notebooks/03_baseline_model.ipynb` | Verified | P4 | Converged in 17 iterations, no warnings. |
| 13 | Confusion matrix | P3 | `reports/phase1_confusion_matrix.png`, metrics JSON | Verified | P4 | TN 26,969 · FP 1 · FN 94 · TP 20,008; label order [0, 1]. |
| 14 | Precision, recall, F1 | P3 | `reports/phase1_baseline_metrics.json`, `reports/phase1_baseline_notes.md` | Verified | P4 | 0.99995 / 0.99532 / 0.99763 at threshold 0.50. |
| 15 | Justified metric choice (not accuracy alone) | P1, P3 | `docs/problem_market_case.md`, `reports/phase1_baseline_notes.md` §3 | Verified | P4 | Accuracy reported as supplementary only. |

## Phase 1 checklist (brief)

| # | Requirement | Owner | Evidence | Status | Reviewer | Notes / limitations |
|---|---|---|---|---|---|---|
| 16 | One-page proposal: customer, problem, success metric, team roles | P1, P4 | `docs/phase1_proposal_one_page.md`, `reports/LinkShield_Phase1_Proposal_and_Baseline.md` §1–3 and §15 | Verified | P3 | Roles: P1 Omar Abdelaziz, P2 Kevin Wael, P3 Seif Badreldin, P4 Remonda Louis. |
| 17 | Dataset downloaded, licence noted, EDA notebook | P1 | rows 4–5 | Verified | P3 | — |
| 18 | Preprocessing Pipeline with split before fit and a leakage check | P2 | rows 6–11 | Verified | P3 | — |
| 19 | Baseline with confusion matrix, precision, recall, F1 | P3 | rows 12–14 | Verified | P4 | — |
| 20a | Brief: URL feature extraction (length, special characters, domain age, TLD, entropy), cleaned dataset, baseline F1 | P2, P3 | `src/url_features.py`, `docs/feature_dictionary.md`, `data/processed/` (built by notebook 02), metrics JSON | Verified | P3 | Length, special characters, TLD and entropy are implemented. **Domain age is deliberately excluded** — it needs WHOIS/RDAP lookups a pasted URL does not contain; the reason is documented in the feature dictionary and proposal. |
| 20 | 10-minute talk with a plan and risks for Phase 2 | All, P4 | `presentations/LinkShield_Phase1.pptx` | In progress | P3 | Slides cover metrics, dataset caveat, leakage controls and a Phase 2 plan with risks. Not yet rehearsed and timed by all four speakers. |

## Shared requirements (every project)

| # | Requirement | Owner | Evidence | Status | Reviewer | Notes / limitations |
|---|---|---|---|---|---|---|
| 21 | Public dataset, source and licence cited | P1 | row 4 | Verified | P3 | — |
| 22 | Fixed random seed | P2, P3 | `artifacts/split_manifest.json`, metrics JSON | Verified | P3 | Seed 42 everywhere. |
| 23 | One business metric with stated assumptions | P4 | `docs/business_metric_assumptions.md` | Verified | P3 | 1 / 3 / 5 minutes per alert are illustrative scenarios. |
| 24 | Colab notebook runs end to end | P4 | `notebooks/LinkShield_Phase1_End_to_End.ipynb` | Verified | P3 | Fresh Colab run by P4 (2026-11-17); fresh local clone run and fresh Google Colab run by P3, a non-author (2026-11-18) — same metrics. |
| 25 | GitHub repository with README | P4 | `README.md`, https://github.com/Remonda230105823/LinkShield-AI | Verified | P3 | Public repository. |
| 26 | Commit history matches claimed work | All | `docs/contribution_log.md` | In progress | — | All commits so far are from P4's account; each member to commit from their own account. |
| 27 | Oral-defense preparation | P4 | `docs/oral_defense_questions.md` | Verified | P3 | — |

## Phase 2 items (not claimed in Phase 1)

At least three tuned models, a threshold chosen for a business cost, SHAP or
LIME, a robustness test, a working demo on unseen data, and the 10–15 page final
report belong to Phase 2 and are **Not started**.
