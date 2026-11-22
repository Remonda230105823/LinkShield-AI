# LinkShield-AI — Phase 1 Release Handover

## 1. Handover Overview

This document summarizes the Phase 1 deliverables prepared by Person 4
and records the current release status.

**Project:** LinkShield-AI  
**Phase:** Phase 1 — Baseline Model  
**Responsible role:** Person 4 — Integration, Business Metric, Report and Presentation

## 2. Main Deliverables

### Documentation
- `README.md`
- `docs/business_metric_assumptions.md`
- `docs/phase1_requirement_traceability.md`
- `docs/dataset_card.md`
- `docs/feature_dictionary.md`
- `docs/problem_market_case.md`

### End-to-End Integration
- `notebooks/LinkShield_Phase1_End_to_End.ipynb`

The notebook downloads the official UCI dataset, cleans the data using
existing project modules, creates the agreed train/test split, verifies
the modelling contract, trains the baseline model, evaluates its
performance, calculates the business metric and saves the results.

### Report and Presentation
- `reports/LinkShield_Phase1_Proposal_and_Baseline.md`
- `presentations/LinkShield_Phase1.pptx`
- `docs/oral_defense_questions.md`
- `docs/phase1_release_checklist.md`
- `docs/contribution_log.md`

## 3. End-to-End Verification Results

The notebook was executed successfully in Google Colab.

A fresh runtime was also tested by Person 4 after disconnecting and
deleting the previous runtime and running the notebook again from
beginning to end.

### Dataset
- Raw rows: 235,795
- Clean rows: 235,356
- Removed duplicate rows: 439
- Quarantined rows: 0
- Training rows: 188,284
- Test rows: 47,072

### Model
- Algorithm: Logistic Regression
- Random state: 42
- Cross-validation: 5 folds on training data only
- Training converged successfully.
- No convergence warnings.

### Held-out Test Results

| Metric | Result |
|---|---:|
| Precision | 99.9950% |
| Recall | 99.5324% |
| F1-score | 99.7632% |
| Accuracy | 99.7982% |
| ROC-AUC | 99.8864% |

### Confusion Matrix

| | Predicted Legitimate | Predicted Phishing |
|---|---:|---:|
| Actual Legitimate | 26,969 | 1 |
| Actual Phishing | 94 | 20,008 |

## 4. Business Metric

The business metric estimates analyst review time per 10,000 screened
URLs using the test-set class distribution.

- Estimated alerts: 4,250.7
- False alarms: 0.2
- Missed phishing URLs: 20.0
- Estimated review time:
  - 1 minute per alert: 70.85 hours
  - 3 minutes per alert: 212.54 hours
  - 5 minutes per alert: 354.23 hours

The review-time assumptions are illustrative scenarios only.
They are not based on bank interviews or a cited operational study.
The test-set class distribution is a benchmark mix, not real bank traffic.

## 5. Limitations

- Evaluation uses the selected UCI dataset and its benchmark distribution.
- The unseen-hostname subset is part of the same held-out test set,
  not an independent external dataset.
- The model uses lexical URL features and does not visit the destination.
- Test performance does not guarantee equivalent performance in
  real banking or production environments.
- Business review-time estimates are illustrative, not measured savings.
- Further external validation is required before any production use.

## 6. Remaining Release Actions

The following actions are still required:

1. Commit and push the 2026-11-18 fixes (Section 9).
2. ~~A teammate who did not write the end-to-end notebook runs it in a fresh Google Colab runtime.~~ Done 2026-11-18 by Person 3 — same metrics (see Section 9).
3. Each member confirms their row in `docs/contribution_log.md` and commits from their own account.
4. Rehearse the talk to 10 minutes with all four speakers.
5. All members review and approve.

## 7. GitHub Repository and Status

**GitHub repository:** https://github.com/Remonda230105823/LinkShield-AI

- Branch: `master`
- Remote branch: `origin/main`
- Latest commit on GitHub `main`: `45ee6ae` — `Update Phase 1 presentation` (2026-11-17).
- Local `master` and GitHub `main` point to the same commit; everything up to `45ee6ae` is pushed.
- The 2026-11-18 fixes in Section 9 are not yet committed.

## 8. Release Decision

**Status: Prepared - Pending Final Release Verification**

The Phase 1 report, presentation, documentation and end-to-end notebook have been prepared. Person 4's fresh-runtime test passed.

All work up to commit `45ee6ae` is published on GitHub. The 2026-11-18 fixes in
Section 9 still need to be committed and pushed.

Final release remains subject to a teammate's Colab reproduction, each member
committing from their own account, a timed rehearsal and team approval. The
10–15 page report is a Phase 2 deliverable and is not claimed here.

## 9. Final check and fixes (2026-11-18, Person 3)

Person 3 cloned the repository fresh from GitHub (`45ee6ae`) and ran everything
as a new teammate would.

**Result before fixes:** 76 tests passed; notebook 01 and the end-to-end
notebook ran cleanly with the same metrics; **notebooks 02 and 03 failed**
because `data/processed/*.csv` is now git-ignored and notebook 02 did not create
those files.

**Fixes (files only — to be committed by the team):**

| File | Change |
|---|---|
| `notebooks/02_feature_pipeline.ipynb` | Writes `data/processed/cleaned_urls.csv`, `train.csv` and `test.csv` when they are missing; compares them when present. |
| `docs/oral_defense_questions.md` | New — required by handbook Task 10. |
| `docs/contribution_log.md` | New — who did what; all commits so far are from Person 4's account. |
| `docs/phase1_requirement_traceability.md` | Rewritten with owner, evidence, status, reviewer and notes for every Phase 1 requirement. |
| `reports/LinkShield_Phase1_Proposal_and_Baseline.md` | Expanded to the handbook's sections: EDA, cleaning, features, split and leakage, ethics, Phase 2 plan and risks, references. |
| `README.md` | Repository tree lists all files (including `url_features.py`); run order, Colab steps, results and limitations added; stale "Next Steps for Person 4" removed. |
| `presentations/LinkShield_Phase1.pptx` | Slide 7 now shows precision, recall and F1 with key observations; new slides for leakage controls, the dataset caveat, and the Phase 2 plan and risks. |
| `docs/phase1_release_checklist.md`, this file | Push status corrected (everything to `45ee6ae` is pushed); evidence added per item. |

**Independent Colab run (2026-11-18):** Person 3 opened the end-to-end notebook from GitHub in a fresh Google Colab runtime, cloned the repository in the first cell and ran all cells with no errors: TN 26,969 · FP 1 · FN 94 · TP 20,008; precision 0.999950, recall 0.995324, F1 0.997632, accuracy 0.997982, ROC-AUC 0.998864 — identical to every local run.

**Result after fixes:** fresh clone + fixes — 76 tests pass; notebooks 01 → 02 →
03 and the end-to-end notebook all run top to bottom with no errors and the same
metrics.
