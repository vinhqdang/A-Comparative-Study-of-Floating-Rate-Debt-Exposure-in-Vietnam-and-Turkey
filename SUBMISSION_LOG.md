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
