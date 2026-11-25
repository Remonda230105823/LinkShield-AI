# Individual Contribution Log — Phase 1

The marking scheme checks that each member's commit history matches the work
they claim. In this repository all commits so far were made from Person 4's
GitHub account, including the first import of Persons 1–3's work
(`1c90071 Initial project handover from Persons 1-3`). This log records who did
what so the history can be read correctly.

**Action for the team:** each member should confirm their own row and commit a
change from their **own** GitHub account (for example, signing their row below).
Do not rewrite the existing history.

| Role | Member | Owned work | Main files | Confirmed by member |
|---|---|---|---|---|
| Person 1 — research, dataset, EDA | Omar Abdelaziz | Problem and market case, dataset choice and licence, data audit and EDA, manifest | `docs/problem_market_case.md`, `docs/dataset_card.md`, `data/manifest.json`, `notebooks/01_data_audit_eda.ipynb`, `reports/eda_*` | ☐ |
| Person 2 — cleaning, features, split | Kevin Wael | Cleaning and de-duplication, 25 URL features, preprocessing, stratified split, leakage audit, unit tests | `src/data_cleaning.py`, `src/url_features.py`, `src/preprocessing.py`, `tests/test_url_features.py`, `tests/test_data_cleaning.py`, `notebooks/02_feature_pipeline.ipynb`, `reports/leakage_check.md`, `reports/data_quality_summary.json`, `artifacts/split_manifest.json` | ☐ |
| Person 3 — baseline model | Seif Badreldin | Logistic Regression baseline, evaluation, interpretation, final pre-handover checks of Persons 1–3's work | `src/train_baseline.py`, `tests/test_train_baseline.py`, `notebooks/03_baseline_model.ipynb`, `reports/phase1_baseline_*`, `reports/phase1_confusion_matrix.png`, `artifacts/linkshield_logreg_baseline.joblib`, `docs/handover/person3_to_person4.md`, `data/README.md` | ☑ Seif Badreldin (SeifBadreldin), 2026-11-25 |
| Person 4 — integration and delivery | Remonda Louis | GitHub repository, README, business metric, end-to-end notebook, report, presentation, traceability, release checklist | `README.md`, `docs/business_metric_assumptions.md`, `docs/phase1_requirement_traceability.md`, `docs/phase1_release_checklist.md`, `docs/handover/phase1_release.md`, `notebooks/LinkShield_Phase1_End_to_End.ipynb`, `reports/LinkShield_Phase1_Proposal_and_Baseline.md`, `presentations/LinkShield_Phase1.pptx` | ☐ |

Roles confirmed by the team on 2026-11-18: Person 1 Omar Abdelaziz, Person 2
Kevin Wael, Person 3 Seif Badreldin, Person 4 Remonda Louis.

## Final check before submission (2026-11-18)

Person 3 re-checked the integrated repository from a fresh clone and fixed the
issues listed in `docs/handover/phase1_release.md`, Section 9. Those changes were
handed to Person 4 as files, not committed, so that they can be committed from
the right account.
