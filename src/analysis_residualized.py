"""
Robustness check requested by the 2026-09-03 review (Domain reviewer,
Weakness 5 / Methodology reviewer, related note): does residualising the
short-term debt share against a pre-period credit-quality index rescue it as
an exposure proxy, rather than abandoning it as irretrievably
construct-invalid?

Motivation
----------
Section 6.4 of the manuscript ("Balance-sheet proxies") shows the raw
short-term debt share sign-flips across countries -- in Turkiye the most
short-funded tercile has the *worst* coverage (consistent with repricing
risk); in Vietnam it has the *best* coverage (consistent with the measure
tracking credit quality: strong borrowers roll cheap short-term paper).
The reviewer's suggested alternative to "no accounting-derived proxy can
work": maybe short-term debt share is tracking something real but confounded
with credit quality in a fixable way, e.g. residualising against a
credit-quality index.

Method
------
Using each firm's 2021 (pre-treatment, pre-restatement) Altman Z''-score as
the credit-quality index -- the same score already computed in the
processed panels and used elsewhere in the paper as a discarded *outcome*,
here used only as a pre-period *covariate*, so the inflation-restatement
confound (Proposition prop:restate) does not apply -- regress standardised
short-term debt share on standardised Altman Z within country and take the
residual. Re-run the exact DiD and event-study specifications of
src/analysis_flow.py with this residualised measure in place of the raw
standardised short-term debt share, for both countries.

This is an additional robustness exhibit, not a replacement for the paper's
main specifications; src/analysis_flow.py and src/analysis_beta.py are
unchanged.
"""
from __future__ import annotations

import pathlib
import sys
import warnings

warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
RES = ROOT / "results"

sys.path.insert(0, str(ROOT / "src"))
from analysis_flow import EXPO_YEAR, OUTCOMES, build, did, event  # noqa: E402


def _altman_at_expo_year() -> pd.DataFrame:
    """Firm-level Altman Z'' at EXPO_YEAR (2021), by country."""
    vn = pd.read_csv(PROC / "vn_panel.csv")
    vn["country"] = "VN"
    tr = pd.read_csv(PROC / "tr_panel.csv")
    tr["country"] = "TR"
    d = pd.concat([vn, tr], ignore_index=True)
    d = d[d.year == EXPO_YEAR][["country", "ticker", "altman_z"]]
    d["altman_z"] = d.altman_z.where(d.altman_z.between(-50, 100))
    return d


def residualise(df: pd.DataFrame) -> pd.DataFrame:
    """Add st_share_resid_z: st_share_z residualised against 2021 Altman Z,
    standardised within country."""
    altman = _altman_at_expo_year()
    df = df.merge(altman, on=["country", "ticker"], how="left")
    df["altman_z_std"] = df.groupby("country")["altman_z"].transform(
        lambda s: (s - s.mean()) / s.std())

    out = []
    for country, g in df.groupby("country"):
        m = g[["st_share_z", "altman_z_std"]].dropna()
        if len(m) < 30:
            g = g.assign(st_share_resid_z=np.nan)
            out.append(g)
            continue
        X = np.column_stack([np.ones(len(m)), m["altman_z_std"]])
        y = m["st_share_z"].to_numpy()
        coef, *_ = np.linalg.lstsq(X, y, rcond=None)
        resid = pd.Series(np.nan, index=g.index)
        idx = m.index
        fitted = X @ coef
        resid.loc[idx] = y - fitted
        resid_std = resid.std()
        g = g.assign(st_share_resid_z=(resid / resid_std) if resid_std and resid_std > 0 else resid)
        out.append(g)
    return pd.concat(out)


def tercile_coverage(df: pd.DataFrame, expo: str, country: str, year: int) -> pd.Series:
    d = df[(df.country == country) & (df.year == year)].dropna(subset=[expo, "icr"])
    if len(d) < 15:
        return pd.Series(dtype=float)
    d = d.copy()
    d["tercile"] = pd.qcut(d[expo], 3, labels=["low", "mid", "high"], duplicates="drop")
    return d.groupby("tercile")["icr"].median()


def main() -> None:
    df = build()
    df = residualise(df)

    print("=== Residualisation first stage: st_share_z on 2021 Altman Z (within country) ===")
    for country, g in df.groupby("country"):
        m = g[["st_share_z", "altman_z_std"]].dropna()
        if len(m) < 30:
            continue
        r2 = 1 - (df[df.country == country]["st_share_resid_z"].var()
                  / df[df.country == country]["st_share_z"].var())
        print(f"  {country}: n={len(m)}, R2 of first stage ~ {r2:.3f}")

    print("\n=== Does residualising remove the sign-flip? "
          "Median interest coverage by tercile, 2021 ===")
    for country in ("TR", "VN"):
        raw = tercile_coverage(df, "st_share_z", country, EXPO_YEAR)
        resid = tercile_coverage(df, "st_share_resid_z", country, EXPO_YEAR)
        print(f"  {country} raw st_share_z terciles:      "
              f"{raw.to_dict() if not raw.empty else 'insufficient n'}")
        print(f"  {country} residualised terciles:        "
              f"{resid.to_dict() if not resid.empty else 'insufficient n'}")

    rows = []
    for c in ("TR", "VN"):
        if df[df.country == c]["st_share_resid_z"].notna().sum() < 50:
            continue
        for y in OUTCOMES:
            r = did(df, c, y, "st_share_resid_z")
            if r:
                r["exposure"] = "st_share_resid_z"
                rows.append(r)

    tab = pd.DataFrame(rows)
    tab.to_csv(RES / "did_flow_residualized.csv", index=False)
    print("\n=== Residualised-exposure DiD: exposure x post, flow outcomes "
          "(firm FE + year FE, clustered by firm) ===")
    print(tab.to_string(index=False) if not tab.empty else "no estimates produced")

    for c in ("TR", "VN"):
        for y in ("ebit_margin", "debt_growth"):
            ev = event(df, c, y, "st_share_resid_z")
            if ev.empty:
                continue
            print(f"\n=== EVENT STUDY {c} / st_share_resid_z -> {y} ===")
            for _, r in ev.iterrows():
                s = ("***" if r.p < .01 else "**" if r.p < .05
                     else "*" if r.p < .1 else "")
                mark = "  <- treatment" if r.year == 2023 else ""
                print(f"  {int(r.year)}  {r.coef:+.4f} ({r.se:.4f}){s}{mark}")

    print(f"\nwrote {RES / 'did_flow_residualized.csv'}")


if __name__ == "__main__":
    main()
