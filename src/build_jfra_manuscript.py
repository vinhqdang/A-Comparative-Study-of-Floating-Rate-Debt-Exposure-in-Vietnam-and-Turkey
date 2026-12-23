"""
Build the complete submission package for Emerald's
Journal of Financial Reporting and Accounting (JFRA).

Generates:
  1. paper/jfra/manuscript_anonymized.docx   -- Double-anonymous main manuscript
  2. paper/jfra/tables.docx                  -- Separate file with Tables I-VI (Roman numerals)
  3. paper/jfra/figures/Figure_1.tif/.jpeg   -- 300 DPI figures (Arabic numerals)
     paper/jfra/figures/Figure_2.tif/.jpeg
     paper/jfra/figures/Figure_3.tif/.jpeg
     paper/jfra/figures_captions.docx        -- Separate figure captions + preview sheet
  4. paper/jfra/title_page_and_author_details.docx -- Separate non-anonymized title page & declarations
  5. paper/jfra/cover_letter.docx            -- Cover letter to the Editor of JFRA

Every number inside Tables I-VI is read directly from results/units/*.csv.
"""
from __future__ import annotations

import csv
import math
import pathlib
import re
from typing import Iterable

import docx
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor
import pymupdf

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES = ROOT / "results" / "units"
FIGS_SRC = ROOT / "paper" / "tex" / "figs"
OUT = ROOT / "paper" / "jfra"
FIGS_OUT = OUT / "figures"

OUT.mkdir(parents=True, exist_ok=True)
FIGS_OUT.mkdir(parents=True, exist_ok=True)

TITLE = (
    "Which Year's Money? Mixed Price Levels in Corporate Databases "
    "under IAS 29 Inflation Accounting"
)


# ---------------------------------------------------------------------------
# Styling & formatting helpers
# ---------------------------------------------------------------------------
def strip_metadata(doc: Document) -> None:
    """Remove all author-identifying metadata for double-anonymous peer review."""
    cp = doc.core_properties
    cp.author = ""
    cp.last_modified_by = ""
    cp.comments = ""
    cp.category = ""
    cp.keywords = ""
    cp.subject = ""
    cp.title = ""


def setup_document(doc: Document, double_spaced: bool = True, landscape: bool = False) -> None:
    for sec in doc.sections:
        if landscape:
            sec.page_width, sec.page_height = Inches(11.0), Inches(8.5)
            sec.top_margin = Inches(0.85)
            sec.bottom_margin = Inches(0.85)
            sec.left_margin = Inches(0.85)
            sec.right_margin = Inches(0.85)
        else:
            sec.page_width, sec.page_height = Inches(8.5), Inches(11.0)
            sec.top_margin = Inches(1.0)
            sec.bottom_margin = Inches(1.0)
            sec.left_margin = Inches(1.0)
            sec.right_margin = Inches(1.0)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
    pf = normal.paragraph_format
    pf.line_spacing = 2.0 if double_spaced else 1.15
    pf.space_after = Pt(6)
    pf.space_before = Pt(0)


def add_page_number_footer(doc: Document) -> None:
    for sec in doc.sections:
        footer = sec.footer
        p = footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        run = p.add_run()
        run.font.name = "Times New Roman"
        run.font.size = Pt(10)
        fld_begin = OxmlElement("w:fldChar")
        fld_begin.set(qn("w:fldCharType"), "begin")
        instr = OxmlElement("w:instrText")
        instr.set(qn("xml:space"), "preserve")
        instr.text = "PAGE"
        fld_end = OxmlElement("w:fldChar")
        fld_end.set(qn("w:fldCharType"), "end")
        run._r.append(fld_begin)
        run._r.append(instr)
        run._r.append(fld_end)


def add_rich_runs(p, text: str, font_size: int = 12, bold: bool = False, italic: bool = False) -> None:
    """
    Recursive inline markup parser supporting nested bold/italic/sub/sup:
      **bold**  -> bold
      *italic*  -> italic
      _{sub}    -> subscript
      ^{sup}    -> superscript
    """
    pattern = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|_\{[^}]+\}|\^\{[^}]+\})")
    for tok in pattern.split(text):
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**"):
            add_rich_runs(p, tok[2:-2], font_size=font_size, bold=True, italic=italic)
        elif tok.startswith("*") and tok.endswith("*"):
            add_rich_runs(p, tok[1:-1], font_size=font_size, bold=bold, italic=True)
        elif tok.startswith("_{") and tok.endswith("}"):
            r = p.add_run(tok[2:-1])
            r.bold = bold
            r.italic = italic
            r.font.subscript = True
            r.font.name = "Times New Roman"
            r.font.size = Pt(font_size)
        elif tok.startswith("^{") and tok.endswith("}"):
            r = p.add_run(tok[2:-1])
            r.bold = bold
            r.italic = italic
            r.font.superscript = True
            r.font.name = "Times New Roman"
            r.font.size = Pt(font_size)
        else:
            r = p.add_run(tok)
            r.bold = bold
            r.italic = italic
            r.font.name = "Times New Roman"
            r.font.size = Pt(font_size)


def add_para(
    doc: Document,
    text: str,
    align=WD_ALIGN_PARAGRAPH.LEFT,
    space_before: int = 0,
    space_after: int = 6,
    line_spacing: float | None = None,
    first_line_indent: float = 0.0,
    left_indent: float = 0.0,
    font_size: int = 12,
    keep_with_next: bool = False,
):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    if line_spacing is not None:
        pf.line_spacing = line_spacing
    if first_line_indent:
        pf.first_line_indent = Inches(first_line_indent)
    if left_indent:
        pf.left_indent = Inches(left_indent)
    pf.keep_with_next = keep_with_next
    add_rich_runs(p, text, font_size=font_size)
    return p


def add_h1(doc: Document, text: str):
    """Emerald first-level heading: bold."""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True
    r.font.name = "Times New Roman"
    r.font.size = Pt(12)
    return p


def add_h2(doc: Document, text: str):
    """Emerald second-level sub-heading: medium italics."""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.italic = True
    r.font.name = "Times New Roman"
    r.font.size = Pt(12)
    return p


def add_equation(doc: Document, eq_text: str, eq_num: str):
    """Centered display equation with right-aligned equation number using a borderless 2-col table."""
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tbl.columns[0].width = Inches(5.7)
    tbl.columns[1].width = Inches(0.8)
    # remove all borders
    tblPr = tbl._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/>'
        '<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
        "</w:tblBorders>"
    )
    tblPr.append(borders)
    c0, c1 = tbl.rows[0].cells
    c0.width = Inches(5.7)
    c1.width = Inches(0.8)
    c0.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    c1.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p0 = c0.paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.line_spacing = 1.15
    p0.paragraph_format.space_before = Pt(4)
    p0.paragraph_format.space_after = Pt(4)
    add_rich_runs(p0, eq_text, font_size=11)

    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p1.paragraph_format.line_spacing = 1.15
    p1.paragraph_format.space_before = Pt(4)
    p1.paragraph_format.space_after = Pt(4)
    add_rich_runs(p1, f"({eq_num})", font_size=11)


def add_marker(doc: Document, label: str):
    """Emerald placement marker for tables and figures."""
    add_para(
        doc,
        f"**[Insert {label} about here]**",
        align=WD_ALIGN_PARAGRAPH.CENTER,
        space_before=6,
        space_after=6,
        line_spacing=1.5,
    )


def set_cell_borders(cell, top=None, bottom=None):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = tcPr.first_child_found_in("w:tcBorders")
    if tcBorders is None:
        tcBorders = OxmlElement("w:tcBorders")
        tcPr.append(tcBorders)
    for edge, spec in [("top", top), ("bottom", bottom), ("left", "none"), ("right", "none")]:
        if spec is None:
            continue
        el = OxmlElement(f"w:{edge}")
        if spec == "none":
            el.set(qn("w:val"), "none")
        else:
            val, sz = spec
            el.set(qn("w:val"), val)
            el.set(qn("w:sz"), str(sz))
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), "000000")
        tcBorders.append(el)


def set_cell_margins(cell, top=60, bottom=60, left=80, right=80):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def add_academic_table(
    doc: Document,
    headers: list[str],
    rows: list[list[str] | str],
    col_aligns: list[str],
    font_size: int = 9,
):
    """
    Create a publication-style three-line (booktabs) table in Word.
    If an entry in `rows` is a string starting with 'PANEL:', render a spanning
    italic panel header row with a thin top/bottom rule.
    If an entry is 'RULE', add a subtle rule above the next row.
    """
    ncols = len(headers)
    # filter out RULE markers and track which data row indices need top rule
    actual_rows: list[tuple[str, object, bool]] = []
    next_rule = False
    for r in rows:
        if r == "RULE":
            next_rule = True
        elif isinstance(r, str) and r.startswith("PANEL:"):
            actual_rows.append(("panel", r[6:].strip(), next_rule))
            next_rule = False
        else:
            actual_rows.append(("data", r, next_rule))
            next_rule = False

    tbl = doc.add_table(rows=1 + len(actual_rows), cols=ncols)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = True

    # Remove default grid borders
    tblPr = tbl._tbl.tblPr
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/>'
            '<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
            "</w:tblBorders>"
        )
    )

    # Header row
    hdr_row = tbl.rows[0]
    trPr = hdr_row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    for j, h in enumerate(headers):
        cell = hdr_row.cells[j]
        set_cell_borders(cell, top=("single", 12), bottom=("single", 6))
        set_cell_margins(cell, top=60, bottom=60, left=70, right=70)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT if col_aligns[j] == "L" else WD_ALIGN_PARAGRAPH.RIGHT
        p.paragraph_format.line_spacing = 1.05
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h)
        r.bold = True
        r.font.name = "Times New Roman"
        r.font.size = Pt(font_size)

    # Body rows
    for idx, (kind, payload, has_top_rule) in enumerate(actual_rows):
        row = tbl.rows[idx + 1]
        is_last = idx == len(actual_rows) - 1
        if kind == "panel":
            merged = row.cells[0]
            for j in range(1, ncols):
                merged = merged.merge(row.cells[j])
            top_b = ("single", 6) if (idx > 0 or has_top_rule) else None
            set_cell_borders(merged, top=top_b, bottom=("single", 4))
            set_cell_margins(merged, top=70, bottom=50, left=70, right=70)
            p = merged.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.05
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(str(payload))
            r.italic = True
            r.bold = True
            r.font.name = "Times New Roman"
            r.font.size = Pt(font_size)
        else:
            vals = payload  # type: ignore
            for j, val in enumerate(vals):
                cell = row.cells[j]
                top_b = ("single", 4) if has_top_rule else None
                bot_b = ("single", 12) if is_last else None
                set_cell_borders(cell, top=top_b, bottom=bot_b)
                set_cell_margins(cell, top=45, bottom=45, left=70, right=70)
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT if col_aligns[j] == "L" else WD_ALIGN_PARAGRAPH.RIGHT
                p.paragraph_format.line_spacing = 1.05
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                add_rich_runs(p, str(val), font_size=font_size)
    return tbl


# ---------------------------------------------------------------------------
# CSV reading & formatting helpers (zero hand-typed table numbers)
# ---------------------------------------------------------------------------
def read_csv_rows(path: pathlib.Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def fmt_num(val, d: int = 1, pct: bool = False) -> str:
    if val is None or val == "":
        return "–"
    x = float(val)
    if not math.isfinite(x):
        return "–"
    if pct:
        x *= 100.0
    s = f"{x:.{d}f}"
    if s.startswith("-"):
        return "−" + s[1:]
    return s


def fmt_int(val) -> str:
    if val is None or val == "":
        return "–"
    x = float(val)
    if not math.isfinite(x):
        return "–"
    return f"{int(round(x)):,}"


def fmt_p(val) -> str:
    x = float(val)
    if not math.isfinite(x):
        return "–"
    if x < 0.001:
        return "<0.001"
    return f"{x:.3f}"


def cpi_label(key: str) -> str:
    spec = key.split(": ", 1)[1]
    parts = []
    for p in spec.split("/"):
        m = re.match(r"([A-Za-z]{3})(\d{2})", p)
        assert m is not None
        parts.append(f"{m.group(1)} 20{m.group(2)}")
    return " / ".join(parts)


# ---------------------------------------------------------------------------
# 1. Main Anonymized Manuscript
# ---------------------------------------------------------------------------
def build_main_manuscript() -> dict[str, int]:
    doc = Document()
    setup_document(doc, double_spaced=True)
    add_page_number_footer(doc)

    # Title
    add_para(
        doc,
        f"**{TITLE}**",
        align=WD_ALIGN_PARAGRAPH.LEFT,
        space_before=0,
        space_after=12,
        line_spacing=1.5,
        font_size=14,
    )

    # Structured Abstract (Emerald JFRA mandatory format, <= 250 words total incl. keywords & paper type)
    add_h1(doc, "Abstract")

    abstract_items = [
        (
            "**Purpose** – Under IAS 29, firms in hyperinflationary economies restate comparative figures into current-period purchasing power. Databases retaining the latest version of each year therefore splice different price levels without disclosure. This paper develops a data-only method to detect and correct mixed units and quantifies their impact on financial reporting analysis."
        ),
        (
            "**Design/methodology/approach** – Using the cash-flow identity that opening cash equals prior closing cash, we identify measuring-unit shifts from published consumer price index ratios across 585 Turkish listed non-financial firms (2015–2025), validate units against filings and a second vendor, test external validity in Argentina (IAS 29) and Poland (placebo), and use Vietnam as a low-inflation borrowing-cost benchmark."
        ),
        (
            "**Findings** – Cash roll-forward ratios equal 1 for 96–98% of Turkish firms in 2017–2021, whereas 88% match published price-index ratios in 2022 (versus ~2% by chance). Own-year CPI deflation implies median real debt rose 34% in 2022, when in consistent units it fell 11%. Borrowing-cost increases (2022–2024) are understated by 31%. Fixed-effects regressions remain robust unless treatment correlates with restatement (bias up to 0.46 log points)."
        ),
        (
            "**Practical implications** – Researchers, analysts and data vendors should run the cash test, log download vintages, convert units before deflating and report unit-bias diagnostics."
        ),
        (
            "**Originality/value** – To the author's knowledge, this is the first empirical study to document, decode and correct undisclosed mixed purchasing-power units created by IAS 29 comparatives in corporate databases."
        ),
        (
            "**Keywords** – Inflation accounting, IAS 29, Financial reporting comparability, Corporate databases, Emerging markets, Türkiye"
        ),
        ("**Paper type** – Research paper"),
    ]
    for item in abstract_items:
        add_para(doc, item, space_after=4, line_spacing=1.5)

    abs_plain = " ".join(re.sub(r"\*", "", s) for s in abstract_items)
    abs_words = len([w for w in abs_plain.split() if re.search(r"[A-Za-z0-9]", w)])

    # Page break before Introduction
    doc.add_page_break()

    # Section 1: Introduction
    add_h1(doc, "1. Introduction")

    add_para(
        doc,
        "In a widely used commercial financial database, the Turkish oil refiner Tüpraş reports revenue of 152 billion lira in 2021 and 917 billion lira in 2022. Part of that jump reflects inflation and higher oil prices. A third part reflects neither: the 2021 figure is stated in 2021 purchasing power, whereas the 2022 figure is stated in December 2023 purchasing power. Nothing in the database's metadata, currency label or footnotes discloses this shift.",
    )
    add_para(
        doc,
        "The cause is not an accounting error, but an international standard working as designed. Under International Accounting Standard 29 (*Financial Reporting in Hyperinflationary Economies*, IAS 29), entities with a hyperinflationary functional currency state financial statements in the measuring unit current at the balance-sheet date (International Accounting Standards Board, 1989). Crucially, IAS 29 paragraph 34 extends this rule to all prior-period comparatives so the two columns of one annual report are comparable. Every fiscal year is therefore published at least twice in distinct price levels. A database storing the latest version of each year splices 2022 in December 2023 money, 2023 in December 2024 money and 2024 in December 2025 money alongside earlier nominal years. Because IAS 29 depends on functional currency, firms reporting to a US-dollar or euro functional currency do not restate, so measuring units also diverge across firms within the same calendar year.",
    )
    add_para(
        doc,
        "Turkish listed companies first applied IAS 29 (locally TMS 29) for periods ending on or after 31 December 2023, including the restated 2022 comparative column (Public Oversight, Accounting and Auditing Standards Authority (KGK), 2023). This period overlaps directly with the monetary-tightening episode that researchers and analysts most wish to study: beginning in mid-2023, the Central Bank of the Republic of Türkiye raised its policy rate from 9% at end-2022 to 50% in March 2024. Researchers, analysts and credit officers downloading corporate panels to study this episode receive undisclosed mixed price levels.",
    )
    add_para(
        doc,
        "This paper makes three contributions to financial reporting research and accounting practice. First, it introduces a data-only forensic diagnostic requiring no original PDF filings. Because cash is a monetary item, opening cash in year *t* equals closing cash in year *t* − 1 in nominal accounts; when consecutive database columns use different measuring units, their ratio equals a published consumer price index (CPI) ratio. The cash roll-forward test therefore recovers each firm-year's exact purchasing-power date, enabling conversion to consistent units. In 2022, 88.0% of computable Turkish ratios match a published CPI ratio within 0.4%, versus 1.5% expected by chance.",
    )
    add_para(
        doc,
        "Second, we quantify how mixed units distort empirical analysis across research designs. Levels and growth rates are severely distorted: own-year CPI deflation implies median real debt rose 34.3% in 2022, whereas in consistent units it fell 11.3%. By contrast, within-country two-way fixed-effects regressions are resilient for standard pre-period firm characteristics: we prove the exact finite-sample bias equals the regression coefficient of log measuring unit on treatment (≤0.011 log points across five balance-sheet exposures). When treatment correlates with restatement status, however, bias reaches 0.460 log points in a single year. Same-column ratios are invariant, whereas cross-column ratios—notably implied borrowing costs—are biased, understating the 2022–2024 borrowing-cost rise by 31%.",
    )
    add_para(
        doc,
        "Third, we document two related financial-statement hazards: a major Turkish vendor's \"financial expenses\" line has a median of 1.8 to 3.2 times standalone interest expense and reacts to exchange-rate depreciation, and ten-year annual statements are too noisy to classify firms by floating-rate debt exposure. The mixed-unit mechanism is general: it recurs in Argentina (Yahoo Finance), is absent in Poland (placebo) and will arise wherever jurisdictions enter or exit hyperinflationary reporting. Section 2 reviews related literature; Section 3 develops the methodology; Section 4 describes the data; Section 5 presents empirical evidence; Section 6 measures consequences; Section 7 examines bundled expenses and exposure noise; Section 8 outlines practical protocols for researchers, practitioners, vendors and standard-setters, discusses limitations and concludes.",
    )

    # Section 2: Literature review
    add_h1(doc, "2. Literature review")

    add_h2(doc, "2.1 Financial reporting under inflation and statement comparability")
    add_para(
        doc,
        "Prior inflation-accounting research focuses on value relevance and decision usefulness: Gordon (2001) compares historical-cost, general price-level and replacement-cost accounting in Mexico; Barniv (1999) examines inflation-adjusted earnings during hyperinflation; Davis-Friday and Gordon (2005) trace valuation roles of book equity, earnings and cash flows through Mexico's 1994 crisis; Chamisa (2007) surveys Zimbabwean analysts' use of IAS 29 statements; Konchitchki (2011) demonstrates that omitting inflation distorts performance and stock returns even under moderate inflation; and Saçan (2024) links inflation to Turkish manufacturing ratios. More broadly, De Franco *et al.* (2011) establish that financial statement comparability lowers information costs and improves analyst forecast accuracy.",
    )
    add_para(
        doc,
        "Those studies compare adjusted and unadjusted figures for the same firm-period. We address a distinct comparability breakdown grounded in the IASB's *Conceptual Framework for Financial Reporting*, which defines comparability as the qualitative characteristic enabling users to identify similarities in, and differences among, items both across entities and across reporting periods. IAS 29 achieves single-report comparability by restating prior-year comparatives into current purchasing power, yet when an accounting information system splices successive restated columns into one longitudinal panel, inter-temporal and cross-sectional comparability break down simultaneously. Searches of Crossref and the web in December 2026 [1] found technical guidance on restating IAS 29 comparatives, but no empirical study of how restated comparatives enter commercial research databases or bias empirical accounting research.",
    )

    add_h2(doc, "2.2 Database integrity, reporting vintages and vendor coding")
    add_para(
        doc,
        "Scrutiny of commercial databases spans CRSP and Compustat (Rosenberg and Houglet, 1974), Thomson Datastream (Ince and Porter, 2006), XBRL-versus-Compustat discrepancies (Chychyla and Kogan, 2015), Orbis sampling protocols (Kalemli-Özcan *et al.*, 2024) and vendor miscoding of IFRS compliance (Alsarghali *et al.*, 2025). Closest in spirit are Ljungqvist *et al.* (2009) on retrospective alterations in analyst recommendations and Croushore and Stark (2001) on macroeconomic data vintages.",
    )
    add_para(
        doc,
        "Crucially, the IAS 29 mixed-unit problem involves no transcription errors: every 2022 value verified against Turkish annual reports agrees with the published filings to their reporting precision (thousands of lira, and millions for Ford Otosan). The distortion lies purely in combining vintages with different measuring units, so routine filing spot-checks will not expose it.",
    )

    add_h2(doc, "2.3 Corporate financial statements and monetary transmission")
    add_para(
        doc,
        "This study originated in an investigation of monetary policy transmission, where researchers rely on firm size, leverage, liquidity and debt maturity (Gertler and Gilchrist, 1994; Ippolito *et al.*, 2018; Ottonello and Winberry, 2020; Cloyne *et al.*, 2023). The sharpest evidence on floating-rate exposure uses credit registries (Şengül and Çinko, 2026) or footnote disclosures (Faulkender, 2005; Chava and Purnanandam, 2007). Where registries are unavailable, empirical work relies on commercial annual statements—precisely where mixed price levels, bundled expenses and estimation noise arise.",
    )

    # Section 3: Institutional background and methodology
    add_h1(doc, "3. Institutional background and methodology")

    add_h2(doc, "3.1 IAS 29 mechanics and Turkish adoption")
    add_para(
        doc,
        "IAS 29 applies when an entity's functional currency belongs to a hyperinflationary economy—typically signalled by cumulative three-year inflation approaching or exceeding 100% alongside qualitative indicators (IAS 29, paragraph 3). Three technical rules govern database ingestion. First, all items are stated in balance-sheet-date purchasing power: monetary items (cash, receivables, debt) are already current, whereas non-monetary items (plant, inventory, equity) and income-statement flows are indexed from transaction dates, with net monetary gains or losses recognised in profit or loss. Second, under IAS 29 paragraph 34, all prior-year comparatives—monetary items included—are multiplied by the year's price-index change so that comparative cash represents the same physical balance expressed in current purchasing power. Third, applicability depends strictly on functional currency: dollar- or euro-functional reporters do not restate under IAS 29 even when presenting in lira.",
    )
    add_para(
        doc,
        "International practice has treated Türkiye as hyperinflationary since H1 2022, and KGK mandated IAS 29/TMS 29 for periods ending on or after 31 December 2023, including 2022 comparatives (KGK, 2023). Thus, 2022 statements exist in two authoritative versions: nominal (as originally filed) and restated to December 2023 purchasing power (in 2023 annual reports).",
    )

    add_h2(doc, "3.2 Notation and the cash roll-forward test")
    add_para(
        doc,
        "Let *C*_{s} denote the CPI at date *s*, and *P*_{it} the price level in which a database states firm *i*'s financial statements for fiscal year *t* (*P*_{it} = *C*_{t} if nominal; *P*_{it} = *C*_{u} if restated to date *u*). Constant-price value is *X*_{it}/*P*_{it} and nominal value is *X*_{it}(*C*_{t}/*P*_{it}); standard own-year CPI deflation (*X*_{it}/*C*_{t}) overstates real values by *P*_{it}/*C*_{t}. Define the cash roll-forward ratio *R*_{it} as opening cash in year *t* divided by closing cash in year *t* − 1 from the cash-flow statement.",
    )
    add_para(
        doc,
        "**Proposition 1 (Cash roll-forward).** *Suppose opening cash for year t and closing cash for year t − 1 represent the same nominal cash balance. Then:*",
        keep_with_next=True,
    )
    add_equation(
        doc,
        "*R*_{it} = *C*_{t−1}/*P*_{i,t−1}  (nominal *t*);   "
        "*C*_{u}/*P*_{i,t−1}  (restated to *u*);   "
        "(*C*_{t−1}/*P*_{i,t−1})(*C*_{u}/*C*_{t})  (nominal *t* index-scaled to *u*).",
        "1",
    )
    add_para(
        doc,
        "All proofs appear in the Appendix. Under nominal accounts, *R*_{it} = 1; when nominal 2021 precedes December 2023-stated 2022, *R*_{i,2022} = *C*_{Dec2023}/*C*_{Dec2021} = 2.707. The third branch captures columns uniformly multiplied by a CPI factor by a data vendor even though the firm's own accounts were not restated (*index-scaled*, Section 5.3).",
    )

    add_h2(doc, "3.3 Recovering the measuring unit")
    add_para(
        doc,
        "Initialising *P*_{i,2021} = *C*_{Dec2021}, we march forward recursively, matching *R*_{it} to the closest permitted value in Equation (1) across candidate dates *u* ∈ {Dec 2022–Dec 2025, Mar 2026, Jun 2026}. Vendor index-scaling is permitted from 2024 (both vendors report identical revenues through 2023). If no candidate lies within 0.4%, decoding halts and that firm-year and later years remain undecoded; zero free parameters are estimated.",
    )
    add_para(
        doc,
        "Two small groups require explicit handling in 2022. For 33 firms, *R*_{i,2023} = 1.444 (confirming 2022 is in December 2023 money), yet *R*_{i,2022} equals 1 (22 firms) or 1.648 (11 firms)—consistent with restated IPO prospectuses or incomplete opening-cash restatement; their pre-2022 columns are marked undecoded. For five firms, cash-flow closing cash equals balance-sheet cash divided by 2023 inflation, indicating balance-sheet-only restatement; we date them by the balance sheet.",
    )

    add_h2(doc, "3.4 Analytical consequences for regressions and ratios")
    add_para(
        doc,
        "In the canonical two-way fixed-effects specification",
        keep_with_next=True,
    )
    add_equation(
        doc,
        "log *X*_{it} = *α*_{i} + *λ*_{t} + *β* (*E*_{i} × Post_{t}) + *ε*_{it},",
        "2",
    )
    add_para(
        doc,
        "where *E*_{i} is a pre-period firm characteristic, linear algebra yields an exact finite-sample identity:",
    )
    add_para(
        doc,
        "**Proposition 2 (Exact regression bias).** *Let β̂^{del} and β̂^{con} denote the OLS estimates of β from delivered and constant-price data on identical observations. Then β̂^{del} − β̂^{con} = γ̂, where γ̂ is the coefficient on E_{i} × Post_{t} when log P_{it} replaces log X_{it} in Equation (2).*",
    )
    add_para(
        doc,
        "If all firms switch units simultaneously, year fixed effects *λ*_{t} absorb log *P*_{it} completely and *γ̂* = 0; bias arises solely if *E*_{i} predicts restatement status or date *u*. In cross-country comparisons, however, the full mean gap between *P*_{it} and *C*_{t} loads onto the hyperinflationary country.",
    )
    add_para(
        doc,
        "Same-column ratios cancel units, whereas cross-column ratios—notably implied borrowing cost,",
        keep_with_next=True,
    )
    add_equation(
        doc,
        "*r*_{it} = Interest expense_{it} / [0.5 (*D*_{it} + *D*_{i,t−1})],",
        "3",
    )
    add_para(
        doc,
        "with *D* total financial debt—do not.",
    )
    add_para(
        doc,
        "**Proposition 3 (Cross-column ratios).** *Let k = P_{it}/P_{i,t−1}. For positive interest and debt balances, delivered r_{it} divided by consistent r_{it} (with lagged debt converted to column t's unit) equals (D_{it} + k D_{i,t−1}) / (D_{it} + D_{i,t−1}), strictly between 1 and k whenever k ≠ 1.*",
    )
    add_para(
        doc,
        "With rising prices (*k* > 1), delivered borrowing costs are overstated, and time-varying *k* distorts their path. **Remark 1 (Measuring unit versus measurement basis):** Dividing by *P*_{it} restores a common purchasing-power unit but does not reverse IAS 29's shift from historical cost to indexed cost for plant and equity; monetary balances and annual flows (debt, cash, revenue, interest) are largely unaffected, so our growth analyses rely primarily on debt and revenue.",
    )

    # Section 4: Data and sample
    add_h1(doc, "4. Data and sample")
    add_para(
        doc,
        "Our primary Turkish dataset is İş Yatırım, a major brokerage redistributing standardised Borsa Istanbul filings for 585 non-financial firms (2010–2025, analysed from 2015), including cash flows, net foreign-currency positions and exports (downloaded August 2026). Our second vendor is Yahoo Finance (4–5 annual reports per firm; Turkish income/balance items downloaded August 2026, cash flows December 2026), used for out-of-sample unit validation, standalone interest expense and cross-country replication across 59 Argentine tickers (54 usable; IAS 29) and 100 random Polish firms (non-hyperinflationary placebo). We also verify selected figures directly against published reports of five large Turkish firms (Tüpraş, Arçelik, BİM, Ford Otosan and Pegasus).",
    )
    add_para(
        doc,
        "Turkish CPI, USD/TRY rates and policy rates come from the Bank for International Settlements; Argentine CPI is from INDEC. For our low-inflation benchmark (Sections 6.4 and 7.2), we use 693 Vietnamese listed non-financial firms (2011–2025) and World Bank average lending rates. Both Turkish vendors cover active 2026 listings (so growth reflects survivors), and the cash test requires positive consecutive cash balances (550 of 568 Turkish firms observed in 2022).",
    )

    # Section 5: Empirical evidence of mixed price levels
    add_h1(doc, "5. Empirical evidence of mixed price levels")

    add_h2(doc, "5.1 The cash roll-forward test in Türkiye")
    add_para(
        doc,
        "Figure 1 plots *R*_{it} by year and Table I (Panel A) tabulates exact cluster frequencies. From 2017 to 2021, *R*_{it} = 1 for 96.2%–97.8% of firms. In 2022, only 16.2% equal 1, while 69.5% cluster tightly at 2.707—matching the published December 2023/December 2021 CPI ratio (2.7067) to three decimal places. Modal ratios track published CPI ratios in every subsequent year: 1.444 in 2023 (76.3%; CPI 1.4438), 1.309 in 2024 (90.0%; CPI 1.3089) and 1.178 in 2025 (50.0%; June 2026/December 2025 CPI 1.1776), alongside a secondary cluster at 1.1004 (March 2026/December 2025).",
    )
    add_marker(doc, "Figure 1")
    add_marker(doc, "Table I")
    add_para(
        doc,
        "Thus, 2022 is stored in December 2023 purchasing power, 2023 in December 2024 money, 2024 in December 2025 money and 2025 in March or June 2026 money depending on each firm's latest interim report—so units even differ across restating firms within 2025. Because a June 2026 interim income statement compares only H1 2025 rather than full-year 2025, the brokerage must scale annual columns by CPI itself. Tüpraş confirms this: its database 2025 assets (697.099 billion lira) equal its originally filed December 2025 figure (591.974 billion) multiplied by the published index ratio (1.1776), differing marginally from its June 2026 restated filing (697.097 billion). The cash test detects preparer and vendor restatement identically.",
    )

    add_h2(doc, "5.2 Reliability and external validation of recovered units")
    add_para(
        doc,
        "Under the 0.4% matching rule of Section 3.3, 484 of 550 Turkish ratios in 2022 (88.0%) match a permitted CPI ratio (versus 1.5% expected by chance on [0.5, 4]); tightening four-fold to 0.1% reduces the match rate only to 82.7% (chance: 0.4%). Cumulative decoded shares decline to 69% by 2025 primarily because the recursive decoder halts conservatively after any unmatched year rather than guessing across gaps; unmatched observations include firms with non-December fiscal year-ends.",
    )
    add_para(
        doc,
        "Two out-of-sample checks validate recovered units using information untouched by the decoder. First, Table II (Panel A) confirms that every 2022 revenue, asset and opening-cash figure checked for Tüpraş, Arçelik, BİM and Ford Otosan matches the 2023 annual report's December 2023-stated comparative column (ratio 1.0000). Second, Table II (Panel B) tests whether cash-recovered units predict brokerage-to-Yahoo *revenue* ratios. Because Yahoo appears to update only from annual reports whereas the brokerage updates with interim reports, brokerage 2025 revenue should exceed Yahoo's by 10.0% or 17.8%: this holds for 94.0% of restated firms (96.9% of index-scaled firms), with 0.0% matching 1.",
    )
    add_para(
        doc,
        "The cross-vendor check is informative for 2025 and for index-scaled firms in 2024 (median ratio 1.309; 92.3% matching prediction versus 3.8% matching 1). For restated firms in 2022–2024, both vendors draw from the same report or restate to the same date (88.7% matching at 1.000 in 2024), so agreement there says little. For 2022, the evidence therefore rests on the cash test itself and the company reports.",
    )
    add_marker(doc, "Table II")

    add_h2(doc, "5.3 Index-scaled foreign-currency reporters")
    add_para(
        doc,
        "Thirty-five firms in 2024 and 42 in 2025—including dollar- or euro-functional reporters Pegasus, Turkish Airlines and Erdemir—are index-scaled by the brokerage (2024 multiplied by 1.309) but left unscaled in Yahoo Finance. Pegasus's June 2026 interim report confirms vendor scaling: filed December 2025 comparative assets are 410.168 billion lira, whereas the database reports 483.008 billion (exact ratio 1.1776; Table II, Panel A). Because the brokerage applies blanket CPI scaling from 2025 accounts onward regardless of functional currency, assuming foreign-currency reporters are immune fails from 2024.",
    )

    add_h2(doc, "5.4 Cross-vendor and cross-country evidence")
    add_para(
        doc,
        "Table I (Panel B) replicates the cash test in Yahoo Finance across Argentina, Poland and Türkiye. In Türkiye, 71.6% show 1.444 in 2023 and 71.5% show 1.309 in 2024, reverting to 1.000 for 92.7% in 2025 (both 2024 and 2025 come from the 2025 annual report)—confirming break locations shift with vendor updating rules and download dates. In Argentina, modal non-unit ratios equal 2.178 in 2023 (60.0%; INDEC CPI 2.178 in 2024) and 1.315 in 2024 (48.1%; CPI 1.316 in 2025), while six June-year-end firms cluster at 1.335 in 2025 (June 2026/June 2025 CPI 1.3355). In Poland (placebo), 92.2%–98.9% equal 1 with no recurring non-unit ratio.",
    )

    # Section 6: Consequences for financial analysis and empirical research
    add_h1(doc, "6. Consequences for financial analysis and empirical research")

    add_h2(doc, "6.1 Firm growth and cross-country level comparisons")
    add_para(
        doc,
        "Table III and Figure 2 compare median Turkish growth as delivered, deflated by own-year CPI and in consistent units. In 2022, own-year CPI deflation implies median real debt surged 34.3%, when consistent units show an 11.3% contraction; real revenue appears to jump 124.8% versus 22.8%, and real assets 98.1% versus 22.7% (assets also reflect indexed cost).",
    )
    add_marker(doc, "Table III")
    add_marker(doc, "Figure 2")
    add_para(
        doc,
        "After 2022, disinflation reverses the bias: own-year deflation understates real debt growth (−19.9% versus −10.3% in 2023; −3.6% versus +11.1% in 2025), fabricating a spurious 2022 credit boom and post-2023 slump coinciding with monetary tightening. Mean log gaps between delivered units and calendar-year CPI are 0.43 (2022), 0.33 (2023), 0.27 (2024) and 0.14 (2025), transmitting directly into cross-country comparisons.",
    )

    add_h2(doc, "6.2 Within-country fixed-effects regressions and event studies")
    add_para(
        doc,
        "Table IV (Panel A) estimates Equation (2) for log debt and log assets over 2017–2025 (Post_{t} = 1 from 2022) to compare delivered and consistent-unit estimators. Across five standardised pre-period characteristics (FX debt exposure, export share, short-term debt share, leverage and size), exact Proposition 2 bias never exceeds 0.011 log points. None of the qualitative conclusions change, because in this sample these traits correlate only weakly with restatement status—an empirical fact that must be verified rather than assumed.",
    )
    add_marker(doc, "Table IV")
    add_para(
        doc,
        "The final two rows of Panel A show what happens when treatment aligns with restatement. For the 34 firms remaining nominal in 2022–2023, delivered data show a statistically significant −0.292 log-point drop in total assets (*p* = 0.012), whereas consistent units yield −0.080 (*p* = 0.498), revealing a pure unit bias of −0.213 (debt exhibits a similar −0.209 bias, though neither debt estimate is significant).",
    )
    add_para(
        doc,
        "Panel B disaggregates total assets by year. Delivered data show a sharp −0.636 log-point collapse in 2022 relative to 2021, of which −0.460 log points (72%) is unit bias (and −0.349 in 2023). Once vendor scaling begins in 2024, the unit bias vanishes (0.010). Although pre-trends and indexed-cost remeasurement also contribute, an event study using foreign-currency reporting as treatment would mistake the 2022 unit jump for an abrupt economic shock.",
    )

    add_h2(doc, "6.3 Leverage and the measurement-basis break")
    add_para(
        doc,
        "Under IAS 29, indexing historical plant and equity raises book assets without changing debt, mechanically lowering book leverage even in consistent units. Median debt-to-assets for restated Turkish firms fell from 0.21 (2021) to 0.15 (2022) and 0.12 (2023); relative to the 34 non-restated firms, the post-2021 decline is 2.8 percentage points (s.e. 2.9), too imprecise to separate accounting remeasurement from real debt erosion. Book leverage across IAS 29 adoption should therefore be treated as a structural series break.",
    )

    add_h2(doc, "6.4 Implied borrowing costs and financial ratios")
    add_para(
        doc,
        "Vietnam (no IAS 29) confirms Equation (3) works well when units are clean: over 2011–2023, median implied borrowing cost correlates at 0.98 with average bank lending rates in levels and 0.87 in annual changes (Figure 3, right). In Türkiye (Table V, Panel A; Figure 3, left), delivered borrowing costs exceed consistent nominal-unit costs (using revenue-aligned Yahoo interest expense) by 5.5 percentage points in 2022 (21.9% versus 16.4%), narrowing to 1.0 point in 2025.",
    )
    add_para(
        doc,
        "Because the upward error is largest in 2022, delivered data flatten the subsequent tightening cycle. Across 287 firms observed in both 2022 and 2024, consistent borrowing costs rise 10.1 points (15.4% to 25.5%) versus 7.0 points delivered (20.5% to 27.5%)—a 31% understatement (28 versus 19 cents per policy-rate point, descriptive given credit controls and currency shifts). Across outlier caps from 50% to none (Panel B), delivered data understate the rise by 29%–42%.",
    )
    add_para(
        doc,
        "The same cross-column logic extends to standard accounting ratios. Same-column ratios—such as operating margin, interest coverage or return on closing assets—are invariant because *P*_{it} cancels identically. Ratios dividing a year-*t* flow by a two-year average stock (such as return on average assets or equity) inherit Proposition 3's factor: whenever *k* = *P*_{it}/*P*_{i,t−1} > 1, delivered ratios are magnified in absolute magnitude (upward for profitable firms and more negative for loss-making firms). Ratios dividing by a lagged stock alone scale by the full factor *k*, while balance-sheet accruals and investment measures constructed from changes across columns (*X*_{it} − *X*_{i,t−1}) are distorted in the numerator as well.",
    )
    add_marker(doc, "Figure 3")
    add_marker(doc, "Table V")

    # Section 7: Additional financial-statement measurement hazards
    add_h1(doc, "7. Additional financial-statement measurement hazards")

    add_h2(doc, "7.1 Bundled financial expenses are not interest expense")
    add_para(
        doc,
        "Before 2022, the brokerage database provides only \"financial expenses\", bundling interest with IAS 21 foreign-exchange losses on monetary debt, bank commissions and trade-credit financing. Median financial expenses run 1.77 to 3.20 times standalone Yahoo interest expense in 2022–2025 (Table VI, Panel A).",
    )
    add_para(
        doc,
        "Panel B tests exchange-rate contamination via two-way fixed-effects regressions. Over 2016–2021 (pre-IAS 29), financial expenses over assets rise with lagged net FX debt interacted with lira depreciation (0.221, s.e. 0.037): a firm with 30% net FX debt over assets records 2.6% of assets in extra expenses during a 40% depreciation year, comparable to 3.2% median standalone interest over assets in 2022–2025.",
    )
    add_para(
        doc,
        "Two qualifications apply. Standalone interest expense itself rises with FX debt and depreciation in 2022–2025 (0.130, s.e. 0.054) because FX interest costs more in lira, and the excess of financial expenses over interest is larger for firms without net FX debt (4.7% versus 1.6% of assets), implicating gross FX losses, trade-payable financing and fees. Regardless of split, bundled financial expenses must never proxy for interest expense.",
    )
    add_marker(doc, "Table VI")

    add_h2(doc, "7.2 Noise limits of annual statements for repricing exposure")
    add_para(
        doc,
        "Because annual statements rarely disclose floating-rate debt shares, researchers sometimes estimate firm-level interest-rate betas by regressing annual implied borrowing cost on market rates (controlling for depreciation). Testing this across 502 Vietnamese firms (2012–2022, median 11 years) and 256 Turkish firms (2012–2021, median 10 years, pre-IAS 29) yields mean split-half correlations of just 0.044 (Vietnam) and 0.051 (Türkiye).",
    )
    add_para(
        doc,
        "Low reliability does not prove that true exposure is unstable. Simulating *perfectly permanent* exposures with matched sample length, residual variance and cross-sectional dispersion—where estimation noise accounts for roughly 53% of full-window dispersion in both countries—yields mean split-half correlations of 0.079 (95% range: 0.003–0.151) in Vietnam and 0.062 (−0.024–0.137) in Türkiye, fully encompassing the observed values.",
    )
    add_para(
        doc,
        "Analogous to classic precision limits in equity-beta estimation (Blume, 1971; Vasicek, 1973)—where daily market returns cure noise in a way annual accounts cannot—ten annual observations cannot distinguish permanent from transitory exposure. Classifying firms by estimated interest-rate betas from annual accounts is therefore unreliable, and a null result is uninformative; measuring repricing exposure reliably requires loan-level credit registries or IFRS 7 interest-rate-risk disclosures.",
    )

    # Section 8: Practical implications, limitations and conclusion
    add_h1(doc, "8. Practical implications, limitations and conclusion")

    add_h2(doc, "8.1 Practical protocol and stakeholder implications")
    add_para(
        doc,
        "Researchers and analysts using firm panels from any IAS 29 jurisdiction should adopt six routine checks:",
        space_after=4,
    )
    steps = [
        "1. **Run the cash roll-forward test first:** Tabulate opening over prior closing cash by year; non-unit clusters matching CPI ratios diagnose mixed units.",
        "2. **Log download date and updating policy:** Record whether vendors refresh history from annual reports, interim reports or proprietary scaling.",
        "3. **Convert measuring units before deflating:** Deflate by recovered *P*_{it}, never blindly by calendar-year CPI *C*_{t}.",
        "4. **Align multi-column ratios:** Convert lagged stocks (average debt, accruals, investment) to the current column's unit.",
        "5. **Report Proposition 2 bias:** Regress log *P*_{it} on treatment to quantify exact finite-sample regression bias.",
        "6. **Guard controls and leverage breaks:** Do not treat foreign-currency reporters as clean controls (especially if vendor-scaled), and treat adoption-year book leverage as a series break.",
    ]
    for s in steps:
        add_para(doc, s, left_indent=0.25, space_after=3)
    add_para(
        doc,
        "These findings also carry actionable implications for accounting practice and market infrastructure. For financial analysts, credit-rating agencies and bank credit-scoring teams, automated screening models that pull multi-year ratios from commercial feeds without unit verification will misstate corporate debt growth, profitability and debt-service capacity around hyperinflationary transitions. Point-in-time feeds avoid pre-adoption mixed units, yet they cannot eliminate the break once subsequent reports appear solely in restated form. Commercial data vendors should publish an explicit \"purchasing-power date\" metadata field alongside reporting currency and cease applying undocumented blanket CPI scaling to foreign-currency functional reporters. Finally, standard-setters and regulators (IASB, KGK) can safeguard digital comparability via XBRL tags distinguishing nominal from IAS 29 restated comparatives.",
    )

    add_h2(doc, "8.2 Limitations and future research")
    add_para(
        doc,
        "Measuring units are inferred from cash identities and verified against filings for five large firms; 12%–31% of firm-years remain undecoded (typically smaller or non-December filers), and conversion assumes year-end CPI restatement for all flows. Evidence covers one national brokerage and Yahoo Finance, a modest Argentine sample and survivor-conditioned Turkish growth. Applying the cash roll-forward test to major subscription databases—Compustat Global, Orbis, Capital IQ and Worldscope—and studying exits from hyperinflationary status are priorities for future research.",
    )

    add_h2(doc, "8.3 Conclusion")
    add_para(
        doc,
        "IAS 29 makes two columns of one annual report comparable while rendering columns across successive reports incomparable. In Turkish corporate databases, undisclosed mixed measuring units fabricate a spurious 2022 credit boom and post-2023 slump, inflate borrowing costs and hide 31% of their 2022–2024 increase, while biasing fixed-effects regressions whenever treatment correlates with restatement. Because two cash-flow lines and a published CPI suffice to diagnose and correct the distortion, routine unit verification—supported by vendor purchasing-power metadata—should become standard in hyperinflationary financial reporting research.",
    )

    # Endnotes
    add_h1(doc, "Endnotes")
    add_para(
        doc,
        "[1] Searches of Crossref and the web (December 2026) combined \"IAS 29\", \"TMS 29\" and \"hyperinflation\" with \"comparatives\", \"database\", \"panel\" and \"purchasing power\" in English and Turkish.",
        space_after=6,
    )

    # Anonymized Statements (AI disclosure & Data Availability without identifying author)
    add_h1(doc, "Statements and Declarations")
    add_para(
        doc,
        "**Declaration of generative AI and AI-assisted technologies.** During the preparation of this manuscript, generative AI tools were used to support editing and formatting. All empirical analyses, code verification and substantive claims were reviewed and verified by the author, who takes full responsibility for the content of the article.",
        space_after=4,
    )
    add_para(
        doc,
        "**Data and code availability.** All replication code and verification datasets are available in a public repository [link redacted for double-anonymous peer review; available to editors and reviewers on request].",
        space_after=6,
    )

    # Appendix: Proofs
    add_h1(doc, "Appendix. Proofs of propositions")
    add_para(
        doc,
        "**Proof of Proposition 1.** Let *m* be nominal cash at end of *t* − 1. A nominal figure from date *s* expressed at price level *P* is *m*(*P*/*C*_{s}), so closing cash in column *t* − 1 is *m*(*P*_{i,t−1}/*C*_{t−1}). Opening cash in column *t* is *m* (nominal), *m*(*C*_{u}/*C*_{t−1}) (restated to *u*) or *m*(*C*_{u}/*C*_{t}) (index-scaled to *u*), yielding the three ratios in Equation (1). ∎",
    )
    add_para(
        doc,
        "**Proof of Proposition 2.** Because log *X*_{it} = log(*X*_{it}/*P*_{it}) + log *P*_{it} and OLS is linear in the dependent variable for a fixed design matrix, the delivered coefficient equals the constant-price coefficient plus the coefficient from regressing log *P*_{it} on the same regressors. ∎",
    )
    add_para(
        doc,
        "**Proof of Proposition 3.** Lagged debt converted to column *t*'s unit is *k D*_{i,t−1}. With identical numerators, delivered *r*_{it} divided by consistent *r*_{it} equals (*D*_{it} + *k D*_{i,t−1}) / (*D*_{it} + *D*_{i,t−1}), a strictly positive weighted average of 1 and *k*. ∎",
    )

    # References (Emerald Harvard style, alphabetical, lowercase after colon/dash in article titles, DOI included)
    add_h1(doc, "References")

    references = [
        'Alsarghali, S., Daske, H., Jada, H. and Labonte, M. (2025), "Following the blind? database coding policies and the case of IFRS noncompliance", *Contemporary Accounting Research*, Vol. 42 No. 4, pp. 2614-2645, doi: 10.1111/1911-3846.13069.',
        'Barniv, R. (1999), "The value relevance of inflation-adjusted and historical-cost earnings during hyperinflation", *Journal of International Accounting, Auditing and Taxation*, Vol. 8 No. 2, pp. 269-287, doi: 10.1016/S1061-9518(99)00016-6.',
        'Blume, M.E. (1971), "On the assessment of risk", *The Journal of Finance*, Vol. 26 No. 1, pp. 1-10, doi: 10.1111/j.1540-6261.1971.tb00584.x.',
        'Chamisa, E. (2007), "The use and perceived usefulness of IAS 29 restated financial statements by Zimbabwean investment analysts", *South African Journal of Accounting Research*, Vol. 21 No. 1, pp. 57-79, doi: 10.1080/10291954.2007.11435126.',
        'Chava, S. and Purnanandam, A. (2007), "Determinants of the floating-to-fixed rate debt structure of firms", *Journal of Financial Economics*, Vol. 85 No. 3, pp. 755-786.',
        'Chychyla, R. and Kogan, A. (2015), "Using XBRL to conduct a large-scale study of discrepancies between the accounting numbers in Compustat and SEC 10-K filings", *Journal of Information Systems*, Vol. 29 No. 1, pp. 37-72, doi: 10.2308/isys-50922.',
        'Cloyne, J., Ferreira, C., Froemel, M. and Surico, P. (2023), "Monetary policy, corporate finance, and investment", *Journal of the European Economic Association*, Vol. 21 No. 6, pp. 2586-2634, doi: 10.1093/jeea/jvad009.',
        'Croushore, D. and Stark, T. (2001), "A real-time data set for macroeconomists", *Journal of Econometrics*, Vol. 105 No. 1, pp. 111-130, doi: 10.1016/S0304-4076(01)00072-0.',
        'Davis-Friday, P.Y. and Gordon, E.A. (2005), "Relative valuation roles of equity book value, net income, and cash flows during a macroeconomic shock: the case of Mexico and the 1994 currency crisis", *Journal of International Accounting Research*, Vol. 4 No. 1, pp. 1-21, doi: 10.2308/jiar.2005.4.1.1.',
        'De Franco, G., Kothari, S.P. and Verdi, R.S. (2011), "The benefits of financial statement comparability", *Journal of Accounting Research*, Vol. 49 No. 4, pp. 895-931, doi: 10.1111/j.1475-679X.2011.00415.x.',
        'Faulkender, M. (2005), "Hedging or market timing? selecting the interest rate exposure of corporate debt", *The Journal of Finance*, Vol. 60 No. 2, pp. 931-962, doi: 10.1111/j.1540-6261.2005.00751.x.',
        'Gertler, M. and Gilchrist, S. (1994), "Monetary policy, business cycles, and the behavior of small manufacturing firms", *The Quarterly Journal of Economics*, Vol. 109 No. 2, pp. 309-340, doi: 10.2307/2118465.',
        'Gordon, E.A. (2001), "Accounting for changing prices: the value relevance of historical cost, price level, and replacement cost accounting in Mexico", *Journal of Accounting Research*, Vol. 39 No. 1, pp. 177-200, doi: 10.1111/1475-679X.00008.',
        'Ince, O.S. and Porter, R.B. (2006), "Individual equity return data from Thomson Datastream: handle with care!", *Journal of Financial Research*, Vol. 29 No. 4, pp. 463-479, doi: 10.1111/j.1475-6803.2006.00189.x.',
        'International Accounting Standards Board (1989), *IAS 29 Financial Reporting in Hyperinflationary Economies*, IFRS Foundation, London.',
        'Ippolito, F., Ozdagli, A.K. and Perez-Orive, A. (2018), "The transmission of monetary policy through bank lending: the floating rate channel", *Journal of Monetary Economics*, Vol. 95, pp. 49-71, doi: 10.1016/j.jmoneco.2018.02.001.',
        'Kalemli-Özcan, Ş., Sørensen, B.E., Villegas-Sanchez, C., Volosovych, V. and Yeşiltaş, S. (2024), "How to construct nationally representative firm-level data from the Orbis global database: new facts on SMEs and aggregate implications for industry concentration", *American Economic Journal: Macroeconomics*, Vol. 16 No. 2, pp. 353-374, doi: 10.1257/mac.20220036.',
        'Konchitchki, Y. (2011), "Inflation and nominal financial reporting: implications for performance and stock prices", *The Accounting Review*, Vol. 86 No. 3, pp. 1045-1085, doi: 10.2308/accr.00000044.',
        'Ljungqvist, A., Malloy, C. and Marston, F. (2009), "Rewriting history", *The Journal of Finance*, Vol. 64 No. 4, pp. 1935-1960, doi: 10.1111/j.1540-6261.2009.01484.x.',
        'Ottonello, P. and Winberry, T. (2020), "Financial heterogeneity and the investment channel of monetary policy", *Econometrica*, Vol. 88 No. 6, pp. 2473-2502, doi: 10.3982/ECTA15949.',
        'Public Oversight, Accounting and Auditing Standards Authority (KGK) (2023), *Yüksek Enflasyonlu Ekonomilerde Finansal Raporlama Hakkında Uygulama Rehberi [Implementation Guide on Financial Reporting in Hyperinflationary Economies]*, KGK, Ankara.',
        'Rosenberg, B. and Houglet, M. (1974), "Error rates in CRSP and Compustat data bases and their implications", *The Journal of Finance*, Vol. 29 No. 4, pp. 1303-1310, doi: 10.1111/j.1540-6261.1974.tb03107.x.',
        'Saçan, E. (2024), "Enflasyonun mali rasyolar üzerindeki etkisi: Borsa İstanbul\'da işlem gören imalat sektöründe bir araştırma [The effect of inflation on financial ratios: a study of manufacturing firms on Borsa Istanbul]", *Muhasebe Enstitüsü Dergisi*, No. 71, pp. 39-57, doi: 10.26650/med.1468635.',
        'Şengül, A. and Çinko, L. (2026), "Monetary tightening and corporate default risk: evidence from floating-rate debt exposure", *Borsa Istanbul Review*, Vol. 26 No. 4, p. 100837, doi: 10.1016/j.bir.2026.100837.',
        'Vasicek, O.A. (1973), "A note on using cross-sectional information in Bayesian estimation of security betas", *The Journal of Finance*, Vol. 28 No. 5, pp. 1233-1239, doi: 10.1111/j.1540-6261.1973.tb01452.x.',
    ]
    for ref in references:
        p = add_para(doc, ref, space_after=4, line_spacing=1.5, left_indent=0.35, first_line_indent=-0.35, font_size=11)

    strip_metadata(doc)
    out_path = OUT / "manuscript_anonymized.docx"
    doc.save(out_path)

    # Exact word count of the saved document (paragraphs + equation tables)
    total_text_words = 0
    for p in doc.paragraphs:
        total_text_words += len([w for w in p.text.split() if re.search(r"[A-Za-z0-9]", w)])
    for t in doc.tables:
        for r in t.rows:
            for c in r.cells:
                total_text_words += len([w for w in c.text.split() if re.search(r"[A-Za-z0-9]", w)])

    return {
        "abstract_words": abs_words,
        "text_and_refs_words": total_text_words,
        "exhibits_count": 9,
        "exhibits_allowance": 9 * 280,
        "jfra_total_estimate": total_text_words + 9 * 280,
    }


# ---------------------------------------------------------------------------
# 2. Separate Tables File (Tables I - VI, Roman numerals, all CSV-driven)
# ---------------------------------------------------------------------------
def build_tables_doc() -> None:
    doc = Document()
    setup_document(doc, double_spaced=False, landscape=False)
    add_page_number_footer(doc)

    # ---------------- Table I: Cash roll-forward test (Brokerage + Yahoo)
    add_para(doc, "**Table I.** Cash roll-forward test of mixed price levels", space_after=4, keep_with_next=True)
    rf = read_csv_rows(RES / "rollforward.csv")
    cp = {r[""]: float(r["cpi_ratio"]) for r in read_csv_rows(RES / "cpi_predictions.csv")}
    t1_rows: list[list[str] | str] = ["PANEL: Panel A. Turkish brokerage database (2017–2025)"]
    for r in rf:
        y = int(float(r["year"]))
        base = [
            str(y),
            fmt_int(r["firms"]),
            fmt_num(r["share_at_1"], 1, pct=True),
            fmt_num(r["mode"], 3),
            fmt_num(r["share_at_mode"], 1, pct=True),
        ]
        keys = [k for k in cp if k.startswith(f"{y}:")]
        if not keys:
            t1_rows.append(base + ["1", "No restatement expected"])
        else:
            for i, k in enumerate(keys):
                row = base if i == 0 else [""] * 5
                t1_rows.append(row + [fmt_num(cp[k], 4), cpi_label(k)])

    add_academic_table(
        doc,
        ["Year", "Firms", "Share at 1 (%)", "Modal ratio", "Share at mode (%)", "CPI ratio", "Published index ratio"],
        t1_rows,
        ["L", "R", "R", "R", "R", "R", "L"],
        font_size=8.5,
    )

    add_para(doc, "", space_before=4, space_after=2)
    v_rows = read_csv_rows(RES / "vendors.csv")
    names = {"AR": "Argentina", "PL": "Poland", "TR": "Türkiye"}
    t1b_rows: list[list[str] | str] = ["PANEL: Panel B. Yahoo Finance cross-country replication (2023–2025)"]
    for r in v_rows:
        c = r["country"]
        tail = ["–", "–"] if c == "PL" else [fmt_num(r["mode_not_1"], 3), fmt_num(r["share_at_mode"], 1, pct=True)]
        t1b_rows.append([names.get(c, c), str(int(float(r["year"]))), fmt_int(r["firms"]), fmt_num(r["share_at_1"], 1, pct=True)] + tail)

    add_academic_table(
        doc,
        ["Country", "Year", "Firms", "Share at 1 (%)", "Modal ratio ≠ 1", "Share at modal ratio (%)"],
        t1b_rows,
        ["L", "L", "R", "R", "R", "R"],
        font_size=8.5,
    )
    add_para(
        doc,
        "*Notes:* The ratio is opening cash in year *t* divided by closing cash in year *t* − 1. A ratio counts as matching a value if it lies within 0.5%. In Panel A, 2025 comprises firms whose latest interim reports were for March or June 2026. In Panel B, Argentine CPI rose by factors of 2.178 (2024) and 1.316 (2025); Turkish CPI rose by 1.444 (2024) and 1.309 (2025). *Source:* Author's own work.",
        font_size=9,
        space_before=4,
        space_after=12,
    )

    doc.add_page_break()

    # ---------------- Table II: External validation (Filings + Cross-vendor revenue)
    add_para(doc, "**Table II.** External validation of recovered measuring units", space_after=4, keep_with_next=True)
    f_rows = read_csv_rows(RES / "filings_check.csv")
    t2a_rows: list[list[str] | str] = ["PANEL: Panel A. Database values versus published company reports (billion lira)"]
    prev_y = None
    for r in f_rows:
        y = int(float(r["year"]))
        if prev_y is not None and y != prev_y:
            t2a_rows.append("RULE")
        prev_y = y
        firm_clean = (
            r["firm"]
            .replace(r'T\"{u}pra\c{s}', "Tüpraş")
            .replace(r"Ar\c{c}elik", "Arçelik")
            .replace(r"B\.{I}M", "BİM")
        )
        t2a_rows.append([firm_clean, r["item"], str(y), r["report"], fmt_num(r["filed"], 3), fmt_num(r["database"], 3), fmt_num(r["ratio"], 4)])
    add_academic_table(
        doc,
        ["Firm", "Item", "Year", "Report", "Filed", "Database", "Ratio"],
        t2a_rows,
        ["L", "L", "R", "L", "R", "R", "R"],
        font_size=8.5,
    )

    add_para(doc, "", space_before=4, space_after=2)
    val_rows = [r for r in read_csv_rows(RES / "validation_revenue.csv") if float(r["firms"]) >= 5]
    lab_state = {"nominal": "Nominal", "restated": "Restated", "index-scaled": "Index-scaled"}
    t2b_rows: list[list[str] | str] = ["PANEL: Panel B. Predicted versus observed cross-vendor revenue ratios (Brokerage / Yahoo Finance)"]
    for r in val_rows:
        t2b_rows.append([
            str(int(float(r["year"]))),
            lab_state.get(r["state"], r["state"]),
            fmt_int(r["firms"]),
            fmt_num(r["predicted"], 3),
            fmt_num(r["observed"], 3),
            fmt_num(r["hit"], 1, pct=True),
            fmt_num(r["hit_if_one"], 1, pct=True),
        ])
    add_academic_table(
        doc,
        ["Year", "Decoded state", "Firms", "Predicted ratio", "Observed median", "Matching pred. (%)", "Matching 1 (%)"],
        t2b_rows,
        ["L", "L", "R", "R", "R", "R", "R"],
        font_size=8.5,
    )
    add_para(
        doc,
        "*Notes:* In Panel A, \"Filed\" is the figure in the named corporate filing (comparative column except Annual 2025); Ratio = Database / Filed. In Panel B, revenue is unused in unit recovery; firm-years outside [0.5, 2.0] (27 observations, mainly currency or revenue-definition differences) and cells with fewer than five firms are excluded. *Source:* Author's own work.",
        font_size=9,
        space_before=4,
        space_after=12,
    )

    doc.add_page_break()

    # ---------------- Table III: Median annual growth
    add_para(doc, "**Table III.** Median annual growth in Türkiye under three treatments of the measuring unit (%)", space_after=4, keep_with_next=True)
    g_rows = read_csv_rows(RES / "median_growth.csv")
    yrs = [str(y) for y in range(2021, 2026)]
    unit_lab = {"delivered": "   As delivered", "deflated_by_own_year": "   Deflated by own-year CPI", "real": "   Consistent units"}
    item_lab = {"total_assets": "Total assets", "revenue": "Revenue", "total_debt": "Total debt"}
    t3_rows: list[list[str] | str] = []
    for item in ["total_assets", "revenue", "total_debt"]:
        t3_rows.append(f"PANEL: {item_lab[item]}")
        for unit in ["delivered", "deflated_by_own_year", "real"]:
            rec = next(r for r in g_rows if r["item"] == item and r["unit"] == unit)
            t3_rows.append([unit_lab[unit]] + [fmt_num(rec[y], 1, pct=True) for y in yrs])
    add_academic_table(
        doc,
        ["Treatment of measuring unit"] + yrs,
        t3_rows,
        ["L", "R", "R", "R", "R", "R"],
        font_size=9,
    )
    add_para(
        doc,
        "*Notes:* Year-on-year firm-level median growth for firm-years with decoded units in both consecutive years. \"Deflated by own-year CPI\" applies year-end CPI to balance-sheet items and annual average CPI to revenue. Total assets in 2022 also reflect the shift from historical cost to indexed cost. *Source:* Author's own work.",
        font_size=9,
        space_before=4,
        space_after=12,
    )

    doc.add_page_break()

    # ---------------- Table IV: DiD & Event study
    add_para(doc, "**Table IV.** Fixed-effects and event-study bias from mixed price levels in Türkiye", space_after=4, keep_with_next=True)
    d_rows = read_csv_rows(RES / "did_units.csv")
    exp_lab = {
        "fx_debt": "FX debt exposure (std.)",
        "export_share": "Export share (std.)",
        "short_term_share": "Short-term debt share (std.)",
        "leverage": "Leverage, debt/assets (std.)",
        "size": "Log total assets (std.)",
        "never_restated": "Never restated (0/1)",
    }
    out_lab = {"total_debt": "Log debt", "total_assets": "Log assets"}
    t4a_rows: list[list[str] | str] = ["PANEL: Panel A. Pre-period firm characteristics interacted with Post-2021 indicator (2017–2025)"]
    for r in d_rows:
        t4a_rows.append([
            exp_lab[r["exposure"]],
            out_lab[r["outcome"]],
            fmt_int(r["firms"]),
            f"{fmt_num(r['b_delivered'], 3)} ({fmt_num(r['se_d'], 3)})",
            fmt_p(r["p_d"]),
            f"{fmt_num(r['b_real'], 3)} ({fmt_num(r['se_r'], 3)})",
            fmt_p(r["p_r"]),
            f"{fmt_num(r['b_unit'], 3)} ({fmt_num(r['se_u'], 3)})",
        ])
    add_academic_table(
        doc,
        ["Exposure", "Outcome", "Firms", "Delivered (s.e.)", "p", "Consistent (s.e.)", "p", "Bias (s.e.)"],
        t4a_rows,
        ["L", "L", "R", "R", "R", "R", "R", "R"],
        font_size=8,
    )

    add_para(doc, "", space_before=4, space_after=2)
    ev_rows = [r for r in read_csv_rows(RES / "never_restated_event.csv") if r["period"] != "2022-23 only"]
    by_p: dict[str, dict[str, tuple[str, str]]] = {}
    for r in ev_rows:
        by_p.setdefault(r["period"], {})[r["outcome"]] = (r["coef"], r["se"])
    t4b_rows: list[list[str] | str] = ["PANEL: Panel B. Event study of log total assets for never-restated firms relative to 2021 (551 firms)"]
    for yr in sorted(by_p):
        g = by_p[yr]
        t4b_rows.append([
            yr,
            f"{fmt_num(g['raw'][0], 3)} ({fmt_num(g['raw'][1], 3)})",
            f"{fmt_num(g['real'][0], 3)} ({fmt_num(g['real'][1], 3)})",
            f"{fmt_num(g['logP'][0], 3)} ({fmt_num(g['logP'][1], 3)})",
        ])
    add_academic_table(
        doc,
        ["Year", "Delivered coef. (s.e.)", "Consistent units coef. (s.e.)", "Unit bias (s.e.)"],
        t4b_rows,
        ["L", "R", "R", "R"],
        font_size=8.5,
    )
    add_para(
        doc,
        "*Notes:* All regressions include firm and year fixed effects with firm-clustered standard errors. Characteristics in Panel A are measured in 2021 and standardised, except the indicator for the 34 firms whose columns were nominal in both 2022 and 2023. By Proposition 2, Bias = Delivered − Consistent equals the regression of log *P*_{it} on the same regressors. *Source:* Author's own work.",
        font_size=9,
        space_before=4,
        space_after=12,
    )

    doc.add_page_break()

    # ---------------- Table V: Implied borrowing costs + trimming sensitivity
    add_para(doc, "**Table V.** Implied borrowing costs in Türkiye and outlier-trimming sensitivity", space_after=4, keep_with_next=True)
    b_rows = read_csv_rows(RES / "borrowing_cost.csv")
    t5a_rows: list[list[str] | str] = ["PANEL: Panel A. Median implied borrowing cost, 2022–2025 (%)"]
    for r in b_rows:
        t5a_rows.append([
            str(int(float(r["year"]))),
            fmt_int(r["firms"]),
            fmt_num(r["delivered"], 1, pct=True),
            fmt_num(r["nominal"], 1, pct=True),
            fmt_num(r["policy_rate_avg"], 1),
            fmt_num(r["policy_rate_eop"], 1),
        ])
    add_academic_table(
        doc,
        ["Year", "Firms", "As delivered (%)", "Consistent units (%)", "Avg. policy rate (%)", "Year-end policy rate (%)"],
        t5a_rows,
        ["L", "R", "R", "R", "R", "R"],
        font_size=8.5,
    )

    add_para(doc, "", space_before=4, space_after=2)
    tr_rows = read_csv_rows(RES / "borrowing_cost_trim.csv")
    t5b_rows: list[list[str] | str] = ["PANEL: Panel B. Sensitivity of the 2022–2024 borrowing-cost rise to outlier cut-off (balanced panel)"]
    for r in tr_rows:
        mr = float(r["max_rate"]) if r["max_rate"] else float("inf")
        cap = "None" if not math.isfinite(mr) else fmt_num(100.0 * mr, 0)
        t5b_rows.append([
            cap,
            fmt_int(r["firms"]),
            fmt_num(r["rise_consistent"], 1),
            fmt_num(r["rise_delivered"], 1),
            fmt_num(r["understated"], 0, pct=True),
            fmt_num(100.0 * float(r["per_point_consistent"]), 0),
            fmt_num(100.0 * float(r["per_point_delivered"]), 0),
        ])
    add_academic_table(
        doc,
        ["Max rate kept (%)", "Firms", "Rise, consistent (pp)", "Rise, delivered (pp)", "Understated (%)", "Cents, consistent", "Cents, delivered"],
        t5b_rows,
        ["L", "R", "R", "R", "R", "R", "R"],
        font_size=8.5,
    )
    add_para(
        doc,
        "*Notes:* Standalone interest expense is sourced from Yahoo Finance and aligned to the brokerage unit via each firm's revenue ratio. Panel A drops rates above 300%. Panel B reports percentage-point increases between 2022 and 2024 for firms observed in both years; \"Cents\" is the rise per percentage point of average policy-rate increase (36.3 pp), multiplied by 100. *Source:* Author's own work.",
        font_size=9,
        space_before=4,
        space_after=12,
    )

    doc.add_page_break()

    # ---------------- Table VI: Bundled financial expenses vs interest expense
    add_para(doc, "**Table VI.** Bundled financial expenses versus standalone interest expense in Türkiye", space_after=4, keep_with_next=True)
    bc_rows = read_csv_rows(RES / "bundled_cost.csv")
    bo_map = {int(float(r["year"])): r["50%"] for r in read_csv_rows(RES / "bundled_over_clean.csv")}
    t6a_rows: list[list[str] | str] = ["PANEL: Panel A. Bundled borrowing cost, exchange-rate depreciation and bundled-to-interest ratio"]
    for r in bc_rows:
        y = int(float(r["year"]))
        ratio = fmt_num(bo_map.get(y), 2) if y in bo_map else "–"
        t6a_rows.append([
            str(y),
            fmt_num(r["bundled"], 1, pct=True),
            fmt_num(r["fx_depreciation"], 1, pct=True),
            fmt_num(r["policy_rate_avg"], 1),
            ratio,
        ])
    add_academic_table(
        doc,
        ["Year", "Bundled cost (%)", "Lira depreciation (%)", "Avg. policy rate (%)", "Median bundled / interest"],
        t6a_rows,
        ["L", "R", "R", "R", "R"],
        font_size=8.5,
    )

    add_para(doc, "", space_before=4, space_after=2)
    bfx_rows = read_csv_rows(RES / "bundled_fx.csv")
    lab_o = {"bundled": "Bundled financial expenses", "clean": "Standalone interest expense", "excess": "Bundled minus interest"}
    grouped: dict[tuple[str, str], dict[str, dict[str, str]]] = {}
    order: list[tuple[str, str]] = []
    for r in bfx_rows:
        key = (r["outcome"], r["years"])
        if key not in grouped:
            grouped[key] = {}
            order.append(key)
        grouped[key][r["regressor"]] = r
    t6b_rows: list[list[str] | str] = ["PANEL: Panel B. Exchange-rate sensitivity of financial expenses and interest expense (scaled by total assets)"]
    for o, yrs_str in order:
        g = grouped[(o, yrs_str)]
        obs = fmt_int(g["fx_debt"]["obs"])
        c1 = f"{fmt_num(g['fx_debt']['coef'], 3)} ({fmt_num(g['fx_debt']['se'], 3)})"
        c2 = f"{fmt_num(g['fx_debt_x_dep']['coef'], 3)} ({fmt_num(g['fx_debt_x_dep']['se'], 3)})"
        t6b_rows.append([lab_o[o], yrs_str.replace("-", "–"), obs, c1, c2])
    add_academic_table(
        doc,
        ["Dependent variable (/ assets)", "Years", "Firm-years", "Lagged FX debt (s.e.)", "Lagged FX debt × dep. (s.e.)"],
        t6b_rows,
        ["L", "L", "R", "R", "R"],
        font_size=8.5,
    )
    add_para(
        doc,
        "*Notes:* In Panel A, bundled cost is brokerage financial expenses over average debt in consistent units; depreciation is year-end USD/TRY percentage change. Panel B estimates firm and year fixed-effects regressions with firm-clustered standard errors; dependent variables are winsorised at 1% and 99%, and FX debt is net foreign-currency liabilities over total assets (set to zero for net FX asset positions). *Source:* Author's own work.",
        font_size=9,
        space_before=4,
        space_after=6,
    )

    strip_metadata(doc)
    doc.save(OUT / "tables.docx")


# ---------------------------------------------------------------------------
# 3. High-resolution Figures (300 DPI TIFF & JPEG) + Figures Captions Docx
# ---------------------------------------------------------------------------
def build_figures() -> None:
    fig_specs = [
        (
            1,
            "units_rollforward.pdf",
            "Figure 1. Distribution of opening cash divided by prior-year closing cash for Turkish listed non-financial firms (2017–2025). Dashed vertical lines mark 1 and ratios of published Turkish consumer price indices; extreme firm-years outside the plotted range are omitted. Source: Author's own work.",
        ),
        (
            2,
            "units_growth.pdf",
            "Figure 2. Median annual real growth in Türkiye under own-year CPI deflation versus recovered consistent purchasing-power units (2021–2025). Source: Author's own work.",
        ),
        (
            3,
            "units_borrowing.pdf",
            "Figure 3. Median implied borrowing cost. Left panel: Türkiye in delivered versus consistent nominal units alongside the average policy rate (2022–2025). Right panel: Vietnam alongside the average bank lending rate (2011–2023). Source: Author's own work.",
        ),
    ]

    cap_doc = Document()
    setup_document(cap_doc, double_spaced=False)
    add_page_number_footer(cap_doc)
    add_h1(cap_doc, "Figures and Captions")

    for num, pdf_name, caption in fig_specs:
        src_pdf = FIGS_SRC / pdf_name
        pdf_doc = pymupdf.open(src_pdf)
        page = pdf_doc[0]
        pix = page.get_pixmap(dpi=300, alpha=False)
        tif_path = FIGS_OUT / f"Figure_{num}.tif"
        jpg_path = FIGS_OUT / f"Figure_{num}.jpeg"
        pix.pil_save(str(tif_path), format="TIFF", dpi=(300, 300), compression="tiff_lzw")
        pix.pil_save(str(jpg_path), format="JPEG", dpi=(300, 300), quality=95)
        pdf_doc.close()

        if num > 1:
            cap_doc.add_page_break()
        p_img = cap_doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.add_run().add_picture(str(jpg_path), width=Inches(6.2))
        add_para(cap_doc, caption, font_size=10, space_before=6, space_after=12, line_spacing=1.25)

    strip_metadata(cap_doc)
    cap_doc.save(OUT / "figures_captions.docx")


# ---------------------------------------------------------------------------
# 4. Separate Title Page, Author Details & Declarations (Non-anonymized)
# ---------------------------------------------------------------------------
def build_title_page() -> None:
    doc = Document()
    setup_document(doc, double_spaced=False)

    add_para(doc, f"**{TITLE}**", font_size=14, space_after=12)
    add_para(doc, "**Journal:** *Journal of Financial Reporting and Accounting* (Emerald Publishing)", space_after=6)
    add_para(doc, "**Article type:** Research paper", space_after=12)

    add_h1(doc, "Author Details")
    add_para(doc, "**Name:** Quang-Vinh Dang", space_after=3)
    add_para(doc, "**Affiliation:** British University Vietnam, Hung Yen, Vietnam", space_after=3)
    add_para(doc, "**Corresponding author email:** vinh.dq4@buv.edu.vn", space_after=3)
    add_para(doc, "**ORCID:** https://orcid.org/0000-0002-3877-8024", space_after=10)

    add_h1(doc, "Author Biography")
    add_para(
        doc,
        "Quang-Vinh Dang is an academic at British University Vietnam (Hung Yen, Vietnam). His research focuses on empirical corporate finance, financial reporting quality, emerging-market financial databases and monetary policy transmission.",
        space_after=10,
    )

    add_h1(doc, "Author Contributions")
    add_para(doc, "Sole author: conceptualisation, data collection, methodology, empirical analysis, writing and revision.", space_after=8)

    add_h1(doc, "Acknowledgements")
    add_para(doc, "None.", space_after=8)

    add_h1(doc, "Funding")
    add_para(doc, "This research received no specific grant from any funding agency in the public, commercial or not-for-profit sectors.", space_after=8)

    add_h1(doc, "Competing Interests")
    add_para(doc, "The author declares no competing financial or non-financial interests.", space_after=8)

    add_h1(doc, "Ethics Approval")
    add_para(doc, "Not applicable. This study uses publicly available corporate financial statements and official macroeconomic statistics and does not involve human participants.", space_after=8)

    add_h1(doc, "Data and Code Availability")
    add_para(
        doc,
        "All data-processing code, replication scripts and verification files are publicly available at https://github.com/vinhqdang/A-Comparative-Study-of-Floating-Rate-Debt-Exposure-in-Vietnam-and-Turkey (redacted from the anonymized manuscript for double-anonymous peer review).",
        space_after=8,
    )

    add_h1(doc, "Declaration of Generative AI and AI-Assisted Technologies")
    add_para(
        doc,
        "During the preparation of this manuscript, the author used generative AI tools to assist with language editing and formatting. All empirical analyses, code verification and substantive claims were conducted and verified by the author, who takes full responsibility for the content of the manuscript.",
        space_after=8,
    )

    doc.save(OUT / "title_page_and_author_details.docx")


# ---------------------------------------------------------------------------
# 5. Cover Letter to the Editor of JFRA
# ---------------------------------------------------------------------------
def build_cover_letter() -> None:
    doc = Document()
    setup_document(doc, double_spaced=False)

    add_para(doc, "Quang-Vinh Dang", space_after=0)
    add_para(doc, "British University Vietnam", space_after=0)
    add_para(doc, "Hung Yen, Vietnam", space_after=0)
    add_para(doc, "Email: vinh.dq4@buv.edu.vn", space_after=12)

    add_para(doc, "23 December 2026", space_after=12)

    add_para(doc, "The Editor", space_after=0)
    add_para(doc, "*Journal of Financial Reporting and Accounting*", space_after=0)
    add_para(doc, "Emerald Publishing", space_after=12)

    add_para(doc, "Dear Editor,", space_after=8)

    add_para(
        doc,
        f"Please consider the research paper entitled **\"{TITLE}\"** for publication in the *Journal of Financial Reporting and Accounting*.",
        space_after=8,
    )
    add_para(
        doc,
        "Under IAS 29 (*Financial Reporting in Hyperinflationary Economies*), firms restate prior-year comparative figures into current-period purchasing power so that the two columns of a single annual report are comparable. When commercial financial databases store only the latest version of each fiscal year, however, they splice years measured in different price levels into the same time series without disclosure. Because financial reporting comparability, IAS 29 implementation and the integrity of accounting information systems sit directly within the aims and scope of *Journal of Financial Reporting and Accounting*, I believe this study will be of strong interest to both academic researchers and accounting practitioners.",
        space_after=8,
    )
    add_para(
        doc,
        "The paper develops a simple forensic cash-flow identity test—opening cash in year *t* divided by closing cash in year *t* − 1—that detects mixed measuring units and recovers the exact purchasing-power date of each firm-year without consulting original PDF filings. Across 585 Turkish listed non-financial firms, 88% of ratios in 2022 match a published consumer price index ratio within 0.4% (versus ~2% by chance), and recovered units predict cross-vendor revenue differences and match corporate filings exactly. The same mechanism appears in Argentina (an IAS 29 adopter) and is absent in Poland (a non-hyperinflationary placebo). The paper further quantifies the practical consequences: own-year CPI deflation turns an 11% real debt contraction in 2022 into an apparent 34% boom, understates the 2022–2024 borrowing-cost increase by 31%, and biases fixed-effects regressions by up to 0.46 log points whenever treatment correlates with restatement status.",
        space_after=8,
    )
    add_para(
        doc,
        "The manuscript has been prepared in full compliance with *Journal of Financial Reporting and Accounting* guidelines: it is formatted as a Research Paper under the 8,000-word limit (inclusive of all text, references and the 280-word allowance per table and figure), uses Emerald's structured abstract (within 250 words) and Harvard referencing style, separates tables and author-identifying details for double-anonymous peer review, and is accompanied by high-resolution figures. The manuscript is original, has not been published previously and is not under consideration elsewhere. I am the sole author, have no competing interests and received no external funding for this research.",
        space_after=10,
    )
    add_para(doc, "Yours sincerely,", space_after=18)
    add_para(doc, "Quang-Vinh Dang", space_after=0)
    add_para(doc, "British University Vietnam", space_after=0)

    doc.save(OUT / "cover_letter.docx")


def main() -> None:
    stats = build_main_manuscript()
    build_tables_doc()
    build_figures()
    build_title_page()
    build_cover_letter()

    print("=== Emerald JFRA Submission Build Summary ===")
    print(f"Structured abstract (incl. headings, keywords, paper type): {stats['abstract_words']} words (limit: 250)")
    print(f"Main manuscript text + appendix + references:               {stats['text_and_refs_words']} words")
    print(f"Exhibits (6 tables + 3 figures = {stats['exhibits_count']} x 280):                 {stats['exhibits_allowance']} words")
    print(f"TOTAL JFRA WORD COUNT ESTIMATE:                             {stats['jfra_total_estimate']} words (limit: 8000)")
    assert stats["abstract_words"] <= 250, f"Abstract exceeds 250 words: {stats['abstract_words']}"
    assert stats["jfra_total_estimate"] <= 8000, f"Total exceeds 8000 words: {stats['jfra_total_estimate']}"
    print("ALL JFRA WORD COUNT CHECKS PASSED.")


if __name__ == "__main__":
    main()
