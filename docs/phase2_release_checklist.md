# LinkShield AI — Phase 2 Release Checklist

Last updated 2026-12-16 (audit fixes: demo input handling, README, pinned versions, report and slide corrections).

## Requirements (12 marks)
- [x] 3 algorithms tuned by cross-validation on training data, comparison table — `reports/phase2/model_comparison.csv`
- [x] Measurable gain over the baseline — external test F1 0.665 → 0.858 (report §7)
- [x] Threshold chosen for a stated business cost — 0.16 for FN×10 + FP×1, with sensitivity (report §8)
- [x] SHAP explanation of at least one FN and one FP, and of missed phishing URLs — `reports/phase2/shap_*`
- [x] Robustness: evasion test and drift test — `reports/phase2/robustness_*`, `drift_*`
- [x] Working demo on unseen data — `app/streamlit_app.py`, end-to-end test in `tests/test_phase2.py`
- [x] Report 10–15 pages with limitations, deployment and cost, ethics — `reports/LinkShield_AI_Final_Report.docx`
- [x] 10-minute presentation — `presentations/LinkShield_Phase2.pptx`
- [x] Contribution log and oral questions — `docs/contribution_log.md`, `docs/oral_defense_questions_phase2.md`

## Verification
- [x] All unit tests pass (`python -m pytest tests`) — on 2026-12-13, before the 2026-12-16 demo fixes
- [ ] All 92 tests re-run after the 2026-12-16 demo fixes, with `streamlit` and `shap` installed (on 2026-12-16, 89 passed; the 3 tests that need those packages could not run on the auditing machine)
- [ ] The Streamlit demo opened and checked by hand after the 2026-12-16 fixes (paste a URL, a defanged URL, a CSV with an empty and an invalid row, the unseen-URLs tab)
- [x] Notebooks 04, 05, 06 and the Phase 2 end-to-end notebook run top to bottom without errors (local)
- [ ] Phase 2 end-to-end notebook run in a fresh Google Colab runtime by a teammate who did not write it
- [ ] Each member confirms their row in `docs/contribution_log.md` and commits their own Phase 2 files from their own account
- [ ] Remonda adds Omar, Kevin and Seif as collaborators (needed for the commits above)
- [ ] Talk rehearsed to 10 minutes with all four speakers (the speaker notes hold a suggested plan of 9 min 40 s; speakers for slides without a "Person N" in the title are still to be agreed)
- [ ] All four members approve the release

## Open actions — exact steps

Status on 2026-12-16: no Phase 2 file is committed yet, and Omar and Kevin have no commits (see `docs/contribution_log.md`, "Git state").

1. **Remonda:** on GitHub, open the repository → Settings → Collaborators, and add Omar, Kevin and Seif.
2. **Each member, from their own GitHub account, one member at a time:**
   1. Get the latest version first (`git pull`), so commits do not conflict.
   2. Stage only your own Phase 2 files, as listed under "Delivered" for you in `docs/handover/phase2_handovers.md` (for example `git add src/external_data.py src/drift.py ...`).
   3. Tick your own Phase 2 row in `docs/contribution_log.md` and stage it too.
   4. `git commit -m "P<n>: <your Phase 2 work>"`, then `git push`.
   5. The team decides who commits any Phase 2 file that no one's "Delivered" list names (for example `requirements.txt`, `.gitignore`, `src/preprocessing.py`, the demo screenshots in `reports/phase2/`); `git status` shows what is still uncommitted.
3. **Commit:** `artifacts/linkshield_final_model.joblib` and `artifacts/linkshield_final_model.json`, because the demo loads them. **Do not commit** the ignored files `data/external/*.csv`, `data/external/raw/` and `reports/phase2/model_*.joblib`; they are rebuilt by `python -m src.external_data` and `python -m src.train_models`.
4. **After everything is pushed:** a teammate who did not write it opens `notebooks/LinkShield_Phase2_End_to_End.ipynb` in a fresh Google Colab runtime, sets `REPO_BRANCH` in the first cell to the branch that was pushed, and runs all cells. Record the result here.
5. **Remonda:** install `streamlit` and `shap`, run `python -m pytest tests`, then open the demo (`streamlit run app/streamlit_app.py`) and check it by hand (items above).
6. **Remonda:** open `reports/LinkShield_AI_Final_Report.pdf` and check the page layout (re-exported from Word on 2026-12-16, 12 pages).
7. **All four:** rehearse the talk with a timer, then approve the release.
