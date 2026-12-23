"""
Booktabs tabulars for the purchasing-power unit analysis.

Reads the CSVs in results/units/ and data/processed/ and writes one bare
tabular per exhibit to paper/tex/tables/ (no table float, no caption).
Every number is read from a CSV; labels are the only typed text.
"""
from __future__ import annotations

import pathlib
import re
import warnings

warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROC, RES = ROOT / "data" / "processed", ROOT / "results" / "units"
OUT = ROOT / "paper" / "tex" / "tables"
OUT.mkdir(parents=True, exist_ok=True)
TURKIYE = r'T\"{u}rkiye'


def esc(s: str) -> str:
    return (str(s).replace("\\", r"\textbackslash{}").replace("&", r"\&").replace("%", r"\%")
            .replace("_", r"\_").replace("#", r"\#"))


def num(x, d=1, pct=False):
    """Format a number; NaN becomes an en dash; a leading minus is set as math minus."""
    if pct:
        x = x * 100
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "--"
    s = f"{x:.{d}f}"
    return "$-$" + s[1:] if s.startswith("-") else s


def pval(p):
    if not np.isfinite(p):
        return "--"
    return "$<$0.001" if p < 0.001 else num(p, 3)


def tabular(colspec: str, header: list[str], body: list, out: str):
    """body items are either a list of cell strings or the string '\\midrule' / a raw line."""
    lines = [f"\\begin{{tabular}}{{{colspec}}}", r"\toprule",
             " & ".join(header) + r" \\", r"\midrule"]
    for row in body:
        if isinstance(row, str):
            lines.append(row)
        else:
            lines.append(" & ".join(row) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}", ""]
    path = OUT / out
    path.write_text("\n".join(lines), encoding="utf-8")
    print("wrote", path)


def cpi_label(key: str) -> str:
    """'2022: Dec23/Dec21' -> 'Dec 2023 / Dec 2021'."""
    spec = key.split(": ", 1)[1]
    parts = []
    for p in spec.split("/"):
        m = re.match(r"([A-Za-z]{3})(\d{2})", p)
        parts.append(f"{m.group(1)} 20{m.group(2)}")
    return " / ".join(parts)


# ------------------------------------------------------------------ a) rollforward
def t_rollforward():
    rf = pd.read_csv(RES / "rollforward.csv")
    cp = pd.read_csv(RES / "cpi_predictions.csv", index_col=0)["cpi_ratio"]
    body = []
    for _, r in rf.iterrows():
        y = int(r.year)
        base = [str(y), num(r.firms, 0), num(r.share_at_1, 1, pct=True), num(r["mode"], 3),
                num(r.share_at_mode, 1, pct=True)]
        keys = [k for k in cp.index if k.startswith(f"{y}:")]
        if not keys:
            body.append(base + ["1", "No restatement expected"])
            continue
        for i, k in enumerate(keys):
            row = base if i == 0 else [""] * 5
            body.append(row + [num(cp[k], 4), cpi_label(k)])
    tabular("rrrrrrl", ["Year", "Firms", r"Share at 1 (\%)", "Most common ratio", r"Share at that ratio (\%)",
                        "CPI ratio", "What the CPI ratio is"], body, "t_rollforward.tex")


# ------------------------------------------------------------------ b) validation
def t_validation():
    v = pd.read_csv(RES / "validation_revenue.csv")
    v = v[v.firms >= 5]
    lab = {"nominal": "Nominal", "restated": "Restated", "index-scaled": "Index-scaled"}
    body = [[str(int(r.year)), lab.get(r.state, esc(r.state)), num(r.firms, 0), num(r.predicted, 3),
             num(r.observed, 3), num(r.hit, 1, pct=True), num(r.hit_if_one, 1, pct=True)]
            for _, r in v.iterrows()]
    tabular("rllrrrr", ["Year", "State", "Firms", "Predicted ratio", "Observed median ratio",
                        r"Matching prediction (\%)", r"Matching 1 (\%)"], body, "t_validation.tex")


def t_filings():
    f = pd.read_csv(RES / "filings_check.csv")
    body = []
    for i, r in f.iterrows():
        if i and r.year != f.year[i - 1]:
            body.append(r"\midrule")
        body.append([r.firm, r["item"], str(int(r.year)), r.report, num(r.filed, 3), num(r.database, 3), num(r.ratio, 4)])
    tabular("llllrrr", ["Firm", "Item", "Year", "Report", "Filed", "Database", "Ratio"], body, "t_filings.tex")


def t_trim():
    d = pd.read_csv(RES / "borrowing_cost_trim.csv")
    body = [["None" if not np.isfinite(r.max_rate) else num(100 * r.max_rate, 0), num(r.firms, 0), num(r.rise_consistent),
             num(r.rise_delivered), num(r.understated, 0, pct=True), num(100 * r.per_point_consistent, 0), num(100 * r.per_point_delivered, 0)]
            for _, r in d.iterrows()]
    tabular("rrrrrrr", [r"Highest rate kept (\%)", "Firms", "Rise, consistent", "Rise, delivered", r"Understated by (\%)",
                        "Cents, consistent", "Cents, delivered"], body, "t_trim.tex")


# ------------------------------------------------------------------ c) vendors
def t_vendors():
    v = pd.read_csv(RES / "vendors.csv")
    names = {"AR": "Argentina", "PL": "Poland", "TR": TURKIYE}
    body = []
    for _, r in v.iterrows():
        if r.country == "PL":
            tail = ["--", "--"]
        else:
            tail = [num(r.mode_not_1, 3), num(r.share_at_mode, 1, pct=True)]
        body.append([names.get(r.country, esc(r.country)), str(int(r.year)), num(r.firms, 0),
                     num(r.share_at_1, 1, pct=True)] + tail)
    tabular("llrrrr", ["Country", "Year", "Firms", r"Share at 1 (\%)", "Most common ratio other than 1",
                       r"Share at that ratio (\%)"], body, "t_vendors.tex")


# ------------------------------------------------------------------ d) growth
def t_growth():
    g = pd.read_csv(RES / "median_growth.csv")
    yrs = [str(y) for y in range(2021, 2026)]
    unit_lab = {"delivered": "As delivered", "deflated_by_own_year": "Deflated by own-year CPI",
                "real": "Consistent units"}
    item_lab = {"total_assets": "Total assets", "revenue": "Revenue", "total_debt": "Total debt"}
    body = []
    for item in ["total_assets", "revenue", "total_debt"]:
        if body:
            body.append(r"\midrule")
        body.append(rf"\multicolumn{{6}}{{l}}{{\textit{{{item_lab[item]}}}}} \\")
        for unit in ["delivered", "deflated_by_own_year", "real"]:
            row = g[(g.item == item) & (g.unit == unit)][yrs].iloc[0]
            body.append(["\\quad " + unit_lab[unit]] + [num(row[y], 1, pct=True) for y in yrs])
    tabular("lrrrrr", ["Median growth (\\%)"] + yrs, body, "t_growth.tex")


# ------------------------------------------------------------------ e) DiD
def t_did():
    d = pd.read_csv(RES / "did_units.csv")
    # b_unit is the coefficient on log price level of the stated column, which
    # equals b_delivered - b_real by construction (checked below).
    assert np.allclose(d.b_delivered - d.b_real, d.b_unit, atol=1e-8)
    exp_lab = {"fx_debt": "FX debt exposure (std.)", "export_share": "Export share (std.)",
               "short_term_share": "Short-term debt share (std.)", "leverage": "Leverage, debt/assets (std.)",
               "size": "Log total assets (std.)", "never_restated": "Never restated (0/1)"}
    out_lab = {"total_debt": "Log total debt", "total_assets": "Log total assets"}
    body = []
    for _, r in d.iterrows():
        body.append([exp_lab[r.exposure], out_lab[r.outcome], num(r.firms, 0),
                     f"{num(r.b_delivered, 3)} ({num(r.se_d, 3)})", pval(r.p_d),
                     f"{num(r.b_real, 3)} ({num(r.se_r, 3)})", pval(r.p_r),
                     f"{num(r.b_unit, 3)} ({num(r.se_u, 3)})"])
    tabular("llrlrlrl", ["Exposure", "Outcome", "Firms", "Delivered: coef. (s.e.)", "$p$",
                         "Consistent units: coef. (s.e.)", "$p$", "Difference (s.e.)"], body, "t_did.tex")


# ------------------------------------------------------------------ f) borrowing
def t_borrowing():
    b = pd.read_csv(RES / "borrowing_cost.csv").set_index("year")
    body = [[str(y), num(r.firms, 0), num(r.delivered, 1, pct=True), num(r.nominal, 1, pct=True),
             num(r.policy_rate_avg, 1), num(r.policy_rate_eop, 1)]
            for y, r in b.iterrows()]
    tabular("rrrrrr", ["Year", "Firms", r"As delivered (\%)", r"Consistent units (\%)",
                       r"Average policy rate (\%)", r"Year-end policy rate (\%)"], body, "t_borrowing.tex")


# ------------------------------------------------------------------ g) bundled
def t_bundled():
    b = pd.read_csv(RES / "bundled_cost.csv").set_index("year")
    o = pd.read_csv(RES / "bundled_over_clean.csv").set_index("year")
    body = []
    for y, r in b.iterrows():
        ratio = o["50%"].get(y, np.nan)
        body.append([str(y), num(r.bundled, 1, pct=True), num(r.fx_depreciation, 1, pct=True),
                     num(r.policy_rate_avg, 1), num(ratio, 2)])
    tabular("lrrrr", [r"Year", r"Bundled cost (\%)", r"Lira depreciation (\%)",
                      r"Average policy rate (\%)", r"Median bundled/clean ratio"], body, "t_bundled.tex")


# ------------------------------------------------------------- h) event study
def t_event():
    d = pd.read_csv(RES / "never_restated_event.csv")
    d = d[d.period != "2022-23 only"]
    body = []
    for y, g in d.groupby("period"):
        g = g.set_index("outcome")
        body.append([str(y)] + [f"{num(g.coef[k], 3)} ({g.se[k]:.3f})" for k in ("raw", "real", "logP")])
    tabular("lrrr", ["Year", "Delivered", "Consistent units", "Difference"], body, "t_event.tex")


# ------------------------------------------------------- i) currency-loss test
def t_bundled_fx():
    d = pd.read_csv(RES / "bundled_fx.csv")
    lab = {"bundled": "Bundled field", "clean": "Interest expense", "excess": "Bundled minus interest"}
    body = []
    for (o, y), g in d.groupby(["outcome", "years"], sort=False):
        g = g.set_index("regressor")
        body.append([lab[o], y.replace("-", "--"), f"{int(g.obs.iloc[0]):,}".replace(",", "{,}")]
                    + [f"{num(g.coef[k], 3)} ({g.se[k]:.3f})" for k in ("fx_debt", "fx_debt_x_dep")])
    tabular("llrrr", ["Expense / total assets", "Years", "Firm-years", "Lagged FX debt",
                      r"Lagged FX debt $\times$ depreciation"], body, "t_bundled_fx.tex")


if __name__ == "__main__":
    t_event()
    t_bundled_fx()
    t_rollforward()
    t_validation()
    t_vendors()
    t_filings()
    t_trim()
    t_growth()
    t_did()
    t_borrowing()
    t_bundled()
