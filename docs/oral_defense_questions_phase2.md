# Oral Defense Questions — Phase 2

Questions each member should be able to answer about their own Phase 2 part, with short answers and where the evidence is. Answer in your own words.

## Everyone

1. **What changed between Phase 1 and Phase 2?** Phase 1 showed that PhiUSIIL is too easy: a one-line rule scored F1 0.9885. Phase 2 added realistic legitimate URLs, tuned three models, picked a threshold for a business cost, explained the model with SHAP, tested drift and evasion, and built a demo.
2. **What is the measurable gain?** On the realistic external test set, F1 rose from 0.665 (Phase 1 baseline) to 0.858 with the final model (0.900 at threshold 0.50).
3. **Is there any leakage?** No. The splits are unchanged, training URLs are checked against both test sets in code, tuning and the threshold use training data only, and each test set is scored once.
4. **Biggest limitation?** URL text only: a phishing link disguised as a bare `https://www.` home page fools every model (recall about 0.23 for the final model).

## Person 1 — Omar Abdelaziz

1. Why a second dataset, and why this one? (realistic paths; CC BY 4.0; URL column available)
2. What did you remove, and why? (2 duplicates; 44 URLs that also occur in PhiUSIIL, so no test URL was ever seen)
3. What does the drift test show? (PhiUSIIL-only models fall to F1 0.66 on realistic URLs)
4. How would the system be deployed, and what does it cost? (CPU-only scoring step, a 0.4 MB model, analyst time, retraining)
5. What is in the ethics statement? (public data, no URL opened, a human decides, assumptions labelled)

## Person 2 — Kevin Wael

1. What is a SHAP value? (each feature's push on the log-odds of "phishing" for one URL, relative to the average)
2. What does the global plot show? (https, www, digits, path and host length matter most)
3. Walk through the false negative and the false positive.
4. Which rewrite fools the model, and why? (https + www + no path matches what legitimate URLs looked like in training)
5. Did you open any URL? (No; offline string edits only, on held-out phishing URLs)

## Person 3 — Seif Badreldin

1. Why these three models? (linear baseline, tree ensemble, boosting, as the brief prefers; they suit tabular features and SHAP)
2. How was tuning done without leakage? (5-fold stratified CV on training data, small grids, refit on all training data)
3. Why weight the external rows? (they are under 5% of the data; each source gets half the weight)
4. How was the threshold chosen, and why 0.16? (minimum FN×10 + FP×1 on out-of-fold training predictions; a different ratio gives a different threshold)
5. Why HistGradientBoosting as the final model? (lowest out-of-fold business cost; best external F1)

## Person 4 — Remonda Louis

1. Show the demo scoring a URL. What do the reasons mean?
2. What does "unseen data" mean in the demo? (external test URLs never used in training or tuning)
3. How does someone reproduce everything? (the Phase 2 end-to-end notebook, including in Colab)
4. Why does the app never open the URL? (safety: it could be malicious; the model needs only the text)
5. What is still open before submission?
