# Dataset Card — External Test Data (Phase 2)

**Owner:** Person 1 (Omar Abdelaziz) · **Code:** `src/external_data.py` · **Summary:** `reports/external_data_summary.json`

## Why a second dataset

PhiUSIIL (Phase 1) is too easy: 100% of its legitimate URLs use `https`, 100% start with `www.` and 0% have a path. A one-line rule reaches F1 0.9885 on it, so it cannot show whether a model detects phishing or only recognises bare home pages. Phase 2 needs legitimate URLs that look like real browsing.

## Source

| Item | Value |
|---|---|
| Name | Web page phishing detection |
| Authors | Abdelhakim Hannousse, Salima Yahiouche |
| Citation | Hannousse, A. & Yahiouche, S. (2021). *Web page phishing detection* [Dataset]. Mendeley Data, V3. https://doi.org/10.17632/c2gw7fy2j4.3 |
| Paper | Towards benchmark datasets for machine learning based website phishing detection: An experimental study. https://arxiv.org/abs/2010.12847 |
| Licence | CC BY 4.0 (stated on the dataset page and the mirror) |
| Retrieved from | Hugging Face mirror `pirocheto/phishing-url`, files `data/train.parquet` and `data/test.parquet` |
| Retrieved on | 2026-12-13 |
| SHA-256 | recorded in `reports/external_data_summary.json` |

The dataset was confirmed downloadable and permitted before use, as the rulebook requires.

## What is used

Only two columns: `url` and `status` (`phishing` → `is_phishing = 1`, `legitimate` → `0`). The 87 precomputed features are ignored: some need page content or external lookups that a pasted URL does not have, the same rule as Phase 1.

## Cleaning and split

| Step | Rows |
|---|---|
| Raw (5,715 legitimate, 5,715 phishing) | 11,430 |
| Person 2's cleaning: 2 duplicates removed, 0 conflicting labels | 11,428 |
| URLs also present anywhere in PhiUSIIL removed (normalized match) | 11,384 |
| Stratified 80/20 split, seed 42: train / test | 9,107 / 2,277 |

The training part may be added to model training (Person 3). The test part is held out and scored once per final model.

## How it differs from PhiUSIIL

| Share of URLs | External legitimate | External phishing | PhiUSIIL legitimate | PhiUSIIL phishing |
|---|---|---|---|---|
| Uses `https` | 44.5% | 33.5% | 100% | 48.6% |
| Host starts with `www.` | 66.8% | 20.6% | 100% | 41.5% |
| Has a path beyond `/` | 61.3% | 80.4% | 0% | 27.1% |
| Mean length (characters) | 47.4 | 75.1 | 27.2 | 46.2 |

## Limitations

- Small (11,384 URLs) and collected around 2020–2021; phishing patterns change.
- Its legitimate URLs come from popular sites; a bank's own traffic would differ again.
- The licence and citation must stay with any redistributed derived file.
- Safety: all URLs are treated as inert text; none is opened, resolved or requested. Example URLs in reports are defanged.
