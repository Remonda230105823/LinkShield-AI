# LinkShield AI — Phase 1 One-Page Proposal

**Project 1:** AI Phishing and Malicious URL Detector for Banks
**Team:** Omar Abdelaziz (P1) · Kevin Wael (P2) · Seif Badreldin (P3) · Remonda Louis (P4)

## Customer
A **retail bank's security operations / email-security team** that receives
suspicious links from customer reports and mail filters and must decide which
to review first.

## Problem
Phishing links impersonate the bank to steal credentials. A brand-new phishing
URL is usually not on any blocklist until someone has already been tricked, and
analysts cannot review every reported link quickly. Missed phishing exposes
customers to fraud; false alarms waste analyst time and can block genuine links.

## Why AI helps
A model can score a link **before the click** from the URL text alone — no
visit, no blocklist lookup — so new phishing URLs get a risk score immediately
and analysts review the riskiest links first. It is an extra signal next to the
bank's existing controls, not a replacement.

## Proposed solution
URL text → 25 lexical features (length, special characters, TLD, entropy,
HTTPS, subdomains, suspicious keywords…) → one scikit-learn Pipeline → phishing
probability. Phase 1 baseline: Logistic Regression. Phase 2: Random Forest and
gradient boosting, SHAP, evasion test, demo. Domain age is excluded because it
needs WHOIS lookups that a pasted URL does not contain.

## Data
PhiUSIIL Phishing URL (Website), UCI ID 967, 235,795 URLs, **CC BY 4.0**.
Only the URL and its label are used.

## Success metrics (fixed before training)
- **Primary:** phishing **recall** — missed phishing is the costly error.
- **Supporting:** phishing precision and F1 — false alarms cost analyst time.
- **Business metric:** analyst review hours per 10,000 screened URLs =
  (TP + FP) × assumed minutes per alert ÷ 60, with missed phishing (FN)
  reported separately. Minutes per alert (1 / 3 / 5) are illustrative.
- Accuracy is reported only as a supplement. Baseline threshold: 0.50.

## Team roles
| Person | Member | Phase 1 responsibility |
|---|---|---|
| 1 | Omar Abdelaziz | Problem and market case, dataset and licence, EDA |
| 2 | Kevin Wael | Cleaning, URL features, preprocessing, leak-free split, leakage audit |
| 3 | Seif Badreldin | Logistic Regression baseline, metrics, interpretation |
| 4 | Remonda Louis | GitHub integration, business metric, report, presentation |

**Phase 1 result:** precision 0.99995, recall 0.99532, F1 0.99763 on 47,072
held-out URLs — leak-free, but largely explained by the dataset (a one-line rule
reaches F1 0.9885); see `reports/LinkShield_Phase1_Proposal_and_Baseline.md`.
