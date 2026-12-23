#!/bin/sh
# Build the files to upload for double-anonymous review into paper/tex/upload/.
#   AI_TOOL="name and version" sh paper/tex/make_upload.sh
# Without AI_TOOL the tool name stays blank and the files are not ready to submit.
set -e
cd "$(dirname "$0")"
cp figs/units_rollforward.pdf figs/Fig1.pdf
cp figs/units_growth.pdf figs/Fig2.pdf
cp figs/units_borrowing.pdf figs/Fig3.pdf
SRC=$(pwd)
W=$(mktemp -d)
cp -r manuscript.tex title-page.tex cover-letter.tex refs.bib sn-jnl.cls sn-apacite.bst tables figs "$W/"
cd "$W"
if [ -n "$AI_TOOL" ]; then sed -i "s|\[tool name and version\]|$AI_TOOL|" manuscript.tex title-page.tex; fi
pdflatex -interaction=nonstopmode manuscript >/dev/null
bibtex manuscript >/dev/null
for i in 1 2 3; do pdflatex -interaction=nonstopmode manuscript >/dev/null; done
for f in title-page cover-letter; do pdflatex -interaction=nonstopmode $f >/dev/null; done
U="$SRC/upload"; rm -rf "$U" && mkdir "$U"
cp manuscript.pdf title-page.pdf cover-letter.pdf "$U/"
zip -qr -X "$U/manuscript-source.zip" manuscript.tex manuscript.bbl refs.bib \
  sn-jnl.cls sn-apacite.bst tables figs/Fig1.pdf figs/Fig2.pdf figs/Fig3.pdf
# Replication files without anything that names the author.
cd "$SRC/../.."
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
if grep -rIlE "Vinh|Dang|buv\.edu|rmit|Hong-Hanh|hvnh|github\.com" "$D/src" "$D/README.md" "$D/results"; then
  echo "identity found in the files above" >&2; exit 1; fi
if pdftotext paper/tex/upload/manuscript.pdf - 2>/dev/null | grep -E "Vinh|Dang|buv\.edu|British University|Hong-Hanh|hvnh|Banking Academy"; then
  echo "identity found in the manuscript" >&2; exit 1; fi
(cd "$T" && zip -qr -9 -X r.zip replication) && mv "$T/r.zip" paper/tex/upload/Online_Resource_1.zip
rm -rf "$T"
grep -n "\[tool name\|\[to be completed" "$W/manuscript.tex" "$W/title-page.tex" | sed 's/^/still to fill in: /' || true
rm -rf "$W"
ls -la paper/tex/upload
