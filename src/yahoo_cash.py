"""
Opening and closing cash from Yahoo Finance for the second-vendor cash test.

Türkiye: every firm in tr_panel_yahoo.csv. Argentina: a hand-listed set of
Buenos Aires tickers. Poland (no IAS 29): 100 firms drawn at random, seed 1.
The committed yahoo_cash.csv was downloaded on 23 December 2026. Yahoo
updates past years, so a later run will give different numbers.

Output: data/processed/yahoo_cash.csv
"""
from __future__ import annotations

import concurrent.futures as cf
import pathlib
import random
import time

import pandas as pd
import yfinance as yf

PROC = pathlib.Path(__file__).resolve().parents[1] / "data" / "processed"
AR = """AGRO ALUA AUSO BHIP BOLT BYMA CADO CAPX CARC CECO2 CELU CEPU CGPA2 COME
CRES CTIO CVH DGCU2 DGCE DOME DYCA EDN FERR FIPL GAMI GARO GCLA GRIM HARG HAVA
HSAT INTR INVJ IRSA IRCP LEDE LOMA LONG METR MIRG MOLA MOLI MORI MTR OEST PAMP
PATA POLL RICH RIGO ROSE SAMI SEMI TECO2 TGNO4 TGSU2 TRAN TXAR YPFD""".split()


def fetch(job):
    country, ticker = job
    for k in range(3):
        try:
            q = yf.Ticker(ticker).cashflow
            if q is None or q.empty:
                return []
            get = lambda name, col: q.loc[name, col] if name in q.index else None
            return [(country, ticker, c.year, get("Beginning Cash Position", c),
                     get("End Cash Position", c)) for c in q.columns]
        except Exception:
            time.sleep(2 * (k + 1))
    return []


def main():
    tr = pd.read_csv(PROC / "tr_panel_yahoo.csv").ticker.unique()
    m = pd.read_csv(PROC / "multi_panel.csv")
    pl = [t if "." in str(t) else f"{t}.WA" for t in m[m.country == "PL"].ticker.unique()]
    jobs = ([("AR", f"{t}.BA") for t in AR]
            + [("PL", t) for t in random.Random(1).sample(pl, 100)]
            + [("TR", f"{t}.IS") for t in tr])
    with cf.ThreadPoolExecutor(6) as ex:
        rows = [r for part in ex.map(fetch, jobs) for r in part]
    pd.DataFrame(rows, columns=["country", "ticker", "year", "open", "close"]).to_csv(
        PROC / "yahoo_cash.csv", index=False)


if __name__ == "__main__":
    main()
