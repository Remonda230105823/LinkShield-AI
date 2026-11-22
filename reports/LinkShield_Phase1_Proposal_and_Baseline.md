# LinkShield AI — Phase 1 Proposal and Baseline Report

**Project:** AI Phishing and Malicious URL Detector for Banks
**Phase:** 1 — proposal, dataset, leak-free pipeline and baseline
**Team:** Omar Abdelaziz (P1), Kevin Wael (P2), Seif Badreldin (P3), Remonda Louis (P4)
**Repository:** https://github.com/Remonda230105823/LinkShield-AI

Every number in this report comes from the files named next to it. No Phase 2
result is claimed. The full 10–15 page report is a Phase 2 deliverable; this
document covers the Phase 1 sections.

---

## 1. Executive summary

LinkShield AI scores a URL as phishing or legitimate from the URL text alone,
without visiting it, to help a retail bank's security team decide which
reported links to review first. Phase 1 delivers a documented public dataset, a
leak-free preprocessing pipeline and a Logistic Regression baseline. On the
held-out test set (47,072 URLs) the baseline reaches precision 0.99995, recall
0.99532 and F1 0.99763. These scores are leak-free but mostly reflect how the
dataset was collected: a one-line rule with no machine learning already reaches
F1 0.9885. Phase 2 must therefore test the models on harder, more realistic
legitimate URLs.

## 2. Problem statement

Attackers use deceptive URLs to impersonate banks and other trusted services and
harvest credentials. A newly registered phishing URL is often not yet on any
blocklist, so it can reach customers before it is reported. Bank analysts then
have to review many suspicious links by hand. (`docs/problem_market_case.md`)

## 3. Market case and intended customer

- **Customer:** a retail bank's security operations / email-security team.
- **Workflow:** suspicious links arrive from customer reports and mail filters;
  analysts triage them.
- **Pain:** missed phishing exposes customers; false alarms waste analyst time
  and can block genuine links.
- **Value:** a pre-click risk score that ranks links for review. It is an extra
  signal, not a replacement for existing controls.
- **Success metrics, fixed before training:** phishing **recall** (primary);
  phishing precision and F1 (supporting); analyst review hours per 10,000
  screened URLs (business proxy); threshold 0.50 for the baseline only.

No named bank, interview, fraud-loss figure or analyst salary is claimed.

## 4. Proposed AI solution

```
raw URL text → URLFeatureExtractor (25 lexical features) → ColumnTransformer
(impute → StandardScaler; TLD → OneHotEncoder) → LogisticRegression → risk score
```

All steps are one scikit-learn Pipeline, fitted on training data only. URLs are
never opened, resolved or sent anywhere.

## 5. Dataset source, licence and description

| Item | Value |
|---|---|
| Dataset | PhiUSIIL Phishing URL (Website), UCI Machine Learning Repository, ID 967 |
| Authors / citation | Prasad, A. & Chandra, S. (2024). https://doi.org/10.1016/j.cose.2023.103545 |
| Licence | CC BY 4.0 (confirmed on the UCI page, 2026-11-16) |
| Size | 235,795 rows; 134,850 legitimate, 100,945 phishing |
| Columns used | `URL` and `label` only; the 54 precomputed UCI features are not used |
| Label mapping | UCI `1 = legitimate, 0 = phishing` → project `is_phishing = 1 − label` |

(`docs/dataset_card.md`, `data/manifest.json`)

## 6. EDA findings

(`notebooks/01_data_audit_eda.ipynb`, `reports/eda_summary.json`)

- 0 missing and 0 empty URLs; 425 exact-string duplicates; 0 URLs with
  conflicting labels.
- Class balance: 57.2% legitimate, 42.8% phishing.
- URL length: legitimate mean 27.2 characters (max 58); phishing mean 46.2
  (median 34, max 6,097).
- EDA is descriptive; it does not prove any feature predicts phishing.

## 7. Data cleaning and preprocessing

(`src/data_cleaning.py`, `reports/data_quality_summary.json`)

Schema and label validation → whitespace trimming → conservative URL
normalization for duplicate detection (lower-case scheme and hostname, drop
default ports, keep path and query case) → remove 439 normalized duplicates →
quarantine conflicting-label groups (0 found). Result: **235,356 rows**.
Scaling and one-hot encoding happen inside the Pipeline, after the split.

## 8. URL feature extraction

(`src/url_features.py`, `docs/feature_dictionary.md`)

25 deterministic features from the URL string: lengths (URL, hostname, path,
query, fragment), character counts (dots, hyphens, `@`, `?`, `=`, `%`, `&`,
digits, slashes, special characters), subdomain count, IP-host flag, HTTPS
flag, `www` flag, query/fragment flags, Shannon entropy, suspicious-keyword
count and TLD. Domain age is excluded because it needs WHOIS/RDAP lookups.

## 9. Train/test split and leakage controls

(`artifacts/split_manifest.json`, `reports/leakage_check.md`)

- Stratified 80/20 split, seed 42: **188,284 train / 47,072 test**, 42.70%
  phishing in both.
- 0 exact and 0 normalized URL overlap; no learned step fitted before the split;
  target and precomputed UCI features excluded.
- **Limitation:** 2,046 hostnames (3,745 test rows, 7.96%) also appear in
  training. Re-scoring only test rows with unseen hostnames gives F1 0.9994, so
  this overlap is not what drives the score.

## 10. Logistic Regression baseline

(`src/train_baseline.py`, `notebooks/03_baseline_model.ipynb`)

`class_weight="balanced"`, `max_iter=1000` (converged in 17 iterations),
`random_state=42`, default solver and `C`; no tuning, no SMOTE, threshold 0.50.
5-fold cross-validation on training data only gives F1 0.9977 ± 0.0002, a
stability check from which nothing was selected.

## 11. Metrics and confusion matrix

Held-out test set, 47,072 URLs, threshold 0.50, positive class = phishing.
(`reports/phase1_baseline_metrics.json`, `reports/phase1_confusion_matrix.png`)

| | Predicted legitimate | Predicted phishing |
|---|---:|---:|
| **Actual legitimate** | 26,969 (TN) | 1 (FP) |
| **Actual phishing** | 94 (FN) | 20,008 (TP) |

| Metric | Value |
|---|---:|
| Precision (phishing) | 0.99995 |
| Recall (phishing) | 0.99532 |
| F1 (phishing) | 0.99763 |
| Accuracy (supplementary) | 0.99798 |
| ROC-AUC (supplementary) | 0.99886 |

**Interpretation.** 94 phishing URLs were missed (0.47% of phishing); 1
legitimate URL was wrongly flagged.

**Why the score is so high.** In this dataset 100% of legitimate training URLs
use `https`, 100% start with `www.` and none has a path beyond `/`. The rule
"phishing unless `https` and `www.`" scores precision 1.0000, recall 0.9772,
F1 0.9885 on the same test set. As a result the model flags ordinary legitimate
deep links such as `https://www.example.org/about/team`. The baseline must not
be presented as real-world detection ability.

## 12. Business metric assumptions

(`docs/business_metric_assumptions.md`)

`review hours = (TP + FP) × assumed minutes per alert ÷ 60`, per 10,000 screened
URLs at the test-set mix: 4,250.7 alerts (0.2 false alarms) and 20.0 missed
phishing URLs reported separately. At an **assumed** 1 / 3 / 5 minutes per
alert: 70.8 / 212.5 / 354.2 hours. These minutes are illustrative scenarios, and
the 42.7% phishing share is a benchmark mix — real bank traffic has far less
phishing, so far fewer alerts. This is a workload estimate, not fraud loss
avoided.

## 13. Limitations, ethics and safety

- **Dataset bias:** benchmark legitimate URLs are bare home pages (§11).
- **Not bank traffic:** class mix and URL styles differ from production.
- **URL text only:** a phishing page behind a clean-looking URL is invisible.
- **Untuned:** threshold and hyperparameters are defaults.
- **Approximate TLD parsing:** `.co.uk` is treated as `uk`.
- **Safety:** URLs are inert text; nothing is visited. No personal data is used.
- **Ethics:** a wrong "legitimate" score can give false reassurance and a wrong
  "phishing" score can block a genuine customer link, so the score should only
  prioritise human review, never block on its own. The dataset is used under
  CC BY 4.0 with attribution.

## 14. Phase 2 plan and risks

| Plan | Risk and mitigation |
|---|---|
| Compare Logistic Regression with Random Forest and HistGradientBoosting, tuned by 5-fold CV on training data only | Every model may score ~0.99 here, so gains are tiny → add realistic legitimate URLs (paths, queries) from another permitted public source, or evaluate on a second dataset |
| Choose the threshold for a stated business cost, on training/CV data | Test-set reuse → keep the current test set for final evaluation only |
| SHAP on missed phishing URLs and false alarms | Correlated features make explanations unstable → group related features |
| Evasion test: lengthen or obfuscate phishing URLs | Model relies on `https`/`www` → expected to fail; report honestly |
| Demo that scores a pasted URL (Streamlit or Flask) | Must never open the URL → text-only scoring, input validation |

## 15. Team roles

| Person | Member | Phase 1 responsibility |
|---|---|---|
| 1 | Omar Abdelaziz | Problem and market case, dataset and licence, EDA |
| 2 | Kevin Wael | Cleaning, URL features, preprocessing, split, leakage audit |
| 3 | Seif Badreldin | Logistic Regression baseline, evaluation, interpretation |
| 4 | Remonda Louis | Integration, GitHub, business metric, report, presentation |

Details and evidence per member: `docs/contribution_log.md`.

## 16. References

1. Prasad, A. & Chandra, S. (2024). *PhiUSIIL Phishing URL (Website)* [Dataset].
   UCI Machine Learning Repository. https://doi.org/10.1016/j.cose.2023.103545.
   Licensed CC BY 4.0.
2. Prasad, A. & Chandra, S. (2024). PhiUSIIL: A diverse security profile
   empowered phishing URL detection framework based on similarity index and
   incremental learning. *Computers & Security*, 136.
3. Pedregosa, F. et al. (2011). Scikit-learn: Machine Learning in Python.
   *Journal of Machine Learning Research*, 12, 2825–2830.
