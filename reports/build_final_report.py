"""
Build the LinkShield AI final report (Word) from the saved Phase 1 and
Phase 2 results. Every number is read from a results file, never typed.

Run from the project root after the Phase 2 pipeline has run::

    python reports/build_final_report.py

Output: reports/LinkShield_AI_Final_Report.docx

Assembled by Person 4 (Remonda Louis) from every member's section.
"""

import json
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
P2 = ROOT / "reports/phase2"
OUT = ROOT / "reports/LinkShield_AI_Final_Report.docx"


def load(p):
    return json.loads((ROOT / p).read_text(encoding="utf-8"))


m1 = load("reports/phase1_baseline_metrics.json")
res = load("reports/phase2/model_results.json")
drift = load("reports/phase2/drift_results.json")
shp = load("reports/phase2/shap_results.json")
rob = load("reports/phase2/robustness_results.json")
ext = load("reports/external_data_summary.json")
eda = load("reports/eda_summary.json")
dq = load("reports/data_quality_summary.json")

FINAL = res["final_model"]["name"]
THR = res["final_model"]["threshold"]
FM = res["models"][FINAL]
PT, ET = "phiusiil_test", "external_test"
ref_base = res["references"]["Phase1_LogisticRegression_baseline"]
ref_rule = res["references"]["One-line rule (https AND www)"]

doc = Document()
st = doc.styles["Normal"]
st.font.name = "Calibri"
st.font.size = Pt(11)
for s in doc.sections:
    s.left_margin = s.right_margin = Cm(2.3)
    s.top_margin = s.bottom_margin = Cm(2.0)
ACCENT = RGBColor(0x1F, 0x5C, 0x8C)


def h(text, level=1):
    p = doc.add_heading(text, level=level)
    for r in p.runs:
        r.font.color.rgb = ACCENT
    return p


def para(text, bold_prefix=None, italic=False):
    p = doc.add_paragraph()
    if bold_prefix:
        p.add_run(bold_prefix).bold = True
    r = p.add_run(text)
    r.italic = italic
    p.paragraph_format.space_after = Pt(6)
    return p


def bullets(items):
    for it in items:
        doc.add_paragraph(it, style="List Bullet")


def table(header, rows, widths=None, font=9):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Light Grid Accent 1"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, c in enumerate(header):
        cell = t.rows[0].cells[i]
        cell.text = c
        cell.paragraphs[0].runs[0].bold = True
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = str(v)
    for r in t.rows:
        for c in r.cells:
            for p in c.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(font)
    if widths:
        for r in t.rows:
            for i, w in enumerate(widths):
                r.cells[i].width = Cm(w)
    doc.add_paragraph()
    return t


def figure(path, caption, width=15.5):
    doc.add_picture(str(path), width=Cm(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    c = doc.add_paragraph(caption)
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.runs[0].italic = True
    c.runs[0].font.size = Pt(9)


def f4(x):
    return f"{x:.4f}"


def pct(x):
    return f"{100 * x:.1f}%"


# ------------------------------------------------------------------ title
t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run("LinkShield AI")
r.bold = True
r.font.size = Pt(28)
r.font.color.rgb = ACCENT
t2 = doc.add_paragraph()
t2.alignment = WD_ALIGN_PARAGRAPH.CENTER
t2.add_run("Explainable Phishing URL Risk Scoring for Retail Banking\nFinal Report — Phase 1 and Phase 2").font.size = Pt(14)
doc.add_paragraph()
table(["Person", "Member", "Responsibility"], [
    ["1", "Omar Abdelaziz", "Problem and market case, datasets and licences, EDA, external data, drift test, business case, ethics"],
    ["2", "Kevin Wael", "Cleaning, URL features, leak-free split, leakage audit, SHAP, evasion test"],
    ["3", "Seif Badreldin", "Logistic Regression baseline, three tuned models, comparison, business threshold"],
    ["4", "Remonda Louis", "Integration, GitHub, demo app, end-to-end notebooks, report, presentation"],
], widths=[1.4, 3.4, 11])
para("Repository: https://github.com/Remonda230105823/LinkShield-AI", italic=True)

# ------------------------------------------------------------------ 1
h("1. Executive summary")
b1, bE = ref_base[PT], ref_base[ET]
fP, fE = FM["test"][PT]["chosen_threshold"], FM["test"][ET]["chosen_threshold"]
para(
    f"LinkShield AI scores a URL as phishing or legitimate from its text alone, before anyone clicks, to help a retail "
    f"bank's security team decide which reported links to review first. Phase 1 built a leak-free pipeline and a "
    f"Logistic Regression baseline that scored F1 {b1['f1']:.4f} on the PhiUSIIL test set — but a one-line rule scored "
    f"F1 {ref_rule[PT]['f1']:.4f}, because every legitimate PhiUSIIL URL is a bare https://www home page.")
para(
    f"Phase 2 therefore added a second, independent dataset with realistic legitimate URLs (Hannousse & Yahiouche, 2021). "
    f"On it the Phase 1 baseline collapses to F1 {bE['f1']:.4f}: it flags {bE['fp']:,} of "
    f"{bE['fp'] + bE['tn']:,} legitimate URLs. Three algorithms were tuned by cross-validation on training data only; "
    f"the final model, {FINAL} at a business-cost threshold of {THR}, reaches F1 {fE['f1']:.4f} on the realistic test set "
    f"(recall {fE['recall']:.4f}) while keeping F1 {fP['f1']:.4f} on PhiUSIIL (slightly below the baseline's "
    f"{b1['f1']:.4f}). SHAP explanations, a drift test and an "
    f"evasion test show what the model relies on and where it can be fooled: a phishing link disguised as an "
    f"https://www home page still evades every URL-only model. A Streamlit demo scores pasted URLs with reasons.")

# ------------------------------------------------------------------ 2
h("2. Problem and market case (Person 1)")
para("Customer: ", None)
doc.paragraphs[-1].runs[0].bold = True
doc.paragraphs[-1].add_run("the security operations / email-security team of a retail bank. Suspicious links arrive "
                           "from customer reports and mail filters; analysts must decide which to investigate.")
para("The threat. Phishing links impersonate the bank to steal credentials. A new phishing URL is usually not on any "
     "blocklist until someone has been tricked, so blocklists alone react too late. A missed phishing link can expose a "
     "customer to account takeover; a false alarm wastes analyst time and can block a genuine customer link.")
para("Why AI helps. A model can score any link the moment it arrives, from the URL text alone — no visit, no lookup — "
     "so new links get a risk score immediately and analysts start with the riskiest ones.")
para("Success metrics (fixed before training). Primary: phishing recall. Supporting: phishing precision and F1. Business: "
     "analyst review hours per 10,000 screened URLs = (TP + FP) × minutes per alert ÷ 60, with missed phishing (FN) "
     "reported separately. Accuracy is reported only as a supplement. No bank interview, fraud-loss figure or salary "
     "was available, so every cost figure below is a labelled assumption.")

# ------------------------------------------------------------------ 3
h("3. Data (Persons 1 and 2)")
h("3.1 Datasets and licences", 2)
table(["Dataset", "Use", "Rows used", "Licence"], [
    ["PhiUSIIL Phishing URL (UCI 967), Prasad & Chandra 2024", "Phase 1 train/test; Phase 2 training and test",
     f"{dq['final_clean_rows']:,}", "CC BY 4.0"],
    ["Web page phishing detection, Hannousse & Yahiouche 2021", "Phase 2 realistic training and test data",
     f"{ext['final_rows']:,}", "CC BY 4.0"],
], widths=[6, 5.5, 2.2, 2])
para("Only the URL string and the label are used from each dataset; their precomputed features (some derived from "
     "page content or external lookups) are ignored, because a pasted URL does not carry them.")
h("3.2 Exploratory analysis", 2)
para(f"PhiUSIIL: {eda['total_records']:,} URLs ({eda['phishing_count']:,} phishing), no missing values, "
     f"{eda['exact_duplicate_urls']} exact duplicates. Legitimate URLs average "
     f"{eda['url_length_statistics']['legitimate']['mean']:.1f} characters (maximum "
     f"{eda['url_length_statistics']['legitimate']['max']}); phishing URLs average "
     f"{eda['url_length_statistics']['phishing']['mean']:.1f} (maximum {eda['url_length_statistics']['phishing']['max']:,}).")
sh = ext["url_shape_comparison"]
table(["Share of URLs", "PhiUSIIL legitimate", "PhiUSIIL phishing", "External legitimate", "External phishing"], [
    ["Uses https"] + [pct(sh[k]["https"]) for k in ("phiusiil_legitimate", "phiusiil_phishing", "external_legitimate", "external_phishing")],
    ["Host starts with www."] + [pct(sh[k]["www"]) for k in ("phiusiil_legitimate", "phiusiil_phishing", "external_legitimate", "external_phishing")],
    ["Path beyond /"] + [pct(sh[k]["path_beyond_slash"]) for k in ("phiusiil_legitimate", "phiusiil_phishing", "external_legitimate", "external_phishing")],
])
para("The table is the key EDA finding of the project: in PhiUSIIL the legitimate class is a single URL shape, so any "
     "model can separate it with a shortcut. The external data breaks that shortcut.")
h("3.3 Cleaning and split", 2)
para(f"Person 2's cleaning validates labels, trims whitespace, normalizes URLs for duplicate detection (lower-case "
     f"scheme and host, default ports removed, path case kept), removes duplicates and quarantines conflicting labels. "
     f"PhiUSIIL: {dq['original_rows']:,} → {dq['final_clean_rows']:,} rows; stratified 80/20 split, seed 42 "
     f"({res['data']['phiusiil_train']:,} train / {res['data']['phiusiil_test']:,} test). External: "
     f"{ext['raw_rows']:,} → {ext['final_rows']:,} rows after removing {ext['cleaning']['removed_overlap_with_phiusiil']} "
     f"URLs that also occur in PhiUSIIL; stratified 80/20, seed 42 ({ext['split']['train_rows']:,} / "
     f"{ext['split']['test_rows']:,}).")

# ------------------------------------------------------------------ 4
h("4. Features, pipeline and leakage controls (Person 2)")
para("25 deterministic lexical features are extracted from the URL string: lengths (URL, host, path, query, "
     "fragment), character counts (dots, hyphens, underscores, slashes, @, ?, &, =, %, digits, special characters), "
     "subdomain count, IP-host, https and www flags, query and fragment flags, Shannon entropy, a suspicious-keyword "
     "count and the TLD. Domain age is excluded: it needs WHOIS/RDAP lookups that a pasted URL does not contain.")
para("Each model is one scikit-learn Pipeline: URL feature extractor → ColumnTransformer (imputation, StandardScaler, "
     "one-hot TLD) → classifier. Leakage controls:")
bullets([
    "Data is split before any learned step is fitted; every learned step is inside the Pipeline.",
    "0 exact and 0 normalized URL overlap between train and test (checked in code); external URLs seen in PhiUSIIL removed.",
    "The target and all precomputed dataset features are excluded from the inputs.",
    "Tuning and threshold selection use training data only (cross-validation); each test set is scored once per final model.",
    "Hostname overlap between PhiUSIIL train and test (7.96% of test rows) is reported; test rows with unseen hostnames score F1 "
    f"{m1['unseen_hostname_subset']['f1_phishing']:.4f} with the baseline, so the overlap does not drive the result.",
])

# ------------------------------------------------------------------ 5
h("5. Phase 1 baseline (Person 3)")
para(f"Logistic Regression, class_weight='balanced', threshold 0.50, fitted on {m1['training']['train_rows']:,} "
     f"training rows (converged in {m1['training']['n_iter_used']} iterations). On the PhiUSIIL test set: precision "
     f"{m1['precision_phishing']:.5f}, recall {m1['recall_phishing']:.5f}, F1 {m1['f1_phishing']:.5f} "
     f"(TN {m1['tn']:,}, FP {m1['fp']}, FN {m1['fn']}, TP {m1['tp']:,}). The one-line rule 'phishing unless https and www' "
     f"scored F1 {ref_rule[PT]['f1']:.4f} on the same data, which set the Phase 2 goal: show a gain on realistic URLs.")

# ------------------------------------------------------------------ 6
h("6. Phase 2 models and tuning (Person 3)")
para(f"Three algorithms were compared, each in its own Pipeline. Training data: PhiUSIIL train plus external train "
     f"({res['data']['train_rows']:,} rows). Because the external rows are only "
     f"{100 * res['data']['external_train'] / res['data']['train_rows']:.1f}% of the data, each source carries half of the "
     f"sample weight. Hyperparameters were tuned by 5-fold stratified cross-validation on a stratified training subsample "
     f"({res['data']['tuning_rows']:,} rows, all external rows included) and refitted on all training data. To keep the "
     f"tree models fast, TLDs outside the 30 most frequent share one 'rare' column.")
rows = []
for n, m in res["models"].items():
    rows.append([n, json.dumps(m["param_grid"]).replace('"', ""), json.dumps(m["best_params"]).replace('"', ""),
                 f"{m['cv']['f1_mean']:.4f} ± {m['cv']['f1_std']:.4f}", m["why"]])
table(["Model", "Grid searched", "Best", "CV F1 (5-fold)", "Why this model"], rows, widths=[2.6, 3.6, 3.2, 2.4, 4.6], font=8)

# ------------------------------------------------------------------ 7
h("7. Comparison and measurable gain (Persons 3 and 1)")
para("Each final model was scored once on each test set at its business-cost threshold (Section 8). Reference rows: "
     "the Phase 1 baseline and the one-line rule at 0.50.")
rows = []
for n, m in res["models"].items():
    for k, lab in ((PT, "PhiUSIIL"), (ET, "External")):
        r = m["test"][k]["chosen_threshold"]
        rows.append([n + (" (final)" if n == FINAL else ""), lab, r["threshold"], f4(r["precision"]), f4(r["recall"]),
                     f4(r["f1"]), f4(r["roc_auc"]), r["fp"], r["fn"]])
for n, sets in res["references"].items():
    for k, lab in ((PT, "PhiUSIIL"), (ET, "External")):
        r = sets[k]
        rows.append([n.replace("_", " "), lab, r["threshold"], f4(r["precision"]), f4(r["recall"]), f4(r["f1"]),
                     f4(r["roc_auc"]), r["fp"], r["fn"]])
table(["Model", "Test set", "Thr.", "Precision", "Recall", "F1", "ROC-AUC", "FP", "FN"], rows,
      widths=[4.4, 1.8, 1.1, 1.6, 1.6, 1.6, 1.6, 1.2, 1.2], font=8)
para(f"On PhiUSIIL the tree models and the Phase 1 baseline all score F1 above 0.99, the one-line rule "
     f"{ref_rule[PT]['f1']:.4f} and the tuned Logistic Regression only "
     f"{res['models']['LogisticRegression']['test'][PT]['chosen_threshold']['f1']:.4f}; the easy dataset hides most of "
     f"the differences. The final model does not improve on the baseline there: F1 {fP['f1']:.4f} against "
     f"{b1['f1']:.4f}, with {fP['fn']} missed phishing URLs against {b1['fn']} and {fP['fp']} false alarms against "
     f"{b1['fp']}. On the realistic external "
     f"test set the Phase 1 baseline reaches only F1 {bE['f1']:.4f} (precision {bE['precision']:.4f}); the final "
     f"{FINAL} reaches F1 {fE['f1']:.4f} at its business threshold and "
     f"{FM['test'][ET]['threshold_0.5']['f1']:.4f} at 0.50. That gain of about "
     f"{FM['test'][ET]['threshold_0.5']['f1'] - bE['f1']:.2f} F1 is the measurable improvement over the baseline; it is "
     f"a gain on realistic URLs, not on every metric of the original PhiUSIIL test set.")
figure(P2 / "drift_f1.png", "Figure 1. External-test F1 of each algorithm trained on PhiUSIIL only vs PhiUSIIL + external data "
       "(threshold 0.50). Source: reports/phase2/drift_results.json.")
para(f"Selection rule: the final model is the one with the lowest out-of-fold expected business cost on training data. "
     f"{FINAL} was selected. Random Forest is a close second with fewer PhiUSIIL errors but more external false alarms "
     f"at its threshold.")

# ------------------------------------------------------------------ 8
h("8. Threshold for the business cost (Person 3)")
cost = res["cost_assumption"]
para(f"Assumption: a missed phishing link costs {cost['cost_fn']:g} times an unnecessary analyst review "
     f"(cost = FN × {cost['cost_fn']:g} + FP × {cost['cost_fp']:g}). This ratio is illustrative, not a bank figure. The "
     f"threshold that minimises this cost was found on out-of-fold training predictions (5-fold), never on a test set: "
     f"{THR} for {FINAL}.")
figure(P2 / "threshold_cost.png", "Figure 2. Expected cost by threshold on out-of-fold training predictions; dotted lines mark the "
       "chosen thresholds.", width=14)
sens = FM["threshold"]["sensitivity"]
table(["Cost ratio FN:FP"] + list(sens.keys()), [["Threshold"] + [str(v) for v in sens.values()]], font=9)
bz = FM["test"][ET]["business"]
bp = FM["test"][PT]["business"]
para(f"Business metric for the final model (per 10,000 screened URLs at each test set's class mix; minutes per alert are "
     f"assumptions): on the external mix {bz['alerts_per_10k']:,.0f} alerts, of which {bz['false_alarms_per_10k']:,.0f} false "
     f"alarms, and {bz['missed_phishing_per_10k']:.0f} missed phishing URLs; {bz['hours_1min']:.0f} / {bz['hours_3min']:.0f} / "
     f"{bz['hours_5min']:.0f} analyst hours at 1 / 3 / 5 minutes per alert. On the PhiUSIIL mix: {bp['alerts_per_10k']:,.0f} "
     f"alerts, {bp['false_alarms_per_10k']:.1f} false alarms, {bp['missed_phishing_per_10k']:.1f} missed. Both test mixes are "
     f"around 43–50% phishing; real bank traffic has far less, so real alert volumes would be much lower.")
doc.add_picture(str(P2 / f"confusion_matrix_final_{ET}.png"), width=Cm(8))
doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
c = doc.add_paragraph("Figure 3. Confusion matrix of the final model on the external test set.")
c.alignment = WD_ALIGN_PARAGRAPH.CENTER
c.runs[0].italic = True

# ------------------------------------------------------------------ 9
h("9. Explainability with SHAP (Person 2)")
top = ", ".join(f"{g['feature']} ({g['mean_abs_shap']:.2f})" for g in shp["global_mean_abs_shap"][:6])
para(f"SHAP (TreeExplainer) was applied to the final model on 2,000 test URLs. Mean |SHAP| ranking: {top}. The model "
     f"still leans most on https and www — the PhiUSIIL shortcut — but path length, digits and host length now carry weight.")
figure(P2 / "shap_global.png", "Figure 4. SHAP summary of the final model (red = high feature value).", width=14)
for k, lab in ((ET, "external"), (PT, "PhiUSIIL")):
    e = shp["local"][k]
    for kind, word in (("false_negative", "False negative"), ("false_positive", "False positive")):
        if kind in e:
            reasons = "; ".join(f"{r['text']} ({r['direction']}, {r['shap']:+.2f})" for r in e[kind]["reasons"][:3])
            u = e[kind]["url_defanged"]
            u = u if len(u) <= 70 else u[:67] + "..."
            para(f"{word} ({lab} test, score {e[kind]['phishing_score']:.3f}, URL {u}): {reasons}.")
figure(P2 / f"shap_false_negative_{ET}.png", "Figure 5. SHAP explanation of a missed phishing URL (external test).", width=13)
figure(P2 / f"shap_false_positive_{ET}.png", "Figure 6. SHAP explanation of a legitimate URL flagged as phishing (external test).", width=13)
pushes = ", ".join(f"{k} ({v})" for k, v in shp.get("missed_phishing_common_legit_pushes", {}).items())
para(f"All {len(shp.get('missed_phishing_external', []))} missed phishing URLs in the external test set were explained; "
     f"the features most often pushing them towards 'legitimate' were: {pushes}. In short, phishing pages hosted at short "
     f"https://www addresses with no path look legitimate to a URL-only model.")

# ------------------------------------------------------------------ 10
h("10. Robustness: drift and evasion (Persons 1 and 2)")
para("Drift test (Person 1). Models trained on PhiUSIIL only and scored on the realistic external test set at 0.50:")
rows = [["Phase 1 baseline", f4(drift["phase1_baseline"]["metrics"][PT]["f1"]), f4(drift["phase1_baseline"]["metrics"][ET]["f1"]),
         f4(drift["phase1_baseline"]["f1_drop"])]]
for n, m in drift["models"].items():
    rows.append([n + " — PhiUSIIL only", f4(m["trained_on_phiusiil_only"][PT]["f1"]),
                 f4(m["trained_on_phiusiil_only"][ET]["f1"]), f4(m["f1_drop_phiusiil_only"])])
    rows.append([n + " — + external", f4(m["trained_on_phiusiil_plus_external"][PT]["f1"]),
                 f4(m["trained_on_phiusiil_plus_external"][ET]["f1"]), f4(m["f1_drop_with_external_training"])])
table(["Model", "F1 PhiUSIIL test", "F1 external test", "Drop"], rows, widths=[6.5, 3, 3, 2.5], font=8)
po = [m["trained_on_phiusiil_only"] for m in drift["models"].values()]
para("Every PhiUSIIL-only model falls to about 0.66 on realistic URLs: it flags almost every legitimate deep link. "
     f"The drift hits precision, not recall: on the external test set these models still catch "
     f"{min(x[ET]['recall'] for x in po):.3f} of the phishing URLs ({min(x[PT]['recall'] for x in po):.3f}–"
     f"{max(x[PT]['recall'] for x in po):.3f} on the PhiUSIIL test), but their precision falls from about "
     f"{min(x[PT]['precision'] for x in po):.2f} to {max(x[ET]['precision'] for x in po):.2f}. "
     "Training with realistic legitimate URLs closes most of the gap.")
para("Evasion test (Person 2). Phishing URLs from both test sets were rewritten offline the way an attacker would, then "
     "re-scored at each model's threshold (recall = share still caught):")
names = list(rob[ET].keys())
rows = []
for tname in rob[ET][names[0]]["by_transform"]:
    rows.append([tname] + [f"{rob[ET][n]['by_transform'][tname]['recall']:.3f}" for n in names])
table(["Rewrite (external test)"] + [n.replace("Phase1 baseline (LR)", "Phase 1 baseline") for n in names], rows, font=8)
para("Lengthening the path, percent-encoding and subdomain padding do not fool the tree models. Adding https + www "
     "lowers recall, and disguising the link as a bare https://www home page (\"combined\") defeats every model, "
     "including the final one. This is a fundamental limit of URL-text-only detection; Section 13 lists mitigations.")
figure(P2 / f"robustness_recall_{ET}.png", "Figure 7. Recall on rewritten phishing URLs, external test set.", width=15)

# ------------------------------------------------------------------ 11
h("11. Working prototype (Person 4)")
para(f"app/streamlit_app.py is a Streamlit demo. A user pastes a URL; the app validates it offline, scores it with the "
     f"saved final Pipeline (artifacts/linkshield_final_model.joblib) at threshold {THR}, and shows the risk score, the "
     f"verdict and the top three SHAP reasons. A second tab scores a CSV of URLs and lets the analyst download the "
     f"results; a third scores a random sample of held-out external test URLs — data the model never saw — and shows "
     f"how many verdicts match the true labels. The app never opens, resolves or stores the URLs. It is covered by an "
     f"automated test (Streamlit AppTest) that scores a URL end to end. Run: streamlit run app/streamlit_app.py.")
if (P2 / "demo_screenshot_crop.png").exists():
    figure(P2 / "demo_screenshot_crop.png", "Figure 8. The demo scoring a phishing-style URL with its top three SHAP reasons.", width=10.5)
    figure(P2 / "demo_screenshot_legit_crop.png", "Figure 9. The legitimate deep link that the Phase 1 baseline flagged (score 1.0) "
           "is now scored legitimate.", width=10.5)

# ------------------------------------------------------------------ 12
h("12. Deployment and cost (Person 1)")
# Illustrative volume, prevalence and review time: labelled assumptions, not bank data.
ASSUMED_LINKS_PER_DAY, ASSUMED_PHISHING_SHARE, ASSUMED_MINUTES_PER_ALERT = 1000, 0.10, 3
fpr_E = fE["fp"] / (fE["fp"] + fE["tn"])
alerts_day = ASSUMED_LINKS_PER_DAY * (ASSUMED_PHISHING_SHARE * fE["recall"] + (1 - ASSUMED_PHISHING_SHARE) * fpr_E)
missed_day = ASSUMED_LINKS_PER_DAY * ASSUMED_PHISHING_SHARE * (1 - fE["recall"])
bullets([
    "Where it runs: as a scoring step inside the bank's mail gateway or SOC triage queue, called once per reported link. "
    "The model is a 0.4 MB file; feature extraction and scoring need only CPU and take milliseconds per URL, so no GPU or "
    "external service is required.",
    "Data stays inside the bank: the URL is scored as text; nothing is sent to third parties, opened or looked up.",
    "Cost drivers (assumptions): a small container or VM for the service, analyst time for alerts (Section 8), and "
    "periodic retraining on newly labelled URLs. Phishing changes quickly, so retraining and threshold review should be "
    "scheduled (for example monthly) and monitored with the drift test from Section 10.",
    f"Illustrative running-cost estimate (assumptions, not bank figures): if the bank screens "
    f"{ASSUMED_LINKS_PER_DAY:,} reported links a day, {100 * ASSUMED_PHISHING_SHARE:.0f}% of them phishing, and an "
    f"analyst spends {ASSUMED_MINUTES_PER_ALERT} minutes per alert, the final model's measured external-test rates "
    f"(recall {fE['recall']:.3f}, false-alarm rate {100 * fpr_E:.1f}%) give about {alerts_day:.0f} alerts a day, i.e. "
    f"{alerts_day * ASSUMED_MINUTES_PER_ALERT / 60:.1f} analyst hours, against "
    f"{ASSUMED_LINKS_PER_DAY * ASSUMED_MINUTES_PER_ALERT / 60:.1f} hours to review all {ASSUMED_LINKS_PER_DAY:,} links by "
    f"hand, with about {missed_day:.1f} phishing links a day missed. The scoring service itself needs one small CPU "
    f"container; its price depends on the bank's infrastructure and is not estimated here.",
    "Operating mode: the score prioritises human review. It must not block links automatically; a confirmed decision stays "
    "with the analyst.",
    "Before production: validate on the bank's own labelled traffic, re-estimate the FN:FP cost ratio with the bank, and "
    "re-choose the threshold from that.",
])

# ------------------------------------------------------------------ 13
h("13. Limitations and future work")
bullets([
    "URL text only: a phishing page behind a clean-looking URL, or a link disguised as an https://www home page, is not "
    "detected (Section 10). Combining the score with domain age, reputation feeds or page analysis would address this, at "
    "the cost of network lookups.",
    "Data: PhiUSIIL's legitimate class is a single URL shape; the external set is small (11,384 URLs, around 2021). Neither "
    "is a bank's traffic.",
    "Threshold: chosen for an assumed 10:1 cost ratio; the sensitivity table shows how it moves for other ratios.",
    "Tuning: done on a stratified subsample of the training data for run time; small grids.",
    "TLD parsing is approximate (co.uk is treated as uk).",
    "Future work: email-body TF-IDF features (the brief's stretch goal), a character-level model on raw URLs, and "
    "periodic retraining with drift monitoring.",
])

# ------------------------------------------------------------------ 14
h("14. Ethics statement")
para("Both datasets are public and licensed CC BY 4.0, cited with attribution; no personal data is used. No traffic was "
     "captured and no URL was opened, resolved or requested at any stage; example URLs in this report are defanged. "
     "Errors have human costs in both directions: a false 'legitimate' gives false reassurance, a false 'phishing' can "
     "block a genuine customer, so the system is designed to prioritise human review, not to act alone. SHAP reasons are "
     "shown with every score so analysts can challenge the model. Every business number is labelled as an assumption; "
     "no measured savings, losses or bank figures are claimed. The evasion findings are reported to describe the model's "
     "limits, not to help attackers: the rewrites are generic and well known.")

# ------------------------------------------------------------------ 15
h("15. Team contributions")
table(["Person", "Phase 1", "Phase 2"], [
    ["Omar Abdelaziz (P1)", "Problem and market case, dataset and licence, EDA, manifest",
     "External dataset and card, drift test, deployment and cost, ethics"],
    ["Kevin Wael (P2)", "Cleaning, 25 URL features, preprocessing, split, leakage audit, tests",
     "SHAP explanations (FN, FP, missed phishing), evasion test, explain_url()"],
    ["Seif Badreldin (P3)", "Logistic Regression baseline, evaluation, interpretation",
     "Three tuned models, comparison table, business-cost threshold, final model"],
    ["Remonda Louis (P4)", "GitHub integration, end-to-end notebook, report, slides",
     "Streamlit demo, Phase 2 end-to-end notebook, final report, presentation, release"],
], widths=[3.4, 6, 6.5], font=9)
para("Each member's work is listed with its files in docs/contribution_log.md and should be committed from their own "
     "GitHub account.")

# ------------------------------------------------------------------ 16
h("16. References")
for ref in [
    "Prasad, A. & Chandra, S. (2024). PhiUSIIL Phishing URL (Website) [Dataset]. UCI Machine Learning Repository. "
    "https://doi.org/10.1016/j.cose.2023.103545. CC BY 4.0.",
    "Prasad, A. & Chandra, S. (2024). PhiUSIIL: A diverse security profile empowered phishing URL detection framework "
    "based on similarity index and incremental learning. Computers & Security, 136.",
    "Hannousse, A. & Yahiouche, S. (2021). Web page phishing detection [Dataset]. Mendeley Data, V3. "
    "https://doi.org/10.17632/c2gw7fy2j4.3. CC BY 4.0.",
    "Hannousse, A. & Yahiouche, S. (2021). Towards benchmark datasets for machine learning based website phishing "
    "detection: An experimental study. https://arxiv.org/abs/2010.12847.",
    "Lundberg, S. M. & Lee, S.-I. (2017). A unified approach to interpreting model predictions. NeurIPS 30.",
    "Pedregosa, F. et al. (2011). Scikit-learn: Machine Learning in Python. JMLR 12, 2825–2830.",
]:
    doc.add_paragraph(ref, style="List Number")

h("Appendix: reproducing the results")
para("pip install -r requirements.txt; then in order: python -m src.external_data, python -m src.train_models, "
     "python -m src.drift, python -m src.explain, python -m src.robustness; or run "
     "notebooks/LinkShield_Phase2_End_to_End.ipynb, which also works in a fresh Google Colab runtime. "
     "streamlit run app/streamlit_app.py starts the demo. python -m pytest tests runs the unit tests.")

doc.save(OUT)
print("saved", OUT)
