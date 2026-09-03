# What Financial Statements Can and Cannot Reveal About Monetary Transmission to Corporate Balance Sheets

A test of whether published financial statements can substitute for supervisory
credit-registry data when studying how monetary tightening transmits to
corporate balance sheets. The literature on floating-rate debt exposure rests
almost entirely on registry data unavailable in most emerging markets; this
paper develops a measurement framework in which exposure is estimated rather
than observed, and tests it on decade-long harmonised panels of listed
non-financial firms in Türkiye and Vietnam (2010–2025), the two countries
whose panel history is long enough to identify both the price result and the
exposure null. A shorter-panel extension to three further markets (Poland,
Israel and South Korea, 2021–2025) corroborates the price result's external
validity across a wider range of tightening severity.

The price of corporate debt proves recoverable from statements alone. Firm-level
exposure to repricing does not: split-half reliability of the estimated exposure
measure is indistinguishable from zero in both long-history countries, and the
paper derives why, formally, alongside a separate result on why hyperinflation
accounting confounds difference-in-differences designs unless outcomes are built
from flow ratios.

Sole author: Quang-Vinh Dang (British University Vietnam).

## Repository structure

```
paper/tex/       LaTeX source (plain article class), bibliography, figures, compiled PDF
src/             Data-construction and analysis pipeline (Python)
data/            Raw and processed panel data
results/         Analysis outputs (tables, CSVs) produced by src/
```

## Reproducing the analysis

The pipeline is plain Python (conda env `py313`: pandas, numpy, linearmodels,
pymupdf). Each `src/*.py` module is runnable standalone and writes its outputs
to `results/` or `data/processed/`; `src/split_half.py` in particular reproduces
the split-half reliability and variance-decomposition figures reported in the
paper (Tables 5–6) from a seeded, documented procedure.

## Building the manuscript

```
cd paper/tex
pdflatex manuscript.tex
bibtex manuscript
pdflatex manuscript.tex
pdflatex manuscript.tex
```

Requires a standard TeX Live installation with `natbib`, `amsthm`, `amssymb`,
`setspace`, `booktabs` and `graphicx` (no journal-specific class file; the
target journal specifies no mandatory LaTeX template, and accepts Word files
too). The manuscript is double-spaced throughout except references,
footnotes and table/figure content, which are single-spaced. Author
information is kept on a separate `title-page.tex`/`.pdf`, per the target
journal's requested submission structure (its review is single-blind, so
this split is a filing convention rather than an anonymisation requirement);
the manuscript's own "Statements and Declarations" section (competing
interests, funding, data/code availability, generative AI) duplicates the
title page's declarations, as the journal's author guidelines require both.

## Submission status

Desk-rejected, without comment, by *International Journal of Central
Banking* (2026-09-03); previously desk-rejected by *Journal of Emerging
Market Finance* (SAGE) and *Journal of International Financial Management &
Accounting* (Wiley), and by *Borsa Istanbul Review*; see `SUBMISSION_LOG.md`
for the full history. Currently being prepared for *Empirical Economics*
(Springer): no submission fee, single-blind review, scope covers applied
econometrics as much as regional/emerging-markets economics.

## License

AGPL-3.0 (see `LICENSE`).
