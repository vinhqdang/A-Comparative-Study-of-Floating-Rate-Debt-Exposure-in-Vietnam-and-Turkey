"""
Decode the purchasing-power unit of every Turkish firm-year.

Problem
-------
Under IAS 29 a filing states the current year AND its comparative column in
the money of the current balance-sheet date. Databases that keep the latest
version of each year therefore splice columns stated at different price
levels, while firms with a foreign functional currency stay nominal.

Test
----
Cash is monetary, so opening cash in column t and closing cash in column t-1
are the same balance. Their ratio

    R_t = opening cash (column t) / closing cash (column t-1)

is 1 in ordinary accounting. With C_s the CPI at date s and P_t the price
level column t is stated in, exactly three things can happen:

    nominal          P_t = C_t   R_t = C_{t-1} / P_{t-1}
    restated         P_t = C_u   R_t = C_u     / P_{t-1}
    index-scaled   P_t = C_u   R_t = (C_{t-1} / P_{t-1}) * (C_u / C_t)

for a later date u. Scaling is allowed only from 2024: before that the two
vendors agree on revenue, so no scaling took place (see validate() in
analysis_units.py). Two irregular patterns in the first year are resolved with
the 2023 step and the balance sheet:

  R_2022 = 1 or C_2023/C_2022, then R_2023 = C_2024/C_2023
      the 2022 column is in Dec 2023 money. Either 2021 already was too
      (recent listings report 2021 from a restated prospectus) or opening cash
      was not fully restated. The two cannot be told apart, so 2021 and earlier
      are set to undecoded for these firms.
  R_2022 = 1, then R_2023 = C_2024/C_2022, and closing cash in the cash-flow
  statement is C_2022/C_2023 of balance-sheet cash
      the balance sheet is restated and the cash-flow statement is not.

Walking forward from 2021 (nominal for everyone), the
observed R_t picks out one case and one date. Nothing is estimated: a
firm-year either matches a published CPI ratio within TOL or is left undecoded.

Outputs: data/processed/tr_units.csv, data/processed/cpi_tr.csv
"""
from __future__ import annotations

import io
import json
import pathlib

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "tr"
PROC = ROOT / "data" / "processed"
TOL = 0.004
YEARS = range(2022, 2026)
BIS = ("https://stats.bis.org/api/v2/data/dataflow/BIS/WS_LONG_CPI/1.0/"
       "M.TR.628?format=csv&startPeriod=2014-01")


def cpi() -> pd.Series:
    """Monthly Turkish CPI from the BIS, cached so results are reproducible."""
    path = PROC / "cpi_tr.csv"
    if not path.exists():
        import requests
        d = pd.read_csv(io.StringIO(requests.get(BIS, timeout=60).text))
        d[["TIME_PERIOD", "OBS_VALUE"]].rename(
            columns={"TIME_PERIOD": "month", "OBS_VALUE": "cpi"}).to_csv(path, index=False)
    return pd.read_csv(path).set_index("month").cpi


def cash_rollforward() -> pd.DataFrame:
    rows = []
    for p in sorted(RAW.glob("*.json")):
        ticker, y0 = p.stem.rsplit("_", 1)
        try:
            items = {x.get("itemCode"): x for x in json.loads(p.read_text(encoding="utf-8")).get("value", [])}
        except (ValueError, AttributeError):
            continue
        for i in range(1, 5):
            def val(code):
                try:
                    return float(items[code][f"value{i}"])
                except (KeyError, TypeError, ValueError):
                    return np.nan
            rows.append((ticker, int(y0) + i - 1, val("4CBK"), val("4CBL"), val("1AA")))
    d = (pd.DataFrame(rows, columns=["ticker", "year", "cash_open", "cash_close", "cash_bs"])
         .drop_duplicates(["ticker", "year"], keep="last").sort_values(["ticker", "year"]))
    g = d.groupby("ticker")
    prev = g.cash_close.shift()
    d["R"] = np.where((g.year.diff() == 1) & (prev > 0) & (d.cash_open > 0), d.cash_open / prev, np.nan)
    return d.reset_index(drop=True)


def decode(R: dict[int, float], C: pd.Series, cc: float = np.nan) -> dict[int, tuple[str, str]]:
    """Walk one firm forward from nominal 2021; stop at the first mismatch."""
    dates = [f"{y}-12" for y in range(2022, 2026)] + ["2026-03", "2026-06"]
    P_prev, out = C["2021-12"], {}
    for t in YEARS:
        r = R.get(t, np.nan)
        if not np.isfinite(r):
            break
        Ct, Cl = C[f"{t}-12"], C[f"{t-1}-12"]
        cand = [("nominal", f"{t}-12", Cl / P_prev)]
        for u in dates:
            if u >= f"{t}-12":
                cand.append(("restated", u, C[u] / P_prev))
                if u > f"{t}-12" and t >= 2024:
                    cand.append(("index-scaled", u, Cl / P_prev * C[u] / Ct))
        if t == 2022 and abs(np.log(R.get(2023, np.nan) / (C["2024-12"] / C["2023-12"]))) <= TOL:
            # Next step starts from Dec 2023, so this column is in Dec 2023 money.
            cand = [("restated", "2023-12", v) for v in
                    (C["2023-12"] / P_prev, C["2023-12"] / C["2022-12"], 1.0)]
        cand.sort(key=lambda k: abs(np.log(r / k[2])))
        if abs(np.log(r / cand[0][2])) > TOL:
            break
        out[t] = cand[0][:2]
        P_prev = C[cand[0][1]]
        # Balance sheet restated, cash-flow statement nominal.
        if (t == 2022 and out[t][0] == "nominal"
                and abs(np.log(cc / (C["2022-12"] / C["2023-12"]))) <= 0.01):
            out[t] = ("restated", "2023-12")
    return out


def main() -> pd.DataFrame:
    C = cpi()
    d = cash_rollforward()
    rec = []
    for ticker, g in d.groupby("ticker"):
        R = g.set_index("year").R.to_dict()
        z = g[g.year == 2022]
        cc = float((z.cash_close / z.cash_bs.where(z.cash_bs > 0)).iloc[0]) if len(z) else np.nan
        got = decode(R, C, cc) if g.year.eq(2021).any() else {}
        rec += [(ticker, y, *got.get(y, ("undecoded", ""))) for y in YEARS if y in R]
    k = pd.DataFrame(rec, columns=["ticker", "year", "state", "price_date"])
    d = d.merge(k, on=["ticker", "year"], how="left")
    pre = d.year <= 2021
    d.loc[pre, "state"] = "nominal"
    d.loc[pre, "price_date"] = d.year[pre].astype(str) + "-12"
    avg = C.groupby(C.index.str[:4]).mean()
    r22 = d[d.year == 2022].set_index("ticker").R
    y22 = k[(k.year == 2022) & (k.price_date == "2023-12")].ticker
    odd = [t for t in y22 if min(abs(np.log(r22[t])), abs(np.log(r22[t] / (C["2023-12"] / C["2022-12"])))) <= TOL
           and abs(np.log(d[(d.ticker == t) & (d.year == 2023)].R.iloc[0] / (C["2024-12"] / C["2023-12"]))) <= TOL]
    d.loc[pre & d.ticker.isin(odd), ["state", "price_date"]] = ["undecoded", ""]
    print("firms with undecoded pre-period:", len(odd), "of which R_2022 = 1:", sum(abs(np.log(r22[t])) <= TOL for t in odd))
    d["P_stock"] = d.price_date.map(C)
    # Nominal flows are in average-of-year money, then scaled if index-scaled.
    own = (d.year.astype(str) + "-12").map(C)
    d["P_flow"] = np.where(d.state == "restated", d.P_stock,
                           d.year.astype(str).map(avg) * d.P_stock / own)
    d.to_csv(PROC / "tr_units.csv", index=False)
    s = d[d.year.isin(YEARS)]
    print(s.groupby(["year", "state"]).size().unstack(fill_value=0))
    print(s[s.R.notna()].groupby(["year", "state", "price_date"]).size())
    return d


if __name__ == "__main__":
    main()
