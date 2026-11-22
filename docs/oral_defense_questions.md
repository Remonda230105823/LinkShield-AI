# Oral Defense Questions — Phase 1

Each member answers questions on their own part and must be able to explain the
whole pipeline at a high level. Suggested answers point to the file that holds
the evidence. Practise answering in your own words; do not read them out.

---

## Everyone — the complete pipeline

1. **In one minute, what does LinkShield AI do and for whom?**
   It scores a URL as phishing or legitimate from the URL text alone, to help a
   retail bank's security / email-security analysts decide which reported links
   to review first. It is a triage aid, not a replacement for existing controls.
2. **Walk through the pipeline from raw data to a prediction.**
   UCI download → keep `URL` and `label` only → invert label to `is_phishing` →
   clean and de-duplicate → stratified 80/20 split (seed 42) → one scikit-learn
   Pipeline: `URLFeatureExtractor` → `ColumnTransformer` (impute, scale, one-hot
   TLD) → `LogisticRegression` → probability and class at threshold 0.50.
3. **Why is the baseline almost perfect (F1 0.9976)? Should we believe it?**
   Not as real-world performance. In this dataset every legitimate URL is a bare
   `https://www.<host>` home page. A one-line rule with no ML already reaches
   F1 0.9885 on the same test set. The score mostly reflects how the benchmark
   was collected (`reports/phase1_baseline_notes.md`, Section 8).
4. **Is there data leakage?**
   No leakage that we could find: 0 exact and 0 normalized URL overlap between
   train and test, nothing fitted before the split, target not a feature, no
   precomputed UCI features. Hostname overlap exists (7.96% of test rows) and is
   reported as a limitation (`reports/leakage_check.md`).
5. **Why is recall the primary metric?**
   A false negative is a phishing link that gets through to a customer or
   employee. Precision still matters because false alarms cost analyst time.
6. **What is the Phase 2 plan, and what is its biggest risk?**
   Compare Random Forest and gradient boosting with the baseline, tune with
   cross-validation on training data only, choose a threshold for a stated
   business cost, add SHAP, run an evasion test, build a demo. Biggest risk: on
   this dataset every model will score ~0.99, so a "measurable gain" is tiny
   unless more realistic legitimate URLs (with paths and queries) are added.

---

## Person 1 (Omar Abdelaziz) — problem, dataset and EDA

1. Who is the customer and what is their pain? (`docs/problem_market_case.md`)
2. Why does a new phishing URL often get past a blocklist?
3. Which dataset did you choose, from where, and under which licence?
   *PhiUSIIL, UCI ID 967, CC BY 4.0 — confirmed on the UCI page.*
4. What is the original label mapping and how did you convert it?
   *UCI 1 = legitimate, 0 = phishing; `is_phishing = 1 − label`.*
5. Why did you keep only the URL and label and drop the 54 UCI features?
   *They are computed from page content and other data a pasted URL does not
   have; using them would not match the URL-only product.*
6. What did EDA show? *235,795 rows, 42.8% phishing, 0 missing, 425 exact
   duplicates; legitimate URLs are short (max 58 chars), phishing up to 6,097.*
7. Does EDA prove that URL length predicts phishing? *No — EDA is descriptive.*
8. How did you make sure no URL was ever visited? *Data is handled as text; URL
   samples in the notebook are defanged (`hxxp`, `[.]`).*

## Person 2 (Kevin Wael) — cleaning, features and leak-free split

1. What does `normalize_url` change and what does it deliberately not change?
   *Lowercases scheme and hostname, drops default ports; keeps path and query
   case because they can be case-sensitive.*
2. How many duplicates were removed and were there label conflicts?
   *439 normalized duplicates removed, 0 conflicting groups.*
3. Name five of the 25 features and why one of them might help.
4. Why is domain age not a feature? (`docs/feature_dictionary.md`)
5. Why must the scaler and encoder sit inside the Pipeline?
   *So they learn only from training data; fitting them on all rows leaks test
   statistics into training.*
6. What happens to a TLD never seen in training? *`OneHotEncoder(handle_unknown="ignore")`
   gives all-zero TLD columns; tested in `tests/test_url_features.py`.*
7. Why a stratified split and not a time-based one? *No reliable per-row
   timestamp exists in the dataset.*
8. What is the hostname-overlap finding and why does it matter?

## Person 3 (Seif Badreldin) — Logistic Regression baseline

1. Why Logistic Regression for the baseline? *Simple, fast, explainable,
   gives probabilities, supports `class_weight="balanced"`.*
2. How did you handle class imbalance? *`class_weight="balanced"`; no SMOTE.*
3. Read the confusion matrix. *TN 26,969, FP 1, FN 94, TP 20,008 (label order
   [0, 1]).*
4. Define precision, recall and F1 using those numbers.
5. Why threshold 0.50 and why not tune it now? *Baseline convention; tuning on
   the test set would leak — threshold choice is Phase 2, on training data.*
6. How do you know you used Person 2's split and not a new one?
   *`verify_contract` re-creates the split from `cleaned_urls.csv` and checks it
   is identical, plus 0 URL overlap.*
7. What does the 5-fold cross-validation show? *F1 mean 0.9977, std 0.0002 —
   a stability check on training data only; nothing was tuned from it.*
8. Why does `https://www.example.org/about/team` come out as phishing?
   *No legitimate training URL has a path — the dataset limitation in action.*

## Person 4 (Remonda Louis) — integration, business metric, report and slides

1. How do you reproduce all Phase 1 results from scratch?
   *Run `notebooks/LinkShield_Phase1_End_to_End.ipynb` (or notebooks 01 → 02 → 03).*
2. Explain the business metric formula and every assumption in it.
   *`(TP + FP) × minutes per alert ÷ 60`; 1/3/5 minutes are illustrative.*
3. Why is FN reported separately and not converted into money?
   *We have no reliable fraud-loss figure; inventing one would be unsupported.*
4. Why is the estimated workload (~212 hours per 10,000 URLs at 3 min) so high,
   and what would change in real bank traffic? *The benchmark is 42.7% phishing;
   real traffic has far less, so far fewer alerts.*
5. How does the repository keep raw data off GitHub? (`.gitignore`, `data/README.md`)
6. Which requirements are verified, and who verified them?
   (`docs/phase1_requirement_traceability.md`)
7. What is still open before final submission? (`docs/phase1_release_checklist.md`)
