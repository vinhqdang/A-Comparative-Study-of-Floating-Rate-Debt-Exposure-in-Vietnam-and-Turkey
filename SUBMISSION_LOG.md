# Submission Log

Working notes on submission activity for this manuscript. Kept separate from
commit messages; append an entry here whenever submission status changes.

## 2026-09-01

- Submitted to *International Journal of Central Banking* (no submission
  fee, no APC). Awaiting editorial decision.
- Processed at Claude RMIT.

## 2026-09-03

- Desk-rejected by *International Journal of Central Banking*, no comment
  or reason given.
- Retargeting to *Empirical Economics* (Springer): confirmed no submission
  fee and no mandatory APC directly on the journal's own submission-
  guidelines page (only an optional open-access APC), single-blind review,
  scope covers applied econometrics as well as emerging-markets economics.
  Converted manuscript: abstract expanded to 150-250 words (this journal's
  range) from International Journal of Central Banking's ~100-word cap;
  added a required "Statements and Declarations" section (competing
  interests, funding, data/code availability, generative AI) before the
  reference list; reverted margins from 0.8in back to a standard 1in, since
  International Journal of Central Banking's 40-page cap no longer applies;
  updated title page and cover letter accordingly. Not yet submitted.

## 2026-09-03 (later)

- Acted on the review committee's P1 findings (see
  `results/review-2026-09-03/editorial-decision.md`), all confirmed
  high-confidence and actionable regardless of venue:
  - Retitled the paper "...Evidence from Türkiye and Vietnam" (was
    "...A Five-Country Emerging-Market Test") and reframed the
    introduction, abstract, cover letter and README so the three-country
    extension is presented as corroborating the price result's external
    validity only, not as a fifth independent test of the exposure claim
    (which its shorter, uncross-validated panels cannot support).
  - Reframed the Contribution section honestly as formalising a limitation
    the field's own practice already reveals it suspected, rather than
    discovering it, citing two real disclosure-based papers that answer a
    related question where registry/disclosure data exists (Faulkender
    2005; Chava and Purnanandam 2007) to make the contrast concrete.
  - Added explicit text disentangling the two distinct failure modes in
    the exposure section (regression attenuation for the estimated
    theta-hat vs. construct-invalidity for the balance-sheet proxies),
    since Corollary cor:uninformative was previously read as licensing
    conclusions about both.
  - Added five real, individually verified citations: Blume (1971),
    Vasicek (1973), Shanken (1992) and Ang, Liu and Schwarz (2020) connect
    Proposition prop:decomp to the beta-shrinkage literature in empirical
    asset pricing; Cronbach (1951) sources the psychometric reliability
    threshold cited in Remark rem:test. One citation's DOI could not be
    verified from any source and was omitted rather than guessed.
  - Recompiled clean (pdflatex/bibtex/pdflatex/pdflatex, zero errors, zero
    undefined references) at 47 pages; title page and cover letter also
    recompiled clean.
- Not acted on: P2 (practitioner-facing "Implications for Practice"
  rewrite -- lower priority for this venue) and P3 items (folding
  Propositions 1-4 into compact text, a credit-quality-residualized
  robustness check, verifying structural-precondition comparability across
  the three extension countries) -- the review itself flags these as
  requiring the author's own judgement, not a unilateral fix.
- Still not submitted to Empirical Economics.

## 2026-09-03 (P2/P3, author delegated the judgement calls)

Asked to act on the remaining P2/P3 items from the review at my own
discretion rather than leave them open. Results:

- **P3, credit-quality residualisation (real test, not a text edit):** wrote
  `src/analysis_residualized.py`, which residualises standardised short-term
  debt share against each firm's pre-period (2021) Altman Z''-score (already
  in the panels; using its pre-period value as a covariate does not
  reintroduce the inflation-restatement confound) and re-runs the exact DiD/
  event-study specifications of `src/analysis_flow.py` on the residual.
  Result: the correlation between short-term debt share and Altman Z is
  -0.020 (Turkiye) / +0.039 (Vietnam) -- essentially zero, so residualising
  removes almost nothing (first-stage R^2 ~ 0.000 both countries) and does
  not rescue the proxy. Reported honestly in the manuscript
  (Section~6.4/\ref{sec:balanceproxies}) as a negative result that
  strengthens rather than weakens the case against the proxy, since the
  natural fix was tried and did not work.
- **P3, structural comparability of the three extension countries:**
  checked directly against BIS assessments (web search) that South Korea's
  and Israel's corporate bond markets are materially deeper than Turkiye's
  or Vietnam's, so a null in those markets is not fully distinguishable
  from external invalidity. Separately found, checking the actual data,
  that South Korea's ~1.0 median short-term debt share in the pooled panel
  is mostly a construction artefact (missing long-term-debt field in the
  Yahoo-sourced multi-country build: 18/28 non-missing 2021 observations
  are exactly 1.0), not a verified institutional fact. Both added as an
  explicit limitation in Section 5.3.
- **P3, folding Propositions 1-4:** did not do the full restructuring the
  review floated (compressing into cited prose) -- decided the risk of
  breaking the paper's own cross-referencing scheme (15+ in-text
  references to these propositions) outweighed the benefit given proofs
  are already deferred to an appendix. Instead added one explicit framing
  sentence at the start of Section 3 stating plainly that Propositions
  1-4 adapt established results while the restatement/flow propositions
  (5-6) are the section's original contribution.
- **P2, practitioner-facing rewrite:** added four new bullets to
  "Implications for practice" addressed to a supervisor/financial-stability
  reader specifically (not researchers), tied to this paper's own findings,
  citing AnaCredit, Basel IRRBB and the IMF GFSR debt-at-risk methodology
  as existing institutional precedent per the review's suggestion.

Recompiled clean (pdflatex/bibtex/pdflatex/pdflatex, zero errors, zero
undefined references) at 50 pages.

## 2026-09-03 (Springer LaTeX template)

Caught that the manuscript was still using a plain `article` class carried
over from the International Journal of Central Banking conversion --
nobody had switched it to Springer's own template when retargeting to
Empirical Economics, despite the journal's submission guidelines
explicitly recommending it. User supplied the official Springer Nature
template package (sn-jnl.cls, December 2024 version) directly. Converted:

- Vendored `sn-jnl.cls` and `sn-basic.bst` (the author-year reference
  style: confirmed against an independent citation-style reference --
  "Author F (Year) Title. Journal Vol:pages" with parenthetical
  "(Author Year)" in-text citations -- matching Empirical Economics'
  actual house style) into `paper/tex/`.
- `\documentclass[referee,pdflatex,sn-basic]{sn-jnl}`; the `referee`
  option gives proper double-spacing natively, replacing the manual
  `setspace`/`\doublespacing` combination.
- Removed the manuscript's own `natbib` and `hyperref` package loads --
  both caused "Option clash" errors since sn-jnl loads them internally;
  `\citet`/`\citep` work unchanged once the class's own copies are used.
- Moved title/abstract/keywords to the class's own `\title`/`\abstract`/
  `\keywords` macros (author still omitted, matching the existing
  title-page.tex split -- confirmed sn-jnl tolerates no `\author` at all).
  JEL codes appended to `\keywords{}` as plain text after the `\pacs`
  macro (the template's suggested mechanism) produced a LaTeX error
  unrelated to the JEL content itself.
- Reordered the back matter to match the template's own structure exactly
  (`\backmatter` -> Statements and Declarations -> `\begin{appendices}`
  proofs `\end{appendices}` -> `\bibliography{}`), which had been in the
  wrong order (appendix before declarations) under the old setup.
- Updated README's build instructions accordingly.

Verified full compile (pdflatex/bibtex/pdflatex/pdflatex) with zero
errors and zero undefined references at 54 pages, and visually confirmed
the rendered title page, citation format and a table page match genuine
Springer house style.

## 2026-09-03 (submitted)

- Submitted to *Empirical Economics* (Springer). Awaiting editorial
  decision.
- Processed at Claude RMIT.

## 2026-09-03 (sent back for correction)

- Editorial office (Editorial Manager) sent the submission back: "Please
  provide author information in title page of the manuscript file." My
  earlier reading of the journal's "title page" instructions -- that a
  separate title-page.tex satisfied this, since review is single-blind
  and the split was framed as a filing convention rather than an
  anonymisation requirement -- was wrong. The manuscript *file itself*
  needs the author block on its own title page.
- Fixed: added `\author*[1]{...}\email{...}` and `\affil*[1]{...}` (name,
  British University Vietnam, Hung Yen, Vietnam, corresponding email) to
  manuscript.tex's frontmatter, using sn-jnl's own macros. Hit the same
  "stray text between frontmatter macros breaks the layout" bug
  encountered twice before (elsarticle, IJCB): a standalone ORCID line
  placed between `\affil*{}` and `\abstract{}` pushed the entire
  title/author/abstract block to page 2, leaving page 1 blank. Removed
  it -- sn-jnl has no native ORCID macro (confirmed against the template
  and user manual) -- rather than fight the bug for a field the
  portal's own author-metadata form likely also captures separately.
  ORCID remains on title-page.tex.
- Recompiled clean (pdflatex/bibtex/pdflatex/pdflatex, zero errors, zero
  undefined references) at 54 pages; visually confirmed the corrected
  title page renders name, affiliation and corresponding-author email
  correctly on page 1.
- Next: re-upload `manuscript.pdf` via Editorial Manager (Submissions
  Sent Back to Author -> Edit Submission -> attach files -> build PDF ->
  approve). Not yet done -- requires the author to log in.

## 2026-12-23 (rejected by Empirical Economics, with reasons)

EMEC-D-26-02164, decision by the editor-in-chief (Bertrand Candelon). Points
checked with `results/review-2026-12-23/check_editor_points.py` (numbers in
`output.txt`). DO NOT RESUBMIT the current manuscript: the headline claim is
not supported.

1. "Mostly transitory" is not established: CORRECT. The decomposition uses
   half-window correlations but full-window sampling variance; half windows
   are 2.5x (VN) and 3.1x (TR) noisier. If every firm's exposure were
   perfectly permanent, the paper's own procedure would give a split-half
   correlation of 0.082 [0.011, 0.152] in VN and 0.054 [-0.019, 0.130] in TR,
   against 0.057 and 0.054 observed in the same run. The data cannot tell
   permanent from transitory exposure. The 86.9%/61.9% transitory shares, the
   near-zero attenuation factor and "more data cannot cure" all fall. Noise
   model is iid normal; the size of the gap depends on it, this conclusion
   did not in the alternatives tried.
   Also: the random splits interleave the same years, so they could not
   detect change over time in any case.
2. Pooled implied-rate interaction (p=0.047) wrongly dismissed as the
   aggregate result: CORRECT, country-year effects absorb the aggregate. The
   effect is fragile, though: p=0.94 in logs, p=0.57 with exposure dated 2022
   (which also changes the sample).
3. FX/implied-rate effect (-0.108) blamed on restatement: CORRECT that this
   contradicts the flow-invariance proposition. That regression uses the
   FX-contaminated vendor field; the clean-source version is -0.025, p=0.23.
4. ~600 pooled firms vs 2,200+: CORRECT, and worse than stated. Exposure is
   dated 2021, when the extension data are nearly empty, so the regression
   holds 522 VN, 49 TR, 37 PL and ZERO Israeli or Korean firms. It is not a
   five-country test. Dating exposure 2022 gives 1,821 firms in all five.
5. Dose from 2021, response from 2022: CORRECT. r=0.995 falls to 0.80
   without Turkiye.
6. Event studies do not match the four significant coefficients: CORRECT.
   The tabulated "sharpest case" (TR short-term share on debt growth) has
   p=0.96 in the main table; TR FX exposure on debt growth is never shown;
   VN debt growth has no clear pre-trend, contrary to the text.
7. Limited contribution, strong pass-through assumptions: a judgement, not
   something to check, but consistent with the September internal review.

Errors added in the September revision, also to correct: the abstract says
the three extra markets span doses "2.5 to 36.0" (they span 2.5 to 5.0), and
the Korea caveat treats Korea as part of the pooled regression (it is not).

## 2026-12-23 (paper rebuilt around the inflation-accounting problem)

New title: "Which Year's Money? Mixed Price Levels in Firm Databases under
Inflation Accounting". 30 pages, was 54. No journal chosen yet. The old text is
in git at ca7c5b2; old scripts and results are kept but no longer used, except
`split_half.py` and `exposure.py`.

Main results
- Cash test: opening cash over last year's closing cash is 1 for 96-98% of
  Turkish firms in 2017-2021; in 2022, 88% match a published CPI ratio within
  0.4% (chance: 1.5%). This gives the price level of each firm-year.
- Database values for 2022 equal the company reports for four large firms
  (`data/filings_check.csv`).
- 2022 median real debt: +34% if deflated the usual way, -11% in consistent units.
- The 2022-24 rise in borrowing cost is understated by 29-42% depending on how
  high rates are cut (31% in the main version).
- Fixed-effects regressions: bias 0.011 or less for ordinary firm
  characteristics, up to 0.46 when treatment is related to who restates.
- Same pattern in Argentina, none in Poland.

Corrections to earlier statements
- "Flow ratios are immune to restatement" is wrong when debt is averaged over
  two years.
- "Exchange losses explain the vendor's financial-expense line" is only partly
  right: the line rises with FX debt when the lira falls, but the gap to
  interest expense is not larger for firms with FX debt.
- The exposure section now says only that annual data are too noisy to tell.
  The simulation was rerun with Turkey ending in 2021 (before restated units)
  and moved to `src/exposure_reliability.py`.
- The brokerage scales foreign-currency firms itself; this is not an accounting
  rule (Pegasus: 410.2bn filed, 483.0bn in the database).

An independent check of all numbers and code was done before this entry; its
findings are included above. Weak points a referee may raise: only five firms
checked against reports; one brokerage and one aggregator, no Compustat or
Orbis; 12-31% of firm-years undecoded; 34 never-restated firms.

Before submitting: choose a journal (no APC, no submission fee, Q1/Q2, checked
on the journal's own page), put its name in `cover-letter.tex`, check its
abstract limit (now about 230 words) and add the repository link.

## 2026-12-23 (formatted for Emerald *Journal of Financial Reporting and Accounting*)

Prepared the complete submission package in `paper/jfra/` via
`src/build_jfra_manuscript.py` (every table value read directly from
`results/units/*.csv`), tailored to *Journal of Financial Reporting and
Accounting* (JFRA, Emerald Publishing) guidelines:

- **Article type & word count**: Research Paper; 5,417 words of text, appendix,
  statements and references + 9 exhibits (6 tables, 3 figures × 280 words =
  2,520) = **7,937 words total** (within the 8,000-word limit).
- **Structured abstract**: 238 words total including mandatory Emerald
  sub-headings (*Purpose*, *Design/methodology/approach*, *Findings*,
  *Practical implications*, *Originality/value*), 6 keywords and paper type
  (within the 250-word limit).
- **Audit pass fixes**: Corrected CBRT tightening chronology (mid-2023),
  Endnote 1 search scope (Crossref and web), filing precision (thousands of
  lira; millions for Ford Otosan), removed overstatements ("virtually no
  ambiguity", "first empirical study" -> "to the author's knowledge", "Yahoo
  updates" -> "appears to update", "averages" -> "median", unverified
  restructuring speculation), restored the 2022–2024 cross-vendor caveat,
  separated Vietnam's benchmark role in the abstract, corrected Proposition 3
  generalisation (distinguishing two-year average vs. lagged-stock denominators,
  numerator distortion in accruals, and magnitude magnification for loss-making
  firms), fixed nested subscript/superscript rendering in Propositions 2–3,
  unpacked dense paragraphs for readability, and added an anonymized
  Statements and Declarations section (AI disclosure & data availability).
- **Double-anonymous peer review**: Separated into `manuscript_anonymized.docx`,
  `tables.docx` (Tables I–VI in Roman numerals, combining related panels so no
  empirical result is lost), `figures/Figure_1..3.{tif,jpeg}` (300 DPI) +
  `figures_captions.docx`, `title_page_and_author_details.docx` (author
  details, biography, ORCID, funding/AI/data declarations) and
  `cover_letter.docx`. Verified zero author-identifying text or `.docx`
  metadata in all anonymized files.
- **Referencing**: Converted all 25 cited references to Emerald Harvard style
  (italicised *et al.*, lowercase after colons/dashes in article titles, DOIs
  included).
- Ready for ScholarOne upload to JFRA.


## 2026-12-23 (prepared for *Eurasian Economic Review*, Springer)

Target changed from JFRA: Emerald does not allow text drafted with generative AI.
`paper/jfra/` is kept but must not be submitted while this paper is under review
elsewhere; its AI statement also understates how AI was used.

Journal: SCImago 2025 Q1 (Economics, Econometrics and Finance, misc.). Its
submission guidelines (read 2026-12-23) mention no submission fee. No charge when
published by subscription. Stop if the system asks for a payment.

Done in `paper/tex/`
- Manuscript anonymised; funding and competing interests moved to the title page.
- Use of generative AI described in Section 3, as the guidelines ask.
- APA references with full DOI links; missing DOI added (Chava and Purnanandam).
- Text corrected: the policy rate began to rise in mid-2023, not after 2023 accounts.
- Cover letter rewritten around monetary tightening.
- `make_upload.sh` builds the upload files and an anonymous replication archive.

Submission version
- The opening now starts from the monetary tightening; JEL E52 added.
- Sections 5-9 were not rewritten. The manuscript, title page and cover letter state
  that generative AI supported code and text, including drafting the results and
  discussion.
  Springer Nature restricts this, so rejection on that ground is possible.
- Data and code go in as Online Resource 1; no anonymous link is needed.

- Second author added: Thi-Hong-Hanh Nguyen (Banking Academy of Vietnam). Earlier
  versions named one author. Dang is first and corresponding author.

Before pressing submit
0. Both authors must have read and
   approved the paper; confirm the second author has no competing interests or funding.
1. Read the whole paper; the AI statement says the authors reviewed and edited it.
2. Build with `AI_TOOL="name and version" sh paper/tex/make_upload.sh`.
3. Stop if the system asks for a submission payment.

Author contributions and the ethics statement are entered in the submission form
only; the journal asks that they appear in no uploaded file, so they were removed
from the title page.

## 2026-12-24 (submitted to *Eurasian Economic Review*, Springer)

Submitted, as reported by the corresponding author. Manuscript number: not yet recorded.

- Authors: Quang-Vinh Dang (corresponding), Thi-Hong-Hanh Nguyen.
- Files prepared: `manuscript-source.zip`, `manuscript.pdf`, `title-page.pdf`,
  `cover-letter.pdf`, `Online_Resource_1.zip`, built by `make_upload.sh`.
- Do not submit this paper, or the `paper/jfra/` version, anywhere else until a decision.
- On acceptance: add a public repository link; choose subscription publishing (no charge).
