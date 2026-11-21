"""Build the final presentation (Dec 3) as a .pptx, plus PNG previews of every slide.

Output: results/final_presentation.pptx            (import into Google Slides or open in PowerPoint)
        results/figures/deck_preview/slide_NN.png  (layout check: same boxes, Arial metrics)

Run 10_presentation_figures.py and 11_demo.py --slides first (the slides embed their PNGs).
Every slide's content and speaker notes live in SLIDES below; edit there and rebuild.
`**bold**` marks bold text. Bullets are strings, or (text, 1) for a sub-bullet.
"""
from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "results" / "figures"
OUT = ROOT / "results" / "final_presentation.pptx"
PREVIEW = FIG / "deck_preview"

W, H = 13.333, 7.5
INK, INK_2, ACCENT, RULE, SURFACE, TODO = "0B0B0B", "52514E", "2A78D6", "E4E3DF", "FFFFFF", "B45309"
FONT = "Arial"
FONT_FILES = {False: "/System/Library/Fonts/Supplemental/Arial.ttf",
              True: "/System/Library/Fonts/Supplemental/Arial Bold.ttf"}
FOOTER = "Kolby & Eastwood · VIP Fall 2026 · Internet Outage Cause Identification"
REPO = "github.com/eastwoodgrant/ml-outage-cause-identification"


def protocol_rows():
    rows = []
    for line in (ROOT / "results" / "protocol_comparison.md").read_text().splitlines():
        m = re.match(r"\| \('(\w+)', '(\w+)'\) \| (.+) \|$", line)
        if m and "k=" not in line:
            cells = [c.strip() for c in m.group(3).split("|")]
            if len(cells) == 11:  # summary table: n, n_labeled, k, sizes, sil, stab, ami, p, lo, hi, excl
                scope, method = m.group(1), m.group(2)
                rows.append([scope, {"complete7": "Complete, 7 feat.", "ward11": "Ward, 11 feat."}[method],
                             cells[0], cells[2], cells[5], cells[6], f"[{cells[8]}, {cells[9]}]"])
    return rows


SLIDES = [
    dict(layout="title",
         title="Recurring Signatures in Internet Outages",
         subtitle="Finding government-ordered shutdowns in IODA measurements\nwith clustering and supervised learning",
         byline="Michael Kolby · Grant Eastwood\nVIP Fall 2026 · Final presentation · December 3, 2026",
         notes="Presenter: either. (~20 s) Introduce the team and the one-line goal: can the shape and timing "
               "of an Internet outage tell us why it happened, especially whether a government ordered it?"),

    dict(layout="bullets", section="Research goal",
         title="The problem",
         bullets=[
             "**IODA** (Georgia Tech) watches Internet connectivity worldwide through three signals: "
             "**BGP** routing, **Active Probing** and an Internet **telescope** (IBR)",
             "It flags thousands of outages, but working out **why** one happened (cable cut, power, "
             "a government shutdown) is manual: analysts cross-check signals, news and operator reports",
             "The signals often disagree (probes fail while routes stay up), so the cause isn't obvious",
             "Instructor feedback (Oct 15) made **government-ordered shutdowns** the priority, using "
             "Access Now's **#KeepItOn** records as confirmed cases",
         ],
         notes="Presenter: Grant. (~1 min) Motivation: automating cause labels would cut manual "
               "investigation and make IODA's reports more consistent. Shutdowns are the most "
               "consequential cause, and #KeepItOn gives us confirmed examples."),

    dict(layout="bullets", section="Research goal",
         title="Research goal and questions",
         bullets=[
             "**Goal:** find recurring outage *signatures* in IODA measurements, and test how well they "
             "line up with documented causes, especially shutdowns",
             "**Q1 (primary):** can unsupervised clustering find recurring signatures?",
             "**Q2:** do those signatures align with documented causes and #KeepItOn shutdowns?",
             "**Q3:** which characteristics best separate shutdowns from ordinary outages?",
             "**Q4:** how does a supervised shutdown classifier compare?",
             "**Intended outcome:** a reproducible dataset and pipeline the next VIP team can build on",
         ],
         notes="Presenter: Grant. (~1 min) We started with supervised cause prediction. On Oct 29 we "
               "moved to clustering first: only 1,020 of 7,183 records have a cause, and over half of "
               "those say 'Unknown'. The supervised model stayed as a comparison."),

    dict(layout="stack", section="Methods",
         title="Data",
         bullets=[
             "**IODA outage documentation:** 7,183 manually investigated records, 2018–2024",
             "**IODA API:** raw BGP / Active Probing / telescope time series, publicly available "
             "**only from January 2022**",
             "**#KeepItOn** (Access Now), 2018–2025: confirmed government shutdowns",
             "**Destination Unreachable** (SIGCOMM '23): 2018–21 outages with causes, no signal data",
         ],
         image=FIG / "slides" / "funnel.png",
         notes="Presenter: Michael. (~1.5 min) The 2022 cutoff shaped everything: we swept six countries "
               "quarterly 2018–2025 and the public API has no BGP/AP/telescope data before 2022-01-18. "
               "Funnel: 7,183 records, 4,915 with resolved entities and features, 4,098 clustered "
               "(72 h or less, no duplicate, complete), 222 with a shutdown/outage label."),

    dict(layout="image", section="Methods",
         title="System overview",
         image=FIG / "slides" / "pipeline.png",
         caption=["Two workstreams joined by one shared file. Every number in this talk is regenerated "
                   "by scripts in the repo (README lists the run order)."],
         notes="Presenter: both (Michael top row, Grant bottom row). (~1.5 min) Michael's side resolves "
               "each documented record to an IODA entity and UTC window, then pulls BGP, Active Probing "
               "and telescope data with caching and a request ledger, and computes shape features. "
               "Grant's side builds shutdown labels from #KeepItOn, adds timing features, and runs the "
               "clustering, supervised and validation scripts."),

    dict(layout="bullets", section="Methods",
         title="Features, models and validation",
         bullets=[
             "**Shape features** (per signal, relative to the pre-outage baseline): relative and deepest "
             "drop, longest drop, persistence, recovery level, BGP–Active Probing overlap",
             "**Timing features:** local start hour, 24-hour recurrence, duration",
             "**Clustering:** Ward hierarchical (main) and complete linkage, fit **separately per scope** "
             "(country / region / ASN); K-means as a baseline",
             "**Internal validation:** silhouette, Davies–Bouldin, BetaCV, bootstrap stability",
             "**External validation:** AMI vs. shutdown labels, permutation test, 95% CI by **resampling countries**",
             "**Supervised:** logistic regression and random forest, tested **leave-one-country-out**",
         ],
         notes="Presenter: Michael (features), Grant (validation). (~1.5 min) Labels are never features; "
               "they're only used to validate. The two design choices that matter most: cluster each "
               "scope separately, and always validate grouped by country, because three countries "
               "supply most shutdown labels."),

    dict(layout="bullets", section="Methods",
         title="Getting the labels right",
         bullets=[
             "Only **253 of 4,915** observations have a documented cause, so we added #KeepItOn shutdowns",
             "The published matching rule (same country, start within −1 / +2 days) **over-matched**: "
             "**350 of 515** matches came from subnational or months-long #KeepItOn records",
             "**Strict rule:** documented shutdown cause, or a *nationwide* #KeepItOn record of 30 days "
             "or less; documentation wins when the two disagree",
             "Removed **115 duplicate** records of the same incident",
             "Result: **176 shutdowns / 46 ordinary outages**; Iran, Iraq and Syria ≈ 80% of shutdowns",
         ],
         notes="Presenter: Grant. (~1 min) Example: a district-level shutdown in Telangana would "
               "otherwise label every Indian outage that week as a shutdown. That kind of label noise "
               "silently inflates results. The loose rule is kept as a sensitivity check."),

    dict(layout="bullets", section="Methods",
         title="How we used AI",
         bullets=[
             "**Grant:** Claude Code (Anthropic) as a coding and analysis assistant. It wrote and ran "
             "the pipeline scripts, tests and figures, and drafted documentation and these slides",
             "[TODO Michael: AI tools you used and for what]",
             "**TypeSafe Jev** was tested in the team's documentation tool to judge whether alerts are "
             "real; a cause question was tried and dropped (it only echoed the Scope field)",
             "AI output was treated as a draft until checked against the data. Review caught real errors: "
             "label over-matching, a scaling artifact that created a fake cluster, a fragile choice of k, "
             "and misquoted numbers in drafts",
         ],
         notes="Presenter: both. (~1 min) Required by the guidelines. Be concrete: what the tools did, "
               "and how we checked them. Every number on these slides is regenerated by a script, not "
               "typed in by hand. Michael: replace the TODO line with your tools."),

    dict(layout="bullets", section="Methods",
         title="Challenges and how we handled them",
         bullets=[
             "**No public signals before 2022** → focused on 2022+; used 2018–21 data for timing-only tests",
             "**Flaky API** (intermittent errors, a 4-day gap in Sept 2023) → retries, caching, a request ledger",
             "**Messy documentation** (country aliases, reversed or blank times) → entity and time "
             "resolution, 1,430 alias mappings",
             "**Label noise and duplicate records** → strict matching rule and a duplicate flag",
             "**A rare yes/no feature dominated the clustering** → kept binary features as 0/1",
             "**Two people, two pipelines** → one shared feature file, scripted outputs, a handoff doc",
         ],
         notes="Presenter: Michael (first three), Grant (last three). (~1 min)"),

    dict(layout="split", section="Results",
         title="Result 1: clustering finds structure only within a scope",
         bullets=[
             "**Country-level outages:** agreement with shutdown labels **AMI 0.14–0.20** at every k",
             "**All scopes mixed:** 0.02–0.05",
             "A country-wide drop and one ISP's drop aren't the same kind of event",
             "Michael's complete-linkage runs on the same rows agree; Ward is more stable",
         ],
         image=FIG / "slides" / "ami_by_k.png",
         notes="Presenter: Grant. (~1.5 min) We show the whole k range on purpose: the silhouette-best k "
               "moved when we removed 2% duplicate records, but the gap between country scope and mixed "
               "scopes held at every k. Be upfront: when we resample countries, the lower end of the "
               "interval is near zero, and without Iran, Iraq and Syria AMI is about 0.07. Ward "
               "stability 0.60–0.81 (country 0.88–0.92 in Michael's runs) vs. 0.14–0.60 for complete."),

    dict(layout="image", section="Results",
         title="Result 2: shutdowns come in national styles",
         image=FIG / "slides" / "signatures.png",
         caption=["Syria cuts everything; Iraq cuts partially at the same hour on exam days; Iran's "
                  "shutdowns barely register in BGP or Active Probing; cable cuts dent Active Probing "
                  "while routes stay up."],
         notes="Presenter: Grant. (~1.5 min) Country-level Ward clusters, real traces of labeled outages "
               "near each cluster's centre. There isn't one shutdown signature. Part of the agreement "
               "with labels is 'cluster ≈ country', and we think that's the finding. Iran matches Gaps "
               "in the Record: mobile and throttling shutdowns are nearly invisible to these signals. "
               "Overall labeled base rate is 75% shutdown, so compare the cluster counts with that."),

    dict(layout="split", section="Results",
         title="Result 3: timing beats signal shape",
         bullets=[
             "Tested on countries the model **never saw**",
             "**Timing alone: AUC 0.90**",
             "Signal shape alone: 0.62; adding it to timing doesn't help (0.82)",
             "Michael's notebook reproduces this: timing 0.89, + signals 0.85, + cluster label 0.93 "
             "(interval includes 0)",
             "Random folds would report up to 0.96: the model memorizes countries",
         ],
         image=FIG / "slides" / "ablation_auc.png",
         notes="Presenter: Grant. (~1.5 min) Country-level outages, random forest. Signal shape is "
               "country-specific, so it doesn't transfer to a new country. Shape tells you *how* a "
               "shutdown happened, timing tells you *whether* it's one. Only 46 labeled ordinary "
               "outages, so the intervals are wide."),

    dict(layout="split", section="Results",
         title="Result 4: the timing signature holds across eras",
         bullets=[
             "Trained on **2018–21 only** → **AUC 0.89** on 2022+ country-level outages",
             "43–47% of shutdowns start **04:00–08:00 local**, vs. 11–15% of ordinary outages",
             "34–56% of shutdowns **recur at 24 h**; ordinary outages never do",
             "Matches *Destination Unreachable* and *Gaps in the Record* on a new population",
         ],
         image=FIG / "slides" / "timing_by_era.png",
         notes="Presenter: Grant. (~1 min) No 2022+ data was used for training, and IODA's measurement "
               "setup changed in 2022, so this is a fairly strong check that the pattern is real."),

    dict(layout="demo", section="Results",
         title="Demo: one outage at a time",
         images=[FIG / "demo" / "612072a4abaf-r3658.png", FIG / "demo" / "612072a4abaf-r3856.png"],
         bullets=[
             "For any country-level outage: its trace, its signature cluster, and a shutdown probability "
             "from a timing model **trained without that country**",
             "Iraq exam shutdown → **97%**",
             "Egypt cable cut → **6%**",
             "Unlabeled Chad, May 2024: shutdown-like shape, model unsure (**43%**); a candidate to verify",
             ("Live: .venv/bin/python scripts/11_demo.py --country IQ --date 2023-06-21", 1),
         ],
         notes="Presenter: Grant. (~1.5 min) Run the command live if time allows (takes a few seconds "
               "with the cache); otherwise talk through these two cards. The label is revealed last. "
               "The Chad card is in results/figures/demo/ if someone asks."),

    dict(layout="bullets", section="Limitations",
         title="Limitations",
         bullets=[
             "**Selection bias:** only documented IODA outages and #KeepItOn cases; ~79% of labels are shutdowns",
             "**Few negatives:** 46 labeled ordinary outages (2022+), so confidence intervals are wide",
             "**Country concentration:** without Iran, Iraq and Syria, cluster–label agreement drops to ~0.07",
             "**Invisible shutdowns:** mobile, throttling and app-level blocks barely show in BGP or Active Probing",
             "**Data:** no public signals before 2022; uneven telescope coverage; recurrence is measured "
             "among *documented* records",
         ],
         notes="Presenter: Michael. (~1 min) Recurrence partly reflects documentation practice: exam "
               "seasons get documented day after day. Multi-time-zone countries use one zone for local hour."),

    dict(layout="bullets", section="Next steps",
         title="Next steps",
         bullets=[
             "**More non-shutdown labels:** IODA's internal 2022+ investigated list, Cloudflare Radar, IODA reports",
             "**More signals:** telescope drop features, Google traffic, mobile-specific data for "
             "\"invisible\" shutdowns",
             "**Region-level analysis** matched to subnational #KeepItOn records (731, mostly India)",
             "**Link records of one incident** across country, region and ASN",
             "**Verify candidate shutdowns** the clusters surfaced (Chad 2024-05-13; Niger 2023-05-16/19)",
             "**Prototype:** score live IODA alerts with the timing model",
         ],
         notes="Presenter: Michael. (~1 min) Full list with detail is in the documentation and NOTES.md."),

    dict(layout="statement", section="Next steps",
         title="Proposed problem for Spring 2027",
         statement="Can a timing-first shutdown detector, combined with per-country signal signatures, "
                   "flag likely government-ordered shutdowns in IODA's live alert stream, and how well "
                   "does it hold up in countries with no labeled history?",
         bullets=[
             "Starting point: this repo's pipeline, labels and leave-one-country-out evaluation",
             "Biggest unlock: more labeled non-shutdown outages",
         ],
         notes="Presenter: either. (~30 s) This is also the problem statement in our documentation."),

    dict(layout="closing",
         title="Thank you · Questions?",
         bullets=[
             f"Code and data: {REPO}",
             "Start with README.md → NOTES.md → docs/handoff.md",
             "Reports: results/clustering_report.md, supervised_report.md, protocol_comparison.md",
         ],
         notes="Backup slides follow: the full Ward vs. complete comparison and the analysis pitfalls we hit."),

    dict(layout="table", section="Backup",
         title="Backup: Ward vs. complete linkage, one protocol",
         header=["Scope", "Method", "n", "k", "Stability", "AMI", "AMI 95% CI (by country)"],
         rows=protocol_rows(),
         caption=["Same rows for both methods; k chosen without labels; scripts/09_compare_protocols.py."],
         notes="Use if asked why Ward. Both methods agree only country scope has structure."),

    dict(layout="bullets", section="Backup",
         title="Backup: pitfalls we hit",
         bullets=[
             "**Scaling a rare binary feature** (24 h recurrence) gave it a z-score near 5 and created a "
             "'daily-recurring' cluster that disappeared once it stayed 0/1",
             "**Choosing k by silhouette** was fragile: removing 2% duplicate records moved k from 3 to 8. "
             "We report every k from 3 to 8",
             "**Random cross-validation folds** inflated AUC by up to 0.3 because the model learns each "
             "country's style",
             "**A published matching rule** over-matched on a different population",
         ],
         notes="Useful for future VIP students: these are the mistakes worth avoiding."),
]


# ---------------------------------------------------------------- layout boxes (inches)
TITLE_BOX = (0.6, 0.38, 12.1, 0.85)
BODY = (0.6, 1.5, 12.1, 5.25)
SPLIT_TEXT = (0.6, 1.5, 4.9, 5.25)
SPLIT_IMG = (5.75, 1.45, 7.0, 5.3)
IMG_FULL = (0.6, 1.4, 12.1, 4.55)
CAPTION = (0.6, 6.05, 12.1, 0.75)
STACK_TEXT = (0.6, 1.5, 12.1, 2.2)
TABLE_COLS = [1.3, 2.4, 1.0, 0.8, 1.5, 1.3, 3.8]
STACK_IMG = (0.6, 3.85, 12.1, 3.05)


def runs(text):
    """Split '**bold**' markup into (text, bold) runs."""
    out = []
    for i, part in enumerate(re.split(r"\*\*", text)):
        if part:
            out.append((part.replace("*", ""), i % 2 == 1))
    return out


def fit_image(path, box):
    x, y, w, h = box
    iw, ih = Image.open(path).size
    s = min(w / iw, h / ih)
    return x + (w - iw * s) / 2, y, iw * s, ih * s


# ---------------------------------------------------------------- pptx writer
def rgb(hexstr):
    return RGBColor.from_string(hexstr)


def textbox(slide, box, paras, size, color=INK, bullets=False, space=8, align=None):
    x, y, w, h = box
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, item in enumerate(paras):
        text, level = (item, 0) if isinstance(item, str) else item
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space)
        if align:
            p.alignment = align
        is_todo = text.startswith("[TODO")
        for t, bold in runs(text):
            r = p.add_run()
            r.text = t
            r.font.name = FONT
            r.font.size = Pt(size - (2 if level else 0))
            r.font.bold = bold
            r.font.color.rgb = rgb(TODO if is_todo else (INK_2 if level else color))
        if bullets:
            pPr = p._p.get_or_add_pPr()
            indent = 0.28 + 0.3 * level
            pPr.set("marL", str(Emu(Inches(indent))))
            pPr.set("indent", str(-Emu(Inches(0.24))))
            for tag in ("a:buNone", "a:buChar"):
                for el in pPr.findall(qn(tag)):
                    pPr.remove(el)
            bu = pPr.makeelement(qn("a:buChar"), {"char": "–" if level else "•"})
            pPr.append(bu)
    return tb


def write_pptx():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(W), Inches(H)
    blank = prs.slide_layouts[6]
    for n, s in enumerate(SLIDES, 1):
        sl = prs.slides.add_slide(blank)
        lay = s["layout"]
        if lay == "title":
            bar = sl.shapes.add_shape(1, Inches(0.6), Inches(2.35), Inches(1.0), Inches(0.08))
            bar.fill.solid(); bar.fill.fore_color.rgb = rgb(ACCENT); bar.line.fill.background()
            textbox(sl, (0.6, 2.6, 12, 1.0), [f"**{s['title']}**"], 40)
            textbox(sl, (0.6, 3.75, 12, 1.0), s["subtitle"].split("\n"), 22, INK_2, space=2)
            textbox(sl, (0.6, 5.4, 12, 0.9), s["byline"].split("\n"), 16, INK_2, space=2)
        else:
            if s.get("section"):
                textbox(sl, (0.6, 0.18, 6, 0.25), [s["section"].upper()], 11, ACCENT)
            textbox(sl, TITLE_BOX, [f"**{s['title']}**"], 28)
            line = sl.shapes.add_shape(1, Inches(0.6), Inches(1.22), Inches(12.1), Emu(9525))
            line.fill.solid(); line.fill.fore_color.rgb = rgb(RULE); line.line.fill.background()
            if lay == "bullets":
                textbox(sl, BODY, s["bullets"], 22, bullets=True, space=14)
            elif lay == "split":
                textbox(sl, SPLIT_TEXT, s["bullets"], 17, bullets=True, space=9)
                x, y, w, h = fit_image(s["image"], SPLIT_IMG)
                sl.shapes.add_picture(str(s["image"]), Inches(x), Inches(y), Inches(w), Inches(h))
            elif lay == "stack":
                textbox(sl, STACK_TEXT, s["bullets"], 18, bullets=True, space=6)
                x, y, w, h = fit_image(s["image"], STACK_IMG)
                sl.shapes.add_picture(str(s["image"]), Inches(x), Inches(y), Inches(w), Inches(h))
            elif lay == "image":
                x, y, w, h = fit_image(s["image"], IMG_FULL)
                sl.shapes.add_picture(str(s["image"]), Inches(x), Inches(y), Inches(w), Inches(h))
                textbox(sl, CAPTION, s["caption"], 16, INK_2)
            elif lay == "demo":
                for i, img in enumerate(s["images"]):
                    x, y, w, h = fit_image(img, (0.5, 1.4 + i * 2.7, 6.6, 2.65))
                    sl.shapes.add_picture(str(img), Inches(x), Inches(y), Inches(w), Inches(h))
                textbox(sl, (7.4, 1.55, 5.35, 5.2), s["bullets"], 16, bullets=True, space=9)
            elif lay == "statement":
                textbox(sl, (0.6, 1.75, 12.1, 2.4), [s["statement"]], 26, INK)
                textbox(sl, (0.6, 4.6, 12.1, 1.8), s["bullets"], 18, INK_2, bullets=True)
            elif lay == "closing":
                textbox(sl, (0.6, 1.8, 12.1, 3), s["bullets"], 20, bullets=True, space=12)
            elif lay == "table":
                rows, cols = len(s["rows"]) + 1, len(s["header"])
                tbl = sl.shapes.add_table(rows, cols, Inches(0.6), Inches(1.55), Inches(12.1),
                                          Inches(0.45 * rows)).table
                for j, cw in enumerate(TABLE_COLS):
                    tbl.columns[j].width = Inches(cw)
                for j, head in enumerate(s["header"]):
                    _cell(tbl.cell(0, j), head, True)
                for i, r in enumerate(s["rows"], 1):
                    for j, v in enumerate(r):
                        _cell(tbl.cell(i, j), v, False)
                textbox(sl, (0.6, 1.75 + 0.45 * rows, 12.1, 0.6), s["caption"], 14, INK_2)
            textbox(sl, (0.6, 7.02, 10, 0.3), [FOOTER], 10, INK_2)
            textbox(sl, (11.9, 7.02, 0.8, 0.3), [str(n)], 10, INK_2,
                    align=2)  # PP_ALIGN.RIGHT
        sl.notes_slide.notes_text_frame.text = s.get("notes", "")
    prs.save(OUT)
    print("wrote", OUT.relative_to(ROOT), f"({len(SLIDES)} slides)")


def _cell(cell, text, header):
    cell.text = ""
    p = cell.text_frame.paragraphs[0]
    r = p.add_run()
    r.text = text
    r.font.name, r.font.size, r.font.bold = FONT, Pt(14), header
    r.font.color.rgb = rgb("FFFFFF" if header else INK)
    cell.fill.solid()
    cell.fill.fore_color.rgb = rgb(ACCENT if header else ("F4F3F0"))


# ---------------------------------------------------------------- preview renderer
DPI = 100


def px(v):
    return int(round(v * DPI))


def font(size_pt, bold):
    return ImageFont.truetype(FONT_FILES[bold], int(round(size_pt * DPI / 72)))


def draw_text(d, box, paras, size, color=INK, bullets=False, space=8, align_right=False):
    """Word-wrap with real Arial metrics; returns the height used (inches)."""
    x0, y0, w, h = box
    y = px(y0)
    lh = size * 1.2 * DPI / 72
    for item in paras:
        text, level = (item, 0) if isinstance(item, str) else item
        sz = size - (2 if level else 0)
        indent = px(0.28 + 0.3 * level) if bullets else 0
        col = "#" + (TODO if text.startswith("[TODO") else (INK_2 if level else color))
        if bullets:
            d.text((px(x0) + indent - px(0.24), y), "–" if level else "•", font=font(sz, False), fill=col)
        words = [(wd, b) for t, b in runs(text) for wd in re.split(r"(\s+)", t) if wd]
        line, line_w, maxw = [], 0, px(w) - indent
        lines = []
        for wd, b in words:
            ww = d.textlength(wd, font=font(sz, b))
            if line_w + ww > maxw and wd.strip() and line:
                lines.append(line)
                line, line_w = [], 0
                if not wd.strip():
                    continue
            line.append((wd, b))
            line_w += ww
        if line:
            lines.append(line)
        for ln in lines:
            xx = px(x0) + indent
            if align_right:
                xx = px(x0 + w) - sum(d.textlength(wd, font=font(sz, b)) for wd, b in ln)
            for wd, b in ln:
                d.text((xx, y), wd, font=font(sz, b), fill=col)
                xx += d.textlength(wd, font=font(sz, b))
            y += lh * (sz / size)
        y += space * DPI / 72
    used = (y - px(y0)) / DPI
    return used


def preview():
    PREVIEW.mkdir(parents=True, exist_ok=True)
    problems = []
    for n, s in enumerate(SLIDES, 1):
        img = Image.new("RGB", (px(W), px(H)), "#" + SURFACE)
        d = ImageDraw.Draw(img)
        lay = s["layout"]

        def check(box, used, what):
            if used > box[3] + 0.05:
                problems.append(f"slide {n} ({s['title'][:40]}): {what} overflows by {used - box[3]:.2f} in")

        if lay == "title":
            d.rectangle([px(0.6), px(2.35), px(1.6), px(2.43)], fill="#" + ACCENT)
            draw_text(d, (0.6, 2.6, 12, 1.0), [f"**{s['title']}**"], 40)
            draw_text(d, (0.6, 3.75, 12, 1.0), s["subtitle"].split("\n"), 22, INK_2, space=2)
            draw_text(d, (0.6, 5.4, 12, 0.9), s["byline"].split("\n"), 16, INK_2, space=2)
        else:
            if s.get("section"):
                draw_text(d, (0.6, 0.18, 6, 0.25), [s["section"].upper()], 11, ACCENT)
            check(TITLE_BOX, draw_text(d, TITLE_BOX, [f"**{s['title']}**"], 28), "title")
            d.line([px(0.6), px(1.22), px(12.7), px(1.22)], fill="#" + RULE, width=1)

            def paste(path, box):
                x, y, w, h = fit_image(path, box)
                im = Image.open(path).convert("RGB").resize((px(w), px(h)))
                img.paste(im, (px(x), px(y)))

            if lay == "bullets":
                check(BODY, draw_text(d, BODY, s["bullets"], 22, bullets=True, space=14), "body")
            elif lay == "split":
                check(SPLIT_TEXT, draw_text(d, SPLIT_TEXT, s["bullets"], 17, bullets=True, space=9), "text")
                paste(s["image"], SPLIT_IMG)
            elif lay == "stack":
                check(STACK_TEXT, draw_text(d, STACK_TEXT, s["bullets"], 18, bullets=True, space=6), "text")
                paste(s["image"], STACK_IMG)
            elif lay == "image":
                paste(s["image"], IMG_FULL)
                check(CAPTION, draw_text(d, CAPTION, s["caption"], 16, INK_2), "caption")
            elif lay == "demo":
                for i, im in enumerate(s["images"]):
                    paste(im, (0.5, 1.4 + i * 2.7, 6.6, 2.65))
                box = (7.4, 1.55, 5.35, 5.2)
                check(box, draw_text(d, box, s["bullets"], 16, bullets=True, space=9), "text")
            elif lay == "statement":
                box = (0.6, 1.75, 12.1, 2.4)
                check(box, draw_text(d, box, [s["statement"]], 26), "statement")
                draw_text(d, (0.6, 4.6, 12.1, 1.8), s["bullets"], 18, INK_2, bullets=True)
            elif lay == "closing":
                draw_text(d, (0.6, 1.8, 12.1, 3), s["bullets"], 20, bullets=True, space=12)
            elif lay == "table":
                rows = [s["header"]] + s["rows"]
                xs = [0.6 + sum(TABLE_COLS[:j]) for j in range(len(TABLE_COLS))]
                for i, r in enumerate(rows):
                    y = 1.55 + 0.45 * i
                    d.rectangle([px(0.6), px(y), px(12.7), px(y + 0.45)],
                                fill="#" + (ACCENT if i == 0 else "F4F3F0"), outline="#FFFFFF")
                    for j, v in enumerate(r):
                        d.text((px(xs[j] + 0.1), px(y + 0.1)), v, font=font(14, i == 0),
                               fill="#FFFFFF" if i == 0 else "#" + INK)
                draw_text(d, (0.6, 1.75 + 0.45 * len(rows), 12.1, 0.6), s["caption"], 14, INK_2)
            draw_text(d, (0.6, 7.02, 10, 0.3), [FOOTER], 10, INK_2)
            draw_text(d, (11.9, 7.02, 0.8, 0.3), [str(n)], 10, INK_2, align_right=True)
        img.save(PREVIEW / f"slide_{n:02d}.png")
    print(f"wrote {len(SLIDES)} previews to {PREVIEW.relative_to(ROOT)}")
    for p in problems:
        print("WARNING", p)
    if not problems:
        print("no text overflow detected")


if __name__ == "__main__":
    write_pptx()
    preview()
