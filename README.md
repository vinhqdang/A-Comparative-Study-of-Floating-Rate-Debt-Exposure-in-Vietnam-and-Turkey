# What Financial Statements Can and Cannot Reveal About Monetary Transmission to Corporate Balance Sheets

A five-country emerging-market test of whether published financial statements can
substitute for supervisory credit-registry data when studying how monetary
tightening transmits to corporate balance sheets. The literature on floating-rate
debt exposure rests almost entirely on registry data unavailable in most emerging
markets; this paper develops a measurement framework in which exposure is
estimated rather than observed, and tests it on harmonised panels of listed
non-financial firms in Türkiye, Vietnam, Poland, Israel and South Korea
(2010–2025, 2021–2025 for the latter three).

The price of corporate debt proves recoverable from statements alone. Firm-level
exposure to repricing does not: split-half reliability of the estimated exposure
measure is indistinguishable from zero in both long-history countries, and the
paper derives why, formally, alongside a separate result on why hyperinflation
accounting confounds difference-in-differences designs unless outcomes are built
from flow ratios.

Sole author: Quang-Vinh Dang (British University Vietnam).

## Repository structure

```
paper/tex/       LaTeX source (Elsevier elsarticle class), bibliography, figures, compiled PDF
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

Requires `elsarticle.cls` and `elsarticle-num-names.bst` (vendored in
`paper/tex/`, from Elsevier's LaTeX template) and a standard TeX Live
installation with `natbib`, `amsthm`, `amssymb`, `booktabs` and `graphicx`.
The manuscript is prepared for double-anonymized review: author information
is intentionally omitted from the main file.

## Submission status

Currently targeting the *Journal of Empirical Finance* (Elsevier).

## License

AGPL-3.0 (see `LICENSE`).
