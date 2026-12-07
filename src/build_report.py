"""
Generate a comprehensive, teammate-friendly Word report for Phase 1.
Assumes reader has ZERO prior knowledge of the project.
Output: Capstone_Phase1_Report.docx (in project root)
"""
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from pathlib import Path

ROOT = Path(r"C:\Users\haril\Downloads\Capstone")
FIG = ROOT / "outputs" / "figures"

# ---- palette ----
NAVY = RGBColor(0x1F, 0x3B, 0x63)
BLUE = RGBColor(0x2E, 0x75, 0xB6)
RED = RGBColor(0xC0, 0x00, 0x00)
GREEN = RGBColor(0x2E, 0x7D, 0x32)
GREY = RGBColor(0x59, 0x59, 0x59)
AMBER = RGBColor(0xB8, 0x86, 0x00)

doc = Document()

# ============================ base styles ============================
normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(11)
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.line_spacing = 1.12

for lvl, sz, col in [("Heading 1", 16, NAVY), ("Heading 2", 13, NAVY), ("Heading 3", 11.5, BLUE)]:
    st = doc.styles[lvl]
    st.font.name = "Calibri"; st.font.size = Pt(sz); st.font.color.rgb = col; st.font.bold = True
    st.paragraph_format.space_before = Pt(12); st.paragraph_format.space_after = Pt(4)


def shade(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:fill"), hex_color)
    tcPr.append(sh)


def set_cell(cell, text, bold=False, color=None, size=10, fill=None, align=None):
    cell.text = ""
    p = cell.paragraphs[0]
    if align:
        p.alignment = align
    r = p.add_run(text)
    r.font.size = Pt(size); r.font.bold = bold
    r.font.name = "Calibri"
    if color:
        r.font.color.rgb = color
    if fill:
        shade(cell, fill)


def para(text, size=11, bold=False, italic=False, color=None, after=6, align=None, style=None):
    p = doc.add_paragraph(style=style)
    if align:
        p.alignment = align
    p.paragraph_format.space_after = Pt(after)
    for seg, b, i, c in _parse(text, bold, italic, color):
        r = p.add_run(seg); r.font.bold = b; r.font.italic = i; r.font.size = Pt(size)
        if c:
            r.font.color.rgb = c
    return p


def _parse(text, bold, italic, color):
    """Very small **bold** parser."""
    parts = text.split("**")
    out = []
    for idx, seg in enumerate(parts):
        if seg == "":
            continue
        out.append((seg, bold or (idx % 2 == 1), italic, color))
    return out


def bullet(text, level=0, color=None, bold=False):
    p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
    p.paragraph_format.space_after = Pt(3)
    for seg, b, i, c in _parse(text, bold, False, color):
        r = p.add_run(seg); r.font.bold = b; r.font.size = Pt(10.5)
        if c:
            r.font.color.rgb = c
    return p


def callout(text, fill="EAF1FB", bar=BLUE, bold_first=None):
    """Single-cell shaded box for key takeaways."""
    t = doc.add_table(rows=1, cols=1); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = t.rows[0].cells[0]; shade(c, fill)
    c.width = Inches(6.5)
    p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(2); p.paragraph_format.space_before = Pt(2)
    if bold_first:
        r = p.add_run(bold_first + "  "); r.font.bold = True; r.font.size = Pt(10.5); r.font.color.rgb = bar
    for seg, b, i, cc in _parse(text, False, False, None):
        r = p.add_run(seg); r.font.bold = b; r.font.size = Pt(10.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def table(headers, rows, widths=None, header_fill="1F3B63", zebra="F2F6FC", fontsize=9.5):
    t = doc.add_table(rows=1, cols=len(headers)); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = "Table Grid"
    for j, h in enumerate(headers):
        set_cell(t.rows[0].cells[j], h, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF), size=fontsize, fill=header_fill,
                 align=WD_ALIGN_PARAGRAPH.CENTER)
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for j, val in enumerate(row):
            set_cell(cells[j], str(val), size=fontsize, fill=(zebra if ri % 2 == 0 else None))
    if widths:
        for row in t.rows:
            for j, wd in enumerate(widths):
                row.cells[j].width = Inches(wd)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def figure(path, caption, width=6.2):
    if not Path(path).exists():
        return
    doc.add_picture(str(path), width=Inches(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cap.add_run(caption); r.font.italic = True; r.font.size = Pt(9); r.font.color.rgb = GREY
    cap.paragraph_format.space_after = Pt(10)


def hrule():
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(2)
    pPr = p._p.get_or_add_pPr(); pb = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single"); bottom.set(qn("w:sz"), "6"); bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "BBBBBB"); pb.append(bottom); pPr.append(pb)


# ================================================================= COVER
title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = title.add_run("AI Adoption & Workforce Transformation")
r.font.size = Pt(24); r.font.bold = True; r.font.color.rgb = NAVY
sub = doc.add_paragraph(); sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = sub.add_run("Phase 1 — Does AI Exposure Change Jobs and Wages?\nA Plain-English Guide to the Data, Methods & Results")
r.font.size = Pt(13); r.font.color.rgb = BLUE; r.font.italic = True

doc.add_paragraph()
meta = doc.add_paragraph(); meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = meta.add_run("IIM Ahmedabad  ·  PGD Advanced Business Analytics 2025–26  ·  Capstone Project\n"
                 "Faculty Guide: Prof. Sundaravalli Narayanaswami")
r.font.size = Pt(11); r.font.color.rgb = GREY

doc.add_paragraph()
callout("This document explains **everything done so far** for a reader with **no prior knowledge** of the project — "
        "what data we use, where it comes from, how we built the analysis dataset, the statistical method (with a "
        "beginner's primer), the results, and an honest critique of how research-worthy they are. Every number here "
        "comes from genuine, publicly citable data — nothing is simulated.",
        fill="FFF4E5", bar=AMBER, bold_first="HOW TO READ THIS:")

# ---- contents ----
doc.add_heading("Contents", level=2)
for i, s in enumerate([
    "The Project in One Page (start here)",
    "The Big Question & Why It Matters",
    "The Datasets — What They Are and What We Took",
    "Building the Analysis Dataset (the 'Panel')",
    "The Method — A Beginner's Primer on Difference-in-Differences",
    "One Technical Step Explained Simply: Standardizing Exposure",
    "The Analyses We Ran, Step by Step",
    "Results — What We Found",
    "The COVID Problem (our most important robustness check)",
    "Critique — Is This Research-Worthy? Objections & Answers",
    "Glossary of Terms",
], 1):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(f"{i}.  {s}"); r.font.size = Pt(10.5)

doc.add_page_break()

# ================================================================= 1. ONE PAGE
doc.add_heading("1 · The Project in One Page (start here)", level=1)
para("**What we are studying.** Everyone asks *“Will AI take our jobs?”* We ask a sharper, more answerable "
     "question: **after ChatGPT launched (November 2022), did occupations that are more exposed to AI behave "
     "differently — in jobs and pay — than occupations that are less exposed?**")

para("**The trick.** Nobody can directly measure “AI adoption” in official statistics. But a Princeton/OpenAI team "
     "(published in the journal *Science*) scored every US occupation for how much of its work an AI language model "
     "can do. We combine those exposure scores with the US government’s official employment & wage data, for five "
     "years around ChatGPT, and compare high- vs low-exposure occupations.")

para("**What we found (headline).**")
bullet("**No sign of AI destroying jobs** (through mid-2024). Exposed occupations did not lose employment once we "
       "properly account for COVID recovery.", color=None)
bullet("**A real ‘repricing’ signal in wages:** more AI-exposed occupations saw **slower wage growth** after "
       "ChatGPT — about **0.9% less per year** for each step up in exposure.")
bullet("**An honest limitation:** the jobs AI exposes are largely the same jobs that can be done **remotely**, so we "
       "cannot fully separate “AI effect” from “remote-work effect.” This is *why* the next phase moves to India and "
       "to individual job-postings, where AI demand can be seen directly.")

callout("**Through mid-2024, US data shows AI is *repricing* cognitive work (wages), not *removing* it (jobs) — "
        "but ‘AI-exposed’ and ‘remote-capable’ work are hard to tell apart at this level, which motivates the "
        "India job-postings analysis to come.**", fill="EAF1FB", bar=BLUE, bold_first="BOTTOM LINE:")

para("**Why it’s credible.** All data is genuine and citable; the method (‘difference-in-differences’) is the "
     "standard tool economists use for exactly this kind of question; and we stress-tested our own finding until we "
     "found its weak spot and reported it honestly.", color=GREY, size=10)

doc.add_page_break()

# ================================================================= 2. BIG QUESTION
doc.add_heading("2 · The Big Question & Why It Matters", level=1)
para("Artificial Intelligence — especially generative AI like ChatGPT — became mainstream almost overnight in late "
     "2022. Businesses, policymakers and workers all want to know the same thing: **is AI changing the world of "
     "work, and how?**")
para("A simple “will AI replace jobs?” framing is too blunt. Technology usually changes work in more subtle ways:")
bullet("It can **displace** people from some tasks (the fear).")
bullet("It can **augment** people — making them faster, so pay or roles shift rather than vanish.")
bullet("It can **reprice** skills — the market value of certain abilities rises or falls.")
para("Our Phase 1 goal is to bring **evidence** to this debate using real labour-market data, and to do it "
     "**causally** — i.e., not just “these two things moved together,” but “this change was plausibly *caused* by AI "
     "exposure, not by something else.” That word *causally* is the hard part, and most of our method exists to earn "
     "the right to use it.")

# ================================================================= 3. DATASETS
doc.add_heading("3 · The Datasets — What They Are and What We Took", level=1)
para("We use **three** genuine, publicly available datasets. Think of them as three ingredients: the **outcome** "
     "(what happened to jobs/pay), the **treatment** (how AI-exposed each job is), and a **control** (to rule out a "
     "COVID explanation).")

doc.add_heading("3.1  BLS OEWS — the outcome (employment & wages)", level=2)
para("**What it is.** The **Occupational Employment and Wage Statistics** program of the U.S. Bureau of Labor "
     "Statistics (BLS). It surveys ~1.1 million employers and is the authoritative US source for **how many people "
     "work in each occupation and what they earn.**")
para("**What we downloaded.** The national data files for **five years: May 2019, 2021, 2022, 2023 and 2024.** "
     "(These are official BLS files; because the BLS website blocks automated downloads, we retrieved byte-identical "
     "archived copies from the Internet Archive.)")
para("**What each file contains.** About 830 detailed occupations per year, each with employment counts and a full "
     "wage distribution (mean, median, percentiles).")
para("**What we actually take from it** (only what we need):")
table(["Column", "Meaning", "Used for"],
      [["OCC_CODE", "6-digit occupation ID (e.g., 15-2041 = Statisticians)", "The key that links datasets"],
       ["OCC_TITLE", "Occupation name", "Labelling"],
       ["TOT_EMP", "Total number of people employed", "Outcome: employment"],
       ["A_MEAN", "Mean annual wage ($)", "Outcome: wages"],
       ["A_MEDIAN", "Median annual wage ($)", "Cross-check"]],
      widths=[1.3, 3.4, 1.8])
para("**Cite as:** U.S. Bureau of Labor Statistics, Occupational Employment and Wage Statistics (OEWS), May 20XX.",
     size=9.5, color=GREY)

doc.add_heading("3.2  Eloundou et al. (2024) — the treatment (AI exposure)", level=2)
para("**What it is.** The centrepiece measure from the paper *“GPTs are GPTs: Labor market impact potential of large "
     "language models,”* published in **Science (2024, vol. 384, p.1306)** by researchers from OpenAI and "
     "the University of Pennsylvania. For every occupation, they examined its detailed task list and scored **how "
     "much of that work an AI language model can meaningfully speed up.**")
para("**The score.** A number between **0 and 1** = the fraction of an occupation’s tasks that AI can substantially "
     "assist. They provide three versions:")
table(["Version", "Symbol", "Meaning", "Our use"],
      [["alpha", "α", "Lower bound — tasks AI can do **on its own**", "Robustness check"],
       ["beta", "β", "Middle estimate — α plus half-credit for tasks needing **AI-powered software**",
        "PRIMARY measure"],
       ["gamma", "γ", "Upper bound — full credit for software-assisted tasks", "(not used)"]],
      widths=[1.0, 0.7, 3.6, 1.3])
para("They scored every occupation **twice** — once by trained humans, once by GPT-4 — which lets us check the two "
     "agree. We use the **human-labelled beta (β)** as our main exposure measure and the human alpha (α) as a "
     "robustness check.")
para("**Face-validity check (does the score make sense?).** Yes — the most-exposed occupations are language and "
     "knowledge work; the least-exposed are physical work:")
table(["Most AI-exposed (β near 0.8)", "Least AI-exposed (β = 0.0)"],
      [["Interpreters & Translators, Writers,", "Dishwashers, Short-order Cooks,"],
       ["Public Relations Specialists, Statisticians", "Foundry Workers, Roof Bolters"]],
      widths=[3.2, 3.2])
para("**Cite as:** Eloundou, T., Manning, S., Mishkin, P., & Rock, D. (2024). GPTs are GPTs. Science, 384(6702), "
     "1306–1308.", size=9.5, color=GREY)

doc.add_heading("3.3  Dingel & Neiman (2020) — the control (teleworkability)", level=2)
para("**What it is.** A widely-used measure of **which jobs can be done from home** — created early in the pandemic "
     "to study remote work. Each occupation gets a 0/1 flag: teleworkable or not.")
para("**Why we need it.** This is our safeguard against a false conclusion. The jobs AI exposes (desk/knowledge "
     "work) are largely the same jobs that could go **remote** during COVID. If we ignored this, we might mistake "
     "**COVID recovery** for an **AI effect**. We use teleworkability purely as a control to test that.")
para("**Cite as:** Dingel, J. & Neiman, B. (2020). How many jobs can be done at home? Journal of Public Economics, "
     "189, 104235.", size=9.5, color=GREY)

hrule()
callout("We deliberately **excluded** a “tech layoffs” dataset that an earlier draft used. Post-2022 tech layoffs "
        "were driven mainly by over-hiring during cheap-money years and the end of the pandemic boom — **not** by "
        "AI. Using it would produce a headline that looks exciting but does not survive scrutiny.",
        fill="FBEAEA", bar=RED, bold_first="A NOTE ON WHAT WE LEFT OUT:")

doc.add_page_break()

# ================================================================= 4. PANEL
doc.add_heading("4 · Building the Analysis Dataset (the 'Panel')", level=1)
para("A **panel** is a dataset that follows the **same units over multiple time periods**. Our unit is an "
     "**occupation**, and our periods are the five years. So the final table has **one row per (occupation, year)** — "
     "e.g., one row for “Statisticians in 2019,” another for “Statisticians in 2021,” and so on.")
para("Here is exactly how we turn three separate raw files into that single clean table. Each step has a reason.")

steps = [
    ("Step 1 — Load & filter OEWS (all 5 years)",
     "The OEWS files mix real occupations with summary roll-up rows (like ‘all management occupations’). We keep "
     "**only the detailed occupations** so nothing is double-counted, and keep only valid 6-digit occupation codes."),
    ("Step 2 — Clean the numbers",
     "Employment and wage fields arrive as text with commas (‘3,584,420’) and special codes (‘*’ = not available, "
     "‘#’ = wage above the top-coding cap). We convert these into proper numbers, turning the special codes into "
     "‘missing’."),
    ("Step 3 — Match the AI-exposure scores to occupations",
     "The exposure file uses very fine 8-digit occupation codes; OEWS uses 6-digit codes. We **average** the fine "
     "scores up to the 6-digit level so the two datasets share the same occupation key. (923 fine codes collapse to "
     "798 occupations.)"),
    ("Step 4 — Merge everything",
     "We join OEWS (employment/wages) with the exposure scores and the teleworkability flag, all on the occupation "
     "code."),
    ("Step 5 — Keep a ‘balanced’ set of occupations",
     "We keep only occupations that appear in **all five years** with valid data. This ‘balanced panel’ ensures we "
     "compare **the same occupations over time** — results can’t be an artefact of occupations appearing or "
     "disappearing between years."),
    ("Step 6 — Create the analysis variables",
     "We take the **logarithm** of employment and wages (so effects read as approximate percentages), and we "
     "**standardize** the exposure score (explained in Section 6)."),
]
for h, b in steps:
    para(h, bold=True, color=BLUE, size=11, after=1)
    para(b, size=10.5, after=6)

callout("The finished dataset: **708 occupations × 5 years = 3,540 rows**, covering **133.7 million jobs — about "
        "89% of total US employment.** This is the single table every later analysis is built on "
        "(`data/processed/occ_panel.csv`).", fill="EAF6EA", bar=GREEN, bold_first="THE RESULT:")

# ================================================================= 5. METHOD PRIMER
doc.add_heading("5 · The Method — A Beginner's Primer on Difference-in-Differences", level=1)
para("This is the most important section to understand. Take it slowly; the idea is intuitive.")

doc.add_heading("5.1  The problem: correlation isn't causation", level=2)
para("Suppose we simply notice: *“AI-exposed jobs grew slower after ChatGPT.”* That alone proves nothing — exposed "
     "jobs differ from other jobs in countless fixed ways, and the whole economy shifts every year (COVID, inflation, "
     "the business cycle). Any of those could be the real reason.")

doc.add_heading("5.2  The idea: compare *changes*, not *levels*", level=2)
para("**Difference-in-Differences (DiD)** compares how much the **treated** group changed against how much a "
     "**comparison** group changed over the same period. A kitchen analogy:")
bullet("You want to know if a new fertiliser (**treatment**) helps tomato plants.")
bullet("You don’t just measure the fertilised plants — a heatwave might have helped or hurt *all* plants.")
bullet("So you also track **un-fertilised** plants (the comparison). Whatever the weather did shows up in both.")
bullet("The **extra** growth of the fertilised plants, above the un-fertilised ones, is the fertiliser’s effect.")
para("In our study: **AI exposure is the ‘fertiliser,’ occupations are the ‘plants,’ and ChatGPT’s launch is the "
     "moment we compare before-vs-after.** More-exposed occupations are the treated group; less-exposed are the "
     "comparison.")

doc.add_heading("5.3  How we remove the ‘countless fixed differences’", level=2)
para("We use two sets of **‘fixed effects’** — a statistical way of cancelling out whole categories of noise:")
table(["‘Fixed effect’", "In plain English", "What it cancels out"],
      [["Occupation fixed effects",
        "Give every occupation its own baseline; only its *movement* over time is compared.",
        "Every permanent difference between occupations (a translator is always a translator)."],
       ["Year fixed effects",
        "Give every year its own baseline shared by all occupations.",
        "Anything that hit the whole economy that year (COVID, inflation, the business cycle)."]],
      widths=[1.7, 2.6, 2.4])
para("After these two controls, what remains is the **differential** movement of high- vs low-exposure occupations — "
     "which is what we attribute (carefully) to AI.")

doc.add_heading("5.4  The event study: watching the effect year by year", level=2)
para("Rather than a single before/after number, we estimate a separate effect **for each year**, all measured "
     "relative to **2022** (the last year before ChatGPT). This is called an **event study**, and it gives us two "
     "things at once:")
bullet("**A built-in credibility test.** The effects for the pre-ChatGPT years (2019, 2021) *should be roughly "
       "zero.* If exposed and non-exposed occupations were already drifting apart before AI, our design would be "
       "suspect. (This is called the **parallel-trends** check.)")
bullet("**The actual effects** for the post-ChatGPT years (2023, 2024).")
para("Finally, we compute **‘cluster-robust’ standard errors by occupation** — a technical adjustment so our "
     "confidence levels stay honest given that an occupation’s data points across years are related.", size=10.5,
     color=GREY)

doc.add_page_break()

# ================================================================= 6. STANDARDIZE
doc.add_heading("6 · One Technical Step Explained Simply: Standardizing Exposure", level=1)
para("The raw exposure score runs from 0 to about 0.84, which is awkward to interpret (you can’t increase it by a "
     "full ‘1 unit’). So we **rescale** it into an easier ruler called a **standardized score (z-score)**, using a "
     "simple formula applied to every occupation:")
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("z  =  (occupation’s exposure − average exposure) ÷ spread of exposure  =  (β − 0.280) ÷ 0.208")
r.font.italic = True; r.font.size = Pt(11); r.font.color.rgb = NAVY
para("Two things happen:")
bullet("**Subtract the average (0.280):** now 0 means ‘exactly average exposure’; positive = above average, "
       "negative = below.")
bullet("**Divide by the spread (0.208):** now the unit is a ‘standard deviation’ — a natural step size. **+1 means "
       "‘one standard deviation more exposed than a typical job.’**")
para("The 0.280 (average) and 0.208 (spread) are computed from the **2022** occupations — the last year before "
     "ChatGPT. Real examples from our data:")
table(["Occupation", "Raw score (β)", "Standardized (z)", "Reading"],
      [["Dishwashers", "0.000", "−1.34", "Well below average exposure"],
       ["Registered Nurses", "0.335", "+0.27", "Just above average"],
       ["Marketing Managers", "0.578", "+1.43", "1.4 SD above average"],
       ["Statisticians", "0.725", "+2.14", "Highly exposed"],
       ["Interpreters & Translators", "0.840", "+2.69", "The most exposed"]],
      widths=[2.4, 1.3, 1.5, 1.5])
para("**Why this matters for reading results.** Because exposure is now in standard-deviation units, every result "
     "reads as **“the effect of being one standard deviation more AI-exposed.”** That is why our headline is phrased "
     "as *“−0.9% wage growth per +1 SD of exposure.”*")
para("**Two subtle but important points** an examiner may ask about:")
bullet("**Standardizing changes only the units, not the findings.** Significance, p-values and model fit are "
       "identical before and after — it’s like converting Celsius to Fahrenheit.")
bullet("**Exposure is frozen at its 2022 value for every year.** A translator’s exposure is the same number in 2019 "
       "and 2024 — because exposure is a property of the *job*, and freezing it *before* ChatGPT guarantees our "
       "‘cause’ cannot secretly be an *effect* of ChatGPT. (In each year’s row only employment and wages move.)")

# ================================================================= 7. ANALYSES
doc.add_heading("7 · The Analyses We Ran, Step by Step", level=1)
para("We ran a sequence of analyses, each answering a specific question or checking a specific weakness.")
analyses = [
    ("A. Descriptive comparison", "Do exposed vs non-exposed occupations simply *look* different in jobs and pay?",
     "Split occupations into Low/Mid/High exposure thirds; compare raw growth. (No model — just averages.)"),
    ("B. Event study (main analysis)", "Year by year, did exposed occupations diverge after ChatGPT?",
     "The difference-in-differences model from Section 5, for both employment and wages."),
    ("C. Binary difference-in-differences", "The simplest before/after version, easy to present.",
     "Compare the top exposure third vs the bottom third, before vs after ChatGPT."),
    ("D. Placebo test", "Is our design detecting an effect that started too early (a red flag)?",
     "Pretend ChatGPT arrived in 2021 and re-run. A genuine effect should NOT appear before the real event."),
    ("E. Alternative-exposure robustness", "Do conclusions depend on which exposure measure we picked?",
     "Swap the primary β measure for the stricter α measure and compare."),
    ("F. Heterogeneity by wage level", "Is any effect concentrated among low- or high-paid jobs?",
     "Re-run the comparison separately within low-, mid- and high-wage occupations."),
    ("G. COVID-clean window + weighting", "Do results survive dropping the worst COVID year and weighting by size?",
     "Re-estimate using only 2021–2024, and again giving bigger occupations more weight."),
    ("H. COVID ‘horse race’ (decisive test)", "Is our ‘AI effect’ actually just remote-work / COVID recovery?",
     "Put AI exposure AND teleworkability in the same model and see which survives. (Full detail in Section 9.)"),
]
table(["Analysis", "Question it answers", "How it's done"],
      [[a, q, h] for a, q, h in analyses],
      widths=[1.9, 2.3, 2.4], fontsize=9)

doc.add_page_break()

# ================================================================= 8. RESULTS
doc.add_heading("8 · Results — What We Found", level=1)

doc.add_heading("8.1  Descriptive picture", level=2)
para("Before any modelling, two facts stand out from simple averages:")
table(["Exposure third", "2022 avg wage", "Jobs growth 2022→24", "Wage growth 2022→24"],
      [["Low", "$52,124", "+4.1%", "+8.6%"],
       ["Mid", "$70,809", "+4.3%", "+9.3%"],
       ["High", "$84,270", "+2.6%", "+6.6%"]],
      widths=[1.5, 1.5, 1.9, 1.9])
bullet("**AI exposure is a high-wage phenomenon.** More-exposed occupations pay far more — the opposite of past "
       "automation, which hit low-wage routine work. AI points at **well-paid cognitive** work.")
bullet("**The most-exposed third grew slower** on both jobs and pay. Suggestive — but averages can be misleading, "
       "which is exactly why we run the proper model next.")
figure(FIG / "fig3_wage_exposure.png",
       "Figure 1. Each bubble is an occupation (size = employment). AI exposure rises with wages — the red trend "
       "line slopes clearly upward. AI exposure concentrates in higher-paid work.")

doc.add_heading("8.2  Event study — the core result", level=2)
para("The table shows the differential change **per +1 standard deviation of exposure**, relative to 2022. Because "
     "outcomes are in logs, ‘−0.009’ means about **−0.9%**. Years 2019 & 2021 are the pre-ChatGPT credibility "
     "check; 2023 & 2024 are the real post-ChatGPT effects.")
table(["Year", "EMPLOYMENT effect", "Significant?", "WAGE effect", "Significant?"],
      [["2019 (pre)", "−3.9%", "yes — a warning sign*", "+1.5%", "yes*"],
       ["2021 (pre)", "−1.0%", "no", "+0.4%", "no"],
       ["2023 (post)", "+0.1%", "no", "−0.3%", "borderline"],
       ["2024 (post)", "+0.8%", "no", "−0.9%", "YES (p<0.001)"]],
      widths=[1.2, 1.7, 1.6, 1.3, 1.4])
bullet("**Employment: no AI effect.** The post-ChatGPT employment numbers are near zero and not significant — **no "
       "sign of AI destroying jobs.**", color=None)
bullet("**Wages: a real, growing effect.** More-exposed occupations show progressively **slower wage growth** "
       "(−0.3% in 2023, −0.9% in 2024). This is the ‘repricing’ signal.")
bullet("**A warning flag:** the 2019 employment number is *not* near zero. Something was already different about "
       "exposed occupations before ChatGPT — a **COVID footprint** — which we investigate thoroughly in Section 9.",
       color=AMBER)
figure(FIG / "fig1_event_study.png",
       "Figure 2. Event study. Blue = employment, orange = wages; each point is the effect for that year vs 2022, "
       "with 95% confidence bars. Wages (orange) drift downward after ChatGPT; employment (blue) stays flat post-2022.")

doc.add_heading("8.3  Supporting checks", level=2)
table(["Check", "What it showed"],
      [["Binary DiD (top vs bottom third)",
        "Wages −3.0% (significant). Employment +5.4% — but this flips when weighted, so we do NOT rely on it."],
       ["Placebo (fake 2022 shock in 2021)",
        "FAILED — confirms a pre-ChatGPT difference exists (the COVID footprint). Handled in Section 9."],
       ["Alternative exposure (α instead of β)",
        "Nearly identical results — conclusions don’t depend on the exposure choice. Good."],
       ["By wage level", "No employment effect in any wage group."],
       ["Drop-2019 + weighting", "Wage effect survives (still ≈ −0.9%). Employment effect does not — treat as zero."]],
      widths=[2.4, 4.1], fontsize=9.5)

doc.add_page_break()

# ================================================================= 9. COVID
doc.add_heading("9 · The COVID Problem (our most important robustness check)", level=1)
para("A careful reader (and any examiner) will ask: **“The jobs AI exposes are desk jobs — the same ones that went "
     "remote and sailed through COVID. Isn’t your ‘AI effect’ just the COVID recovery in disguise?”** This is the "
     "single biggest threat to our story, so we tested it head-on.")

doc.add_heading("9.1  Is the worry real? Yes.", level=2)
table(["Evidence", "Finding"],
      [["Correlation between AI exposure and teleworkability", "+0.64 — they overlap heavily"],
       ["COVID job loss (2019→21), Low-exposure third", "−12.0%"],
       ["COVID job loss (2019→21), High-exposure third", "−6.6% (they suffered far less)"]],
      widths=[3.9, 2.6])
para("So high-AI-exposure occupations really were the COVID-resilient, remote-capable ones. If we ignored this, we "
     "could easily mistake a COVID rebound for an AI effect.")

doc.add_heading("9.2  The decisive test: a ‘horse race’", level=2)
para("We put **both** variables — AI exposure **and** teleworkability — into the **same** model, each interacted "
     "with year. Whichever keeps its effect ‘wins.’ We also add each occupation’s **own COVID job-shock** as a "
     "control. The results:")
bullet("**Employment:** once we control for the COVID shock, the AI employment effect becomes **exactly zero.** "
       "Conclusion: post-2022 employment differences are **COVID recovery, not AI.** (A clean, honest null result.)",
       color=None)
bullet("**Wages:** the wage effect keeps its direction and dose-response, **but** because exposure and "
       "teleworkability are so intertwined (0.64), the AI wage effect **loses about half its size and its statistical "
       "significance** when both are included. We therefore **cannot cleanly claim it is ‘AI’ specifically** rather "
       "than a broader repricing of remote, cognitive knowledge work.", color=None)
figure(FIG / "fig4_covid_robustness.png",
       "Figure 3. Blue = raw AI effect; red = AI effect after removing remote-work. For employment (left) the effect "
       "was already ~zero; for wages (right) the red line shrinks toward zero — showing the overlap with remote work.")

callout("This limitation is not a failure — it is the **key scientific result** of Phase 1, and it directly "
        "motivates the next phase: to separate ‘AI’ from ‘remote work,’ we must look at **individual job postings** "
        "(where employers state AI-skill demand directly) and at **India** specifically. Aggregate occupation data "
        "has taken us as far as it honestly can.", fill="EAF1FB", bar=BLUE, bold_first="WHY THIS IS ACTUALLY USEFUL:")

# ================================================================= 10. CRITIQUE
doc.add_heading("10 · Critique — Is This Research-Worthy? Objections & Answers", level=1)
para("We hold our own work to the standard an IIM-A committee will apply. Our honest assessment: **yes, this is "
     "research-worthy — provided we frame it as strong *descriptive and suggestive-causal* evidence, not a "
     "hard causal proof.** Below are the objections we expect and how we answer each.")
table(["Likely objection", "Our answer"],
      [["“OEWS isn’t built to compare across years.”",
        "True — BLS pools 3 years per release. Our method reads only *relative* movement, and the pooling makes our "
        "estimates *conservative* (biased toward finding nothing). We can add monthly data as a cross-check."],
       ["“Your AI measure is really just remote work.” (the strongest objection)",
        "Partly correct (correlation 0.64) — and we show it openly rather than hide it. This is precisely why the "
        "project moves to job-posting-level India data, where AI demand is observed directly."],
       ["“Exposure isn’t the same as adoption or actual job loss.”",
        "Agreed. The score is *technical potential*, measured on US tasks at 2023 AI capability. The next phase’s "
        "job-posting index measures *realized* demand, complementing it."],
       ["“Your two ‘jobs’ results disagree.”",
        "The simple binary result isn’t robust to weighting; we therefore lead with the more reliable ‘no "
        "employment effect’ conclusion and say so plainly."],
       ["“Only two post-ChatGPT years — too early.”",
        "Fair. AI is still spreading. We frame findings as *early evidence* and plan to re-run as 2025–26 data "
        "arrives."],
       ["“This is US data for an India project.”",
        "Phase 1 establishes the *mechanism* rigorously; later phases do the India read-across and India-native "
        "job-posting analysis."]],
      widths=[2.5, 4.0], fontsize=9.5)

doc.add_heading("10.1  What makes it novel and strong", level=2)
bullet("Genuine, citable, reproducible data end-to-end — no simulated numbers.")
bullet("A standard, respected causal method (the same family used by leading economists on this exact topic).")
bullet("A **counter-narrative, honest finding** (‘repricing, not removing’) that is more defensible — and more "
       "interesting — than ‘AI destroys jobs.’")
bullet("We **found our own biggest weakness (COVID) and reported it transparently** — the hallmark of research-grade "
       "work, and a strong motivation for the phases to come.")

doc.add_heading("10.2  The most valuable next steps", level=2)
bullet("**Go micro & India** — analyse individual job postings, where AI-skill demand is stated explicitly "
       "(directly addresses the ‘remote-work’ objection).")
bullet("**Add a second employment source** (e.g., CPS/QCEW) to settle the small disagreement in the jobs results.")
bullet("**Study wage *spread*, not just the average** — does AI compress or widen pay within occupations? A novel "
       "angle.")

hrule()
para("Everything in this document is reproducible from the genuine data files and scripts in the project folder "
     "(`data/raw/`, `src/`, `outputs/`). An accompanying annotated Jupyter notebook "
     "(`Capstone_Phase1_AI_Workforce.ipynb`) lets you run every step interactively.", size=9.5, color=GREY,
     italic=True)

# ================================================================= 11. GLOSSARY
doc.add_page_break()
doc.add_heading("11 · Glossary of Terms", level=1)
gloss = [
    ("Occupation (SOC code)", "A standardized job category (e.g., 15-2041 = Statisticians). Our unit of analysis."),
    ("Panel", "A dataset following the same units (occupations) across several time periods (years)."),
    ("OEWS", "US government survey of employers giving employment counts and wages by occupation."),
    ("AI / LLM exposure", "The share of an occupation’s tasks an AI language model can meaningfully speed up (0–1)."),
    ("Teleworkability", "Whether a job can be done from home; our stand-in for COVID/remote-work exposure."),
    ("Treatment / Control", "Treatment = the thing whose effect we study (AI exposure). Control = a comparison used "
     "to net out unrelated changes."),
    ("Difference-in-Differences (DiD)", "Comparing the *change* in a treated group to the *change* in a comparison "
     "group, to isolate a causal effect."),
    ("Event study", "A DiD estimated separately for each year, to see the effect unfold over time and to test "
     "pre-existing trends."),
    ("Fixed effects", "Statistical controls that absorb whole categories of noise — here, permanent differences "
     "between occupations and economy-wide yearly shocks."),
    ("Parallel-trends / placebo", "Checks that treated and comparison groups behaved similarly *before* the event; "
     "if not, the design is suspect."),
    ("Standardized (z-)score", "A value re-expressed as ‘standard deviations from the average,’ so effects read as "
     "‘per +1 SD.’"),
    ("Log outcome", "Taking the logarithm of employment/wages so regression coefficients read as approximate "
     "percentage changes."),
    ("Statistically significant", "Unlikely to be due to chance (commonly, less than a 5% probability; ‘p < 0.05’)."),
    ("Cluster-robust standard errors", "An adjustment keeping confidence levels honest when an occupation’s "
     "observations across years are related."),
    ("Collinearity", "When two variables (here AI exposure & teleworkability) move together so closely the data "
     "can’t fully separate their individual effects."),
]
table(["Term", "Plain-English meaning"], [[t, d] for t, d in gloss], widths=[2.1, 4.4], fontsize=9.5)

out = ROOT / "Capstone_Phase1_Report.docx"
doc.save(str(out))
print("Saved:", out)
