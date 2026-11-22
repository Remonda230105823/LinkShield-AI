# LinkShield-AI — Phase 1 Release Checklist

Each ticked item names its evidence. Last updated 2026-11-18 after Person 3's
fresh-clone check (see `docs/handover/phase1_release.md`, Section 9).

## 1. Repository and documentation
- [x] Repository structure follows handbook Section 6.2 — repository tree in `README.md`.
- [x] README: problem, customer, dataset, licence, label mapping, features, algorithm, structure, Colab use, run order, results, limitations, safety — `README.md` §1–12.
- [x] `requirements.txt` and `.gitignore` (raw and processed CSVs excluded) — repository root.
- [x] Dataset card, manifest and data instructions — `docs/dataset_card.md`, `data/manifest.json`, `data/README.md`.
- [x] Feature dictionary, including why domain age is excluded — `docs/feature_dictionary.md`.
- [x] Problem and market case — `docs/problem_market_case.md`.
- [x] Requirement traceability with owner, evidence, status and reviewer — `docs/phase1_requirement_traceability.md`.
- [x] Business metric assumptions labelled illustrative — `docs/business_metric_assumptions.md`.
- [x] Oral-defense questions for all four members — `docs/oral_defense_questions.md`.
- [x] One-page proposal with customer, problem, success metric and team roles — `docs/phase1_proposal_one_page.md`.
- [x] Contribution log with all four names and roles — `docs/contribution_log.md`.

## 2. End-to-end integration
- [x] End-to-end notebook downloads from UCI and reuses the source modules — `notebooks/LinkShield_Phase1_End_to_End.ipynb`.
- [x] Step notebooks 01 → 02 → 03 run on a fresh clone (notebook 02 now writes the processed CSVs that are not on GitHub).
- [x] Stratified 80/20 split, seed 42; contract checks pass; 0 URL overlap.
- [x] Logistic Regression trained on training data only; evaluated once on the test set at threshold 0.50.
- [x] Confusion matrix, precision, recall, F1 saved — `reports/phase1_baseline_metrics.json`, `reports/phase1_confusion_matrix.png`.
- [x] Business metric computed from the measured confusion matrix.

## 3. Testing and validation
- [x] 76 unit tests pass (fresh clone, 2026-11-18).
- [x] Fresh Google Colab run of the end-to-end notebook by Person 4 (2026-11-17).
- [x] Fresh local clone run of all four notebooks by Person 3, who did not write the end-to-end notebook (2026-11-18) — same metrics.
- [x] Fresh Google Colab run by Person 3 (Seif Badreldin), who did not write the notebook, on 2026-11-18: notebook opened from GitHub `main` (`45ee6ae`), repository cloned in the first cell, all cells run with no errors; TN 26,969 · FP 1 · FN 94 · TP 20,008, precision 0.999950, recall 0.995324, F1 0.997632 — identical to the local runs (handbook Task 7).

## 4. Report and presentation
- [x] Phase 1 report with the handbook sections, measured numbers only — `reports/LinkShield_Phase1_Proposal_and_Baseline.md`.
- [x] Presentation with metrics, dataset caveat, leakage controls and Phase 2 plan with risks — `presentations/LinkShield_Phase1.pptx`.
- [x] Model limitations and the dataset caveat stated in README, report, notes and slides.
- [ ] Talk rehearsed and timed to 10 minutes with all four speakers.
- [x] 10–15 page final report: correctly **not** claimed — it is a Phase 2 deliverable.

## 5. Final release and handover
- [ ] Every member confirms their row in `docs/contribution_log.md` and commits from their own GitHub account.
- [ ] All four members review and approve the Phase 1 deliverables.
- [ ] The 2026-11-18 fixes committed and pushed to GitHub.
- [x] GitHub repository is public — https://github.com/Remonda230105823/LinkShield-AI (commit `45ee6ae` pushed 2026-11-17).

## Release status

**Ready for team review.** All Phase 1 technical requirements are met and
verified from a fresh clone. Open before submission: commit and push the
2026-11-18 fixes, each member's own commit, a timed rehearsal, and team approval.
