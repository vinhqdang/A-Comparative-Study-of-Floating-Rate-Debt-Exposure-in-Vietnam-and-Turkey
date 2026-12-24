# Which Year's Money? Mixed Price Levels in Firm Databases under Inflation Accounting

Under IAS 29, a firm in a hyperinflationary economy restates last year's
figures in this year's money. A database that keeps the latest version of each
year therefore joins years stated at different price levels, usually without
saying so. This paper detects the problem in Turkish (and Argentine) listed-firm
data by comparing opening cash with the previous year's closing cash, recovers
the price level of each firm-year, and measures what goes wrong when it is
ignored: growth rates, implied borrowing costs, and regressions whose treatment
is related to which firms restate.

Authors: Quang-Vinh Dang (British University Vietnam) and Thi-Hong-Hanh Nguyen
(Banking Academy of Vietnam).

## Repository structure

```
paper/tex/       LaTeX source (Springer sn-jnl class), bibliography, figures, compiled PDF
src/             Data-construction and analysis pipeline (Python)
data/            Raw and processed panel data
results/         Analysis outputs (tables, CSVs) produced by src/
```

## Reproducing the analysis

Python with pandas, numpy, linearmodels and matplotlib. From the repository root:

```
python src/units.py            # price level of each Turkish firm-year -> data/processed/tr_units.csv
python src/analysis_units.py   # all estimates                         -> results/units/
python src/exposure_reliability.py   # simulation on repricing exposure  -> results/units/
python src/tables_units.py     # LaTeX tables                          -> paper/tex/tables/
python src/figures_units.py    # figures                               -> paper/tex/figs/units_*.pdf
```

`src/yahoo_cash.py` downloads the second-vendor cash data. The committed copy is
from 23 December 2026; Yahoo updates past years, so a new download will differ.
`data/filings_check.csv` holds the figures typed in from company reports, with
their sources.

The other scripts in `src/` built the panels or belong to the earlier version of
the paper ("What Financial Statements Can and Cannot Reveal..."), whose main
claim did not hold. They are kept for the record.

## Building the manuscript

```
cd paper/tex
pdflatex manuscript.tex
bibtex manuscript
pdflatex manuscript.tex
pdflatex manuscript.tex
```

Requires `sn-jnl.cls` and `sn-apacite.bst` (included, from Springer Nature's
article template), the `apacite` package (`texlive-bibtex-extra`) and a standard
TeX Live installation. `sh paper/tex/make_upload.sh` builds everything to upload
into `paper/tex/upload/` (not tracked): the anonymous manuscript and its source,
title page, cover letter, and an anonymous copy of the replication files.

## Submission status

Submitted to *Eurasian Economic Review* (Springer) on 24 December 2026; awaiting a decision.
`paper/jfra/` holds an unused package for another journal. The earlier version was
rejected by *Empirical Economics* (EMEC-D-26-02164) with comments that proved
correct, and the paper was rebuilt in December 2026 (see `SUBMISSION_LOG.md`).
Previously desk-rejected by *International
Journal of Central Banking*, *Journal of Emerging Market Finance* (SAGE),
*Journal of International Financial Management & Accounting* (Wiley), and
*Borsa Istanbul Review*.

## License

AGPL-3.0 (see `LICENSE`).
