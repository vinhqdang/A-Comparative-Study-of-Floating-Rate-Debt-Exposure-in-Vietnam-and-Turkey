#!/bin/sh
# Build the files to upload for double-anonymous review into paper/tex/upload/.
#   sh paper/tex/make_upload.sh
set -e
cd "$(dirname "$0")"
cp figs/units_rollforward.pdf figs/Fig1.pdf
cp figs/units_growth.pdf figs/Fig2.pdf
cp figs/units_borrowing.pdf figs/Fig3.pdf
pdflatex -interaction=nonstopmode manuscript >/dev/null
bibtex manuscript >/dev/null
for i in 1 2 3; do pdflatex -interaction=nonstopmode manuscript >/dev/null; done
for f in title-page cover-letter; do pdflatex -interaction=nonstopmode $f >/dev/null; done
rm -rf upload && mkdir upload
cp manuscript.pdf title-page.pdf cover-letter.pdf upload/
zip -qr -X upload/manuscript-source.zip manuscript.tex manuscript.bbl refs.bib \
  sn-jnl.cls sn-apacite.bst tables figs/Fig1.pdf figs/Fig2.pdf figs/Fig3.pdf
# Replication files without anything that names the author.
cd ../..
T=$(mktemp -d); D="$T/replication"; mkdir -p "$D/src" "$D/results" "$D/paper/tex/tables" "$D/paper/tex/figs"
cp -r data "$D/"; cp -r results/units "$D/results/"
for f in units analysis_units tables_units figures_units yahoo_cash exposure exposure_reliability split_half; do cp "src/$f.py" "$D/src/"; done
cat > "$D/README.md" <<'R'
# Replication files

Run from this folder, in order:

    python src/units.py             # price level of each firm-year
    python src/analysis_units.py    # results/units/*.csv
    python src/tables_units.py      # LaTeX tables
    python src/figures_units.py     # figures

`data/filings_check.csv` holds values typed in from company reports, with sources.
`src/exposure_reliability.py` runs the simulation on floating-rate exposure.
R
if grep -rIlE "Vinh|Dang|buv\.edu|rmit|github\.com" "$D/src" "$D/README.md" "$D/results"; then
  echo "identity found in the files above" >&2; exit 1; fi
if pdftotext paper/tex/manuscript.pdf - 2>/dev/null | grep -E "Vinh|Dang|buv\.edu|British University"; then
  echo "identity found in the manuscript" >&2; exit 1; fi
(cd "$T" && zip -qr -9 -X r.zip replication) && mv "$T/r.zip" paper/tex/upload/replication-anonymous.zip
rm -rf "$T"
grep -oE "\[(tool name and|anonymised link)" paper/tex/manuscript.tex paper/tex/title-page.tex | sed 's/^/still to fill in: /' || true
ls -la paper/tex/upload
