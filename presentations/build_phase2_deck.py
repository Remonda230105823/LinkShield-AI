"""
Build the 10-minute Phase 2 deck (presentations/LinkShield_Phase2.pptx)
from the Phase 1 deck's style and the saved Phase 2 results.

Run from the project root after the Phase 2 pipeline has run::

    python presentations/build_phase2_deck.py

Person 4 (Remonda Louis) with every member's content.
"""

import copy
import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Pt

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "presentations/LinkShield_Phase1.pptx"
OUT = ROOT / "presentations/LinkShield_Phase2.pptx"
P2 = ROOT / "reports/phase2"

res = json.loads((P2 / "model_results.json").read_text(encoding="utf-8"))
drift = json.loads((P2 / "drift_results.json").read_text(encoding="utf-8"))
shp = json.loads((P2 / "shap_results.json").read_text(encoding="utf-8"))
rob = json.loads((P2 / "robustness_results.json").read_text(encoding="utf-8"))
ext = json.loads((ROOT / "reports/external_data_summary.json").read_text(encoding="utf-8"))
FINAL, THR = res["final_model"]["name"], res["final_model"]["threshold"]
FM = res["models"][FINAL]
BASE = res["references"]["Phase1_LogisticRegression_baseline"]
RULE = res["references"]["One-line rule (https AND www)"]
PT, ET = "phiusiil_test", "external_test"

TEAL, TEXT, MUTED = RGBColor(0x2D, 0xD4, 0xBF), RGBColor(0xF2, 0xF7, 0xFC), RGBColor(0xAD, 0xBE, 0xD2)
CARD, CARD_HEAD, AMBER, BG = (RGBColor(0x15, 0x26, 0x41), RGBColor(0x1E, 0x37, 0x53),
                              RGBColor(0xFB, 0xBF, 0x24), RGBColor(0x0B, 0x16, 0x29))
FONT = "Aptos"

prs = Presentation(SRC)
layout = prs.slides[1].slide_layout
bg_source = prs.slides[1]

# keep only the title slide
ids = prs.slides._sldIdLst
for sld in list(ids)[1:]:
    prs.part.drop_rel(sld.rId)
    ids.remove(sld)


def box(s, x, y, w, h, fill=CARD, rounded=True):
    shp_ = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE, Pt(x), Pt(y), Pt(w), Pt(h))
    shp_.fill.solid(); shp_.fill.fore_color.rgb = fill
    shp_.line.fill.background(); shp_.shadow.inherit = False
    if rounded:
        shp_.adjustments[0] = 0.08
    return shp_


def text(s, x, y, w, h, paras, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = s.shapes.add_textbox(Pt(x), Pt(y), Pt(w), Pt(h))
    tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Pt(6); tf.margin_top = tf.margin_bottom = Pt(3)
    for i, p in enumerate(paras):
        t, size, bold, color = p[:4]
        bullet = len(p) > 4 and p[4]
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align; para.space_after = Pt(4)
        r = para.add_run(); r.text = ("• " if bullet else "") + t
        r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color; r.font.name = FONT
    return tb


def picture(s, path, x, y, w=None, h=None):
    kw = {}
    if w: kw["width"] = Pt(w)
    if h: kw["height"] = Pt(h)
    return s.shapes.add_picture(str(path), Pt(x), Pt(y), **kw)


def new_slide(title):
    s = prs.slides.add_slide(layout)
    # same dark background as the Phase 1 content slides
    bg = bg_source.background.fill
    s.background.fill.solid(); s.background.fill.fore_color.rgb = BG
    text(s, 46, 22, 856, 40, [(title, 27, True, TEXT)])
    box(s, 48, 74, 64, 3, TEAL, rounded=False)
    n = len(prs.slides)
    text(s, 874, 507, 36, 14, [(f"{n:02d}", 10, False, MUTED)], align=PP_ALIGN.RIGHT)
    return s


def stat(s, x, y, w, h, value, label, color=TEAL, sub=None):
    box(s, x, y, w, h)
    paras = [(value, 28, True, color), (label, 12, False, TEXT)]
    if sub:
        paras.append((sub, 10, False, MUTED))
    text(s, x + 6, y + 8, w - 12, h - 12, paras, align=PP_ALIGN.CENTER)


# ---------------------------------------------------------------- 1 title
title = prs.slides[0]
for shp_ in title.shapes:
    if shp_.has_text_frame and shp_.text_frame.text.startswith("PHASE 1"):
        r = shp_.text_frame.paragraphs[0].runs
        r[0].text = "PHASE 2  |  FINAL SYSTEM & DEFENSE"
        for extra in r[1:]:
            extra.text = ""
    if shp_.has_text_frame and shp_.text_frame.text.startswith("Dataset •"):
        r = shp_.text_frame.paragraphs[0].runs
        r[0].text = "Realistic data • 3 tuned models • Business threshold • SHAP • Robustness • Demo"
        for extra in r[1:]:
            extra.text = ""

# ---------------------------------------------------------------- 2 recap
s = new_slide("Where Phase 1 Left Us")
text(s, 48, 92, 864, 30, [("The baseline looked perfect because the dataset was too easy", 18, True, TEAL)])
stat(s, 48, 136, 270, 120, f"{BASE[PT]['f1']:.4f}", "Phase 1 baseline F1 on PhiUSIIL")
stat(s, 345, 136, 270, 120, f"{RULE[PT]['f1']:.4f}", "One-line rule, no ML: phishing unless https + www", AMBER)
stat(s, 642, 136, 270, 120, "0%", "of PhiUSIIL legitimate URLs have a path", AMBER, "100% https · 100% www")
box(s, 48, 276, 864, 200)
text(s, 60, 286, 840, 186, [
    ("Phase 2 plan", 16, True, TEAL),
    ("Add realistic legitimate URLs and test on them (Omar)", 14, False, TEXT, True),
    ("Tune 3 models, pick a threshold for a business cost (Seif)", 14, False, TEXT, True),
    ("Explain decisions with SHAP and attack the model (Kevin)", 14, False, TEXT, True),
    ("Ship a demo that scores unseen URLs (Remonda)", 14, False, TEXT, True),
])

# ---------------------------------------------------------------- 3 data
sh = ext["url_shape_comparison"]
s = new_slide("Realistic Data — Person 1")
text(s, 48, 92, 864, 30, [("Second dataset: Hannousse & Yahiouche (2021), CC BY 4.0", 18, True, TEAL)])
stat(s, 48, 136, 270, 120, f"{ext['final_rows']:,}", "URLs after cleaning",
     sub=f"{ext['cleaning']['removed_overlap_with_phiusiil']} overlapping PhiUSIIL URLs removed")
stat(s, 345, 136, 270, 120, f"{100 * sh['external_legitimate']['path_beyond_slash']:.0f}%",
     "of its legitimate URLs have a path", sub="PhiUSIIL: 0%")
stat(s, 642, 136, 270, 120, f"{ext['split']['train_rows']:,} / {ext['split']['test_rows']:,}",
     "train / held-out test", sub="stratified 80/20, seed 42")
box(s, 48, 276, 864, 200)
text(s, 60, 286, 840, 186, [
    ("Rules kept from Phase 1", 16, True, TEAL),
    ("Only the url and label columns; precomputed features ignored", 14, False, TEXT, True),
    ("Same cleaning code; any URL also in PhiUSIIL removed, so no test URL was seen before", 14, False, TEXT, True),
    ("Legitimate URLs here look like real browsing: 44.5% https, 61.3% with a path", 14, False, TEXT, True),
    ("Licence confirmed and cited; URLs never opened", 14, False, TEXT, True),
])

# ---------------------------------------------------------------- 4 models
s = new_slide("Three Tuned Models — Person 3")
text(s, 48, 92, 864, 30, [("5-fold cross-validation on training data only; each source carries half the weight", 16, True, TEAL)])
cols = [(48, 300, "Model"), (348, 230, "Best settings"), (578, 110, "CV F1"), (688, 224, "Why")]
for x, w, t in cols:
    box(s, x, 130, w - 4, 34, CARD_HEAD, rounded=False)
    text(s, x + 4, 130, w - 12, 34, [(t, 13, True, TEAL)], anchor=MSO_ANCHOR.MIDDLE)
why = {"LogisticRegression": "Tuned Phase 1 baseline", "RandomForest": "Tree ensemble, interactions",
       "HistGradientBoosting": "Boosting, strongest on tabular"}
for i, (n, m) in enumerate(res["models"].items()):
    y = 168 + i * 66
    vals = [n + (" ★ final" if n == FINAL else ""), ", ".join(f"{k}={v}" for k, v in m["best_params"].items()),
            f"{m['cv']['f1_mean']:.3f} ± {m['cv']['f1_std']:.3f}", why[n]]
    for (x, w, _), v in zip(cols, vals):
        box(s, x, y, w - 4, 62, CARD, rounded=False)
        text(s, x + 4, y, w - 12, 62, [(v, 12, n == FINAL and x == 48, AMBER if (n == FINAL and x == 48) else TEXT)],
             anchor=MSO_ANCHOR.MIDDLE)
text(s, 48, 372, 864, 100, [
    (f"Trained on {res['data']['train_rows']:,} URLs (PhiUSIIL + external). Tuned on a {res['data']['tuning_rows']:,}-row "
     f"training subsample, then refitted on all training data. Each test set scored once.", 13, False, MUTED)])

# ---------------------------------------------------------------- 5 gain
s = new_slide("The Measurable Gain")
fE = FM["test"][ET]
stat(s, 48, 100, 250, 112, f"{BASE[ET]['f1']:.3f}", "Phase 1 baseline F1 on realistic URLs", AMBER,
     f"{BASE[ET]['fp']:,} false alarms")
stat(s, 48, 224, 250, 112, f"{fE['chosen_threshold']['f1']:.3f}", f"Final model F1 (threshold {THR})", TEAL,
     f"{fE['threshold_0.5']['f1']:.3f} at threshold 0.50")
fP = FM["test"][PT]["chosen_threshold"]
stat(s, 48, 348, 250, 112, f"{fP['f1']:.3f}", "Final model F1 on PhiUSIIL", TEAL,
     f"below the baseline's {BASE[PT]['f1']:.3f} · missed {BASE[PT]['fn']} → {fP['fn']}")
picture(s, P2 / "drift_f1.png", 330, 100, w=570)
po = [m["trained_on_phiusiil_only"][ET] for m in drift["models"].values()]
text(s, 318, 430, 594, 40, [(f"Drift test (Omar): PhiUSIIL-only models fall to F1 ≈ 0.66 on realistic URLs: recall stays "
                             f"{min(x['recall'] for x in po):.3f}, precision drops to {max(x['precision'] for x in po):.2f}. "
                             "Realistic training data closes most of the gap.", 12, False, MUTED)])

# ---------------------------------------------------------------- 6 threshold
s = new_slide("Threshold for the Business Cost — Person 3")
text(s, 48, 92, 864, 30, [(f"Assumed: a missed phishing link costs 10× an unnecessary review → threshold {THR}", 16, True, TEAL)])
picture(s, P2 / "threshold_cost.png", 48, 130, w=520)
sens = FM["threshold"]["sensitivity"]
box(s, 590, 130, 322, 180)
text(s, 602, 138, 300, 170, [("If the bank's ratio differs", 14, True, TEAL)] +
     [(f"{k.replace('FN:FP=', 'FN:FP ')}  →  threshold {v}", 13, False, TEXT) for k, v in sens.items()])
bz = FM["test"][ET]["business"]
box(s, 590, 322, 322, 150)
text(s, 602, 330, 300, 140, [
    ("Analyst workload (assumed minutes)", 14, True, TEAL),
    (f"{bz['alerts_per_10k']:,.0f} alerts per 10,000 URLs (external mix)", 12, False, TEXT),
    (f"{bz['hours_1min']:.0f} / {bz['hours_3min']:.0f} / {bz['hours_5min']:.0f} hours at 1 / 3 / 5 min", 12, False, TEXT),
    ("Test mixes are ~45–50% phishing; real traffic is far lower", 11, False, MUTED),
])
text(s, 48, 440, 520, 40, [("Chosen on out-of-fold training predictions — never on a test set.", 12, False, MUTED)])

# ---------------------------------------------------------------- 7 final results
s = new_slide("Final Model Results")
picture(s, P2 / f"confusion_matrix_final_{ET}.png", 48, 96, h=370)
m = FM["test"][ET]["chosen_threshold"]
p = FM["test"][PT]["chosen_threshold"]
box(s, 500, 96, 412, 370)
text(s, 514, 106, 388, 356, [
    (f"{FINAL} · threshold {THR}", 16, True, TEAL),
    ("Realistic (external) test", 14, True, TEXT),
    (f"Precision {m['precision']:.3f} · Recall {m['recall']:.3f} · F1 {m['f1']:.3f}", 13, False, TEXT),
    (f"Missed phishing (FN): {m['fn']} of {m['fn'] + m['tp']:,}", 13, False, TEXT),
    (f"False alarms (FP): {m['fp']} of {m['fp'] + m['tn']:,}", 13, False, TEXT),
    ("PhiUSIIL test", 14, True, TEXT),
    (f"Precision {p['precision']:.3f} · Recall {p['recall']:.3f} · F1 {p['f1']:.3f}", 13, False, TEXT),
    ("Recall is the priority: the threshold trades extra reviews for fewer missed links.", 12, False, MUTED),
])

# ---------------------------------------------------------------- 8 SHAP
s = new_slide("Why the Model Decides — SHAP, Person 2")
picture(s, P2 / "shap_global.png", 48, 92, h=380)
fn = shp["local"][ET].get("false_negative", {})
fp = shp["local"][ET].get("false_positive", {})
box(s, 560, 92, 352, 380)
paras = [("Top drivers", 15, True, TEAL),
         (", ".join(g["feature"] for g in shp["global_mean_abs_shap"][:5]), 12, False, TEXT),
         ("Missed phishing (FN)", 14, True, AMBER),
         (f"score {fn.get('phishing_score', 0):.3f}: " + "; ".join(r["text"] for r in fn.get("reasons", [])[:2]), 11, False, TEXT),
         ("False alarm (FP)", 14, True, AMBER),
         (f"score {fp.get('phishing_score', 0):.3f}: " + "; ".join(r["text"] for r in fp.get("reasons", [])[:2]), 11, False, TEXT),
         (f"All {len(shp.get('missed_phishing_external', []))} missed phishing URLs explained: short https://www "
          "addresses look legitimate to a URL-only model.", 11, False, MUTED)]
text(s, 572, 100, 330, 368, paras)

# ---------------------------------------------------------------- 9 robustness
s = new_slide("Can an Attacker Fool It? — Person 2")
picture(s, P2 / f"robustness_recall_{ET}.png", 80, 88, w=800)
comb = {n: v["by_transform"]["combined"]["recall"] for n, v in rob[ET].items()}
text(s, 48, 420, 864, 60, [
    ("Lengthening, %-encoding and subdomain padding barely matter. Disguising a phishing link as a bare "
     f"https://www home page drops recall to {comb[FINAL]:.2f} (final) and {comb['Phase1 baseline (LR)']:.2f} (baseline): "
     "a limit of URL-text-only detection.", 13, False, TEXT)])

# ---------------------------------------------------------------- 10 demo
s = new_slide("Working Demo — Person 4")
picture(s, P2 / "demo_screenshot_crop.png", 48, 88, h=336)
picture(s, P2 / "demo_screenshot_legit_crop.png", 568, 88, h=336)
text(s, 48, 428, 864, 50, [
    ("streamlit run app/streamlit_app.py — paste a URL, get a risk score and the top 3 SHAP reasons; also scores CSVs and "
     "held-out URLs. Right: the deep link Phase 1 called phishing (score 1.0) is now legitimate. The URL is never opened.",
     12, False, TEXT)])

# ---------------------------------------------------------------- 11 deployment & ethics
s = new_slide("Deployment, Cost and Ethics")
box(s, 48, 96, 420, 380)
text(s, 60, 106, 396, 366, [
    ("Deployment and cost", 16, True, TEAL),
    ("A scoring step in the mail gateway or SOC queue", 13, False, TEXT, True),
    ("0.4 MB model, CPU only, milliseconds per URL", 13, False, TEXT, True),
    ("Main cost: analyst time per alert, plus retraining", 13, False, TEXT, True),
    ("Retrain and re-check drift regularly; phishing changes fast", 13, False, TEXT, True),
    ("Validate on the bank's own traffic before production", 13, False, TEXT, True),
])
box(s, 492, 96, 420, 380)
text(s, 504, 106, 396, 366, [
    ("Ethics", 16, True, TEAL),
    ("Public CC BY 4.0 data, cited; no personal data", 13, False, TEXT, True),
    ("No URL opened, resolved or requested — ever", 13, False, TEXT, True),
    ("The score prioritises human review; it never blocks alone", 13, False, TEXT, True),
    ("Reasons shown with every score so analysts can challenge it", 13, False, TEXT, True),
    ("Every cost figure is labelled as an assumption", 13, False, TEXT, True),
])

# ---------------------------------------------------------------- 12 contributions
# Taken from the Phase 2 table in docs/contribution_log.md (who did what, main files).
s = new_slide("Individual Contributions — Phase 2")
contrib = [
    ("Omar Abdelaziz (P1)", "External dataset, drift test, deployment and cost, ethics",
     "src/external_data.py, src/drift.py, notebook 04, docs/dataset_card_external.md"),
    ("Kevin Wael (P2)", "SHAP explanations, evasion test, explain_url()",
     "src/explain.py, src/robustness.py, notebook 05"),
    ("Seif Badreldin (P3)", "Three tuned models, comparison, business threshold, final model",
     "src/train_models.py, notebook 06, artifacts/linkshield_final_model.*"),
    ("Remonda Louis (P4)", "Demo, Phase 2 end-to-end notebook, report, slides, release docs",
     "app/streamlit_app.py, LinkShield_Phase2_End_to_End.ipynb, build_final_report.py, LinkShield_Phase2.pptx"),
]
for i, (who, work, files) in enumerate(contrib):
    y = 96 + i * 90
    box(s, 48, y, 230, 84, CARD_HEAD, rounded=False)
    text(s, 52, y, 222, 84, [(who, 14, True, TEAL)], anchor=MSO_ANCHOR.MIDDLE)
    box(s, 282, y, 630, 84, CARD, rounded=False)
    text(s, 290, y + 4, 614, 76, [(work, 13, False, TEXT), (files, 11, False, MUTED)], anchor=MSO_ANCHOR.MIDDLE)
text(s, 48, 462, 864, 24, [("Source: docs/contribution_log.md", 11, False, MUTED)])

# ---------------------------------------------------------------- 13 conclusion
s = new_slide("Conclusion")
box(s, 48, 96, 864, 230)
text(s, 60, 106, 840, 216, [
    ("Phase 2 delivered", 16, True, TEAL),
    (f"Realistic test data that exposed the easy benchmark (Omar)", 14, False, TEXT, True),
    (f"Three tuned models; {FINAL} at a business-cost threshold of {THR} (Seif)", 14, False, TEXT, True),
    (f"F1 on realistic URLs: {BASE[ET]['f1']:.3f} → {fE['chosen_threshold']['f1']:.3f} (0.900 at 0.50)", 14, False, TEXT, True),
    ("SHAP for every decision; drift and evasion tests (Kevin, Omar)", 14, False, TEXT, True),
    ("A demo that scores unseen URLs with reasons (Remonda)", 14, False, TEXT, True),
])
box(s, 48, 340, 864, 136)
text(s, 60, 350, 840, 122, [
    ("Honest limits", 16, True, AMBER),
    ("URL text alone cannot catch a phishing link disguised as an https://www home page; combine with domain age or "
     "reputation in production. Next: email-body TF-IDF, a character-level model, the bank's own data.", 13, False, TEXT),
])

# ---------------------------------------------------------------- speaker notes
# Talking points from each slide's own content. Speakers follow the "Person N" in the slide title; slides without
# one are for the team to assign. Times are a plan (9 min 40 s in total), not a rehearsed timing.
mE = FM["test"][ET]["chosen_threshold"]
TBD = "Speaker: to be agreed by the team."
NOTES = [
    (TBD, "~20 s", "Introduce LinkShield AI: phishing URL risk scoring for a retail bank's security team, and the four "
     "team members."),
    (TBD, "~50 s", f"Phase 1 baseline F1 {BASE[PT]['f1']:.4f} on PhiUSIIL looked perfect, but a one-line rule (phishing "
     f"unless https and www) already scores {RULE[PT]['f1']:.4f}: every legitimate PhiUSIIL URL is a bare https://www "
     "home page. Phase 2 plan: realistic data, tuned models, business threshold, SHAP and attacks, demo."),
    ("Speaker: Person 1 (Omar Abdelaziz).", "~50 s", f"Second public dataset (Hannousse & Yahiouche 2021, CC BY 4.0): "
     f"{ext['final_rows']:,} URLs after cleaning, {ext['cleaning']['removed_overlap_with_phiusiil']} URLs also in "
     "PhiUSIIL removed, stratified 80/20 split with seed 42. Its legitimate URLs have paths, so the https+www shortcut "
     "no longer works."),
    ("Speaker: Person 3 (Seif Badreldin).", "~50 s", "Three algorithms, each in its own Pipeline, tuned by 5-fold "
     f"stratified CV on training data only (a {res['data']['tuning_rows']:,}-row subsample), then refitted. Each data "
     f"source carries half the sample weight. Final model: {FINAL}."),
    (TBD, "~55 s", f"External test F1: baseline {BASE[ET]['f1']:.3f} → final {mE['f1']:.3f}. Be explicit that this is a "
     f"gain on realistic URLs only: on PhiUSIIL the final model is slightly below the baseline (F1 {fP['f1']:.4f} vs "
     f"{BASE[PT]['f1']:.4f}; missed phishing {fP['fn']} vs {BASE[PT]['fn']}). Drift: PhiUSIIL-only models keep recall "
     f"near {min(x['recall'] for x in po):.3f} on external URLs, but precision falls to about "
     f"{max(x['precision'] for x in po):.2f} because they flag almost every legitimate deep link."),
    ("Speaker: Person 3 (Seif Badreldin).", "~50 s", f"Threshold {THR} minimises FN×10 + FP×1 on out-of-fold training "
     "predictions, never on a test set. The 10:1 ratio is an assumption; the table shows the threshold for other ratios "
     "(0.63 at 1:1). Analyst-hour figures use assumed minutes per alert."),
    (TBD, "~45 s", f"External test: precision {mE['precision']:.3f}, recall {mE['recall']:.3f}, {mE['fn']} missed "
     f"phishing URLs and {mE['fp']} false alarms out of {mE['fp'] + mE['tn']:,} legitimate URLs. The threshold "
     "deliberately trades extra reviews for fewer missed links."),
    ("Speaker: Person 2 (Kevin Wael).", "~55 s", "Global SHAP: https and www still dominate, then digits, path length "
     "and host length. Walk through the false negative (short https://www address looks legitimate) and the false "
     "positive (many digits and a long path)."),
    ("Speaker: Person 2 (Kevin Wael).", "~45 s", "Offline string rewrites of held-out phishing URLs. Lengthening, "
     "percent-encoding and subdomain padding barely matter; a bare https://www home page defeats every URL-only model. "
     "No URL was opened."),
    ("Speaker: Person 4 (Remonda Louis).", "~60 s", "Live demo: paste a URL, show score, verdict and top three reasons; "
     "upload a CSV with a url column (invalid or empty rows are reported, not scored); score unseen external test URLs. "
     "The app never opens the URL."),
    (TBD, "~40 s", "Deployment as a CPU-only scoring step in the mail gateway or SOC queue; main cost is analyst time. "
     "Ethics: public data, no URL opened, human review decides, every cost figure is an assumption."),
    (TBD, "~30 s", "Each member's Phase 2 work and main files, as recorded in docs/contribution_log.md. Each member "
     "answers questions on their own part."),
    (TBD, "~30 s", "Summarise the gain on realistic URLs and the honest limits, then invite questions."),
]
assert len(NOTES) == len(prs.slides), (len(NOTES), len(prs.slides))
for sl, (who, secs, points) in zip(prs.slides, NOTES):
    sl.notes_slide.notes_text_frame.text = f"{who} Suggested time: {secs} (not yet rehearsed).\n{points}"

prs.save(OUT)
print("saved", OUT, len(prs.slides), "slides")
