"""
Main estimates: what mixed purchasing-power units do to Turkish firm data.

Reads data/processed/tr_units.csv (src/units.py) and writes one CSV per
exhibit to results/units/. "Delivered" is the database value; "nominal" and
"real" convert it with the decoded price date of that firm-year.
"""
from __future__ import annotations

import pathlib
import warnings

warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
from linearmodels.panel import PanelOLS

from units import YEARS, cpi

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROC, OUT = ROOT / "data" / "processed", ROOT / "results" / "units"
OUT.mkdir(parents=True, exist_ok=True)
C = cpi()
DEC = lambda y: C[f"{y}-12"]
AVG = C.groupby(C.index.str[:4]).mean()


def save(df, name, **kw):
    df.to_csv(OUT / f"{name}.csv", **kw)
    print(f"\n== {name} ==\n{df.round(4).to_string()}")


def fx_depreciation():
    """Year-end change in lira per dollar, from the BIS exchange-rate series."""
    path = PROC / "usdtry_eoy.csv"
    if not path.exists():
        import io
        import requests
        u = "https://stats.bis.org/api/v2/data/dataflow/BIS/WS_XRU/1.0/M.TR.TRY.E?format=csv&startPeriod=2014-12"
        d = pd.read_csv(io.StringIO(requests.get(u, timeout=60).text))
        d = d[d.TIME_PERIOD.str.endswith("-12")]
        d.assign(year=d.TIME_PERIOD.str[:4].astype(int))[["year", "OBS_VALUE"]].to_csv(path, index=False)
    return pd.read_csv(path).set_index("year").OBS_VALUE.pct_change()


def validate(a):
    """Out-of-sample check on revenue, a line the decoder never sees.

    Yahoo keeps the latest ANNUAL filing, the brokerage the latest filing or
    its own indexation, so the decoded date predicts the revenue ratio.
    """
    q = a[a.year.isin([2023, 2024, 2025]) & (a.rev_y > 0) & (a.revenue > 0) & a.P_stock.notna()].copy()
    q["ratio"] = q.revenue / q.rev_y
    ann = q.year.map({2023: DEC(2024), 2024: DEC(2025), 2025: DEC(2025)})
    own = q.year.map(DEC)
    q["pred"] = np.where(q.state == "restated", q.P_stock / ann, q.P_stock / own)
    q["usd"] = ~q.ratio.between(.5, 2)
    q["hit"] = near(q.ratio, q.pred)
    q["hit_if_one"] = near(q.ratio, 1)
    t = q[~q.usd].groupby(["year", "state"]).agg(firms=("hit", "size"), predicted=("pred", "median"), observed=("ratio", "median"), hit=("hit", "mean"), hit_if_one=("hit_if_one", "mean"))
    save(t, "validation_revenue")
    x = q[q.usd]
    print("excluded firm-years", len(x), "above 10:", int((x.ratio > 10).sum()), "below 0.5:", int((x.ratio < .5).sum()),
          "2 to 10:", int(x.ratio.between(2, 10).sum()))
    # How often would an unrelated ratio match by accident, and does TOL matter?
    import units
    rng = np.random.default_rng(0)
    raw = units.cash_rollforward()
    w = raw[raw.year == 2022].R.dropna()
    fake = np.exp(rng.uniform(np.log(.5), np.log(4), 20000))
    rows, keep = [], units.TOL
    for tol in (.001, .002, .004, .008):
        units.TOL = tol
        rows.append((tol, np.mean([2022 in units.decode({2022: r}, C) for r in w]), np.mean([2022 in units.decode({2022: r}, C) for r in fake])))
    units.TOL = keep
    save(pd.DataFrame(rows, columns=["tolerance", "matched_2022", "matched_random"]), "decoder_tolerance", index=False)
    s = a[a.year.isin(YEARS) & a.P_stock.notna()]
    r = np.log(s.P_stock / s.year.map(DEC))
    save(r.groupby(s.year).agg(["count", "mean", "std", "min", "max"]), "unit_gap")


def near(x, v, tol=.005):
    return (x / v - 1).abs() < tol


def load():
    u = pd.read_csv(PROC / "tr_units.csv")
    a = pd.read_csv(PROC / "tr_panel.csv").merge(
        u[["ticker", "year", "R", "state", "price_date", "P_stock", "P_flow"]], on=["ticker", "year"], how="left")
    y = pd.read_csv(PROC / "tr_panel_yahoo.csv")[["ticker", "year", "interest_expense", "revenue"]]
    a = a.merge(y.rename(columns={"interest_expense": "int_y", "revenue": "rev_y"}), on=["ticker", "year"], how="left")
    a = a[a.year.between(2015, 2025)].sort_values(["ticker", "year"]).reset_index(drop=True)
    pos = lambda s: s.where(s > 0)
    for c in ("total_debt", "total_assets"):
        a[c + "_nom"] = a[c] * a.year.map(DEC) / a.P_stock
        a[c + "_real"] = a[c] / a.P_stock
    a["revenue_nom"] = a.revenue * a.year.astype(str).map(AVG) / a.P_flow
    a["revenue_real"] = a.revenue / a.P_flow
    # Yahoo's interest line excludes FX losses but may be in USD or at another
    # price date; the revenue ratio puts it in the brokerage panel's units.
    scale = pos(a.revenue) / pos(a.rev_y)
    a["int_clean"] = a.int_y.abs() * scale
    g = a.groupby("ticker")
    a["ok"] = g.year.diff() == 1
    lag = g[["total_debt", "total_debt_nom"]].shift().where(a.ok)
    flow = a.year.astype(str).map(AVG) / a.P_flow
    lim = lambda s: s.where(s.between(0, 3))
    for tag, i in (("clean", a.int_clean), ("bundled", a.interest_expense.abs())):
        a[f"rate_{tag}_delivered"] = lim(i / pos((a.total_debt + lag.total_debt) / 2))
        a[f"rate_{tag}_nominal"] = lim(i * flow / pos((a.total_debt_nom + lag.total_debt_nom) / 2))
    return a


def rollforward(a):
    rows = []
    for y in range(2017, 2026):
        r = a[a.year == y].R.dropna()
        m = r.round(3).mode().iloc[0]
        rows.append((y, len(r), near(r, 1).mean(), r.median(), m, near(r, m).mean()))
    save(pd.DataFrame(rows, columns=["year", "firms", "share_at_1", "median", "mode", "share_at_mode"]), "rollforward", index=False)
    pred = {"2022: Dec23/Dec21": DEC(2023) / DEC(2021), "2023: Dec24/Dec23": DEC(2024) / DEC(2023),
            "2024: Dec25/Dec24": DEC(2025) / DEC(2024), "2025: Jun26/Dec25": C["2026-06"] / DEC(2025),
            "2025: Mar26/Dec25": C["2026-03"] / DEC(2025)}
    save(pd.Series(pred, name="cpi_ratio").to_frame(), "cpi_predictions")
    s = a[a.year.isin(YEARS) & a.R.notna()].groupby(["year", "state"]).size().unstack(fill_value=0)
    save(s, "states")


def cpi_argentina():
    """Monthly national CPI (INDEC) from the Argentine open-data API."""
    path = PROC / "cpi_ar.csv"
    if not path.exists():
        import requests
        u = ("https://apis.datos.gob.ar/series/api/series/?ids=148.3_INIVELNAL_DICI_M_26"
             "&start_date=2021-12-01&limit=200&format=json")
        d = [(k[:7], v) for k, v in requests.get(u, timeout=60).json()["data"]]
        pd.DataFrame(d, columns=["month", "cpi"]).to_csv(path, index=False)
    return pd.read_csv(path).set_index("month").cpi


def vendors():
    ar = cpi_argentina()
    # Firms with a June year-end show June-to-June ratios.
    save(pd.DataFrame([(y, m, ar[f"{y + 1}-{m}"] / ar[f"{y}-{m}"]) for y, m in ((2023, "12"), (2024, "12"), (2024, "06"), (2025, "06"))],
                      columns=["year", "month", "cpi_ratio"]), "cpi_predictions_ar", index=False)
    d = pd.read_csv(PROC / "yahoo_cash.csv").sort_values(["country", "ticker", "year"])
    g = d.groupby("ticker")
    prev = g.close.shift()
    d["R"] = np.where((g.year.diff() == 1) & (prev > 0) & (d.open > 0), d.open / prev, np.nan)
    rows = []
    for (c, y), x in d[d.year.between(2023, 2025)].groupby(["country", "year"]):
        r = x.R.dropna()
        off = r[~near(r, 1)]
        m = off.round(3).mode().iloc[0]
        rows.append((c, y, len(r), near(r, 1).mean(), m, near(r, m).mean()))
    june = d[(d.country == "AR") & (d.year == 2025) & near(d.R, ar["2026-06"] / ar["2025-06"], .001)]
    print("Argentine firms at the June ratio in 2025:", list(june.ticker))
    save(pd.DataFrame(rows, columns=["country", "year", "firms", "share_at_1", "mode_not_1", "share_at_mode"]), "vendors", index=False)


def filings(a):
    """Database values against figures typed in from the firms' own reports."""
    f = pd.read_csv(ROOT / "data" / "filings_check.csv")
    raw = pd.read_csv(PROC / "tr_units.csv")[["ticker", "year", "cash_open"]]
    z = a.merge(raw, on=["ticker", "year"], how="left").set_index(["ticker", "year"])
    col = {"Revenue": "revenue", "Total assets": "total_assets", "Opening cash": "cash_open"}
    f["filed"] = f.filed_value * f.filing_unit / 1e9
    f["database"] = [z.loc[(r.ticker, r.year), col[r["item"]]] / 1e9 for _, r in f.iterrows()]
    f["ratio"] = f.database / f.filed
    save(f[["firm", "item", "year", "report", "filed", "database", "ratio"]], "filings_check", index=False)


def growth(a):
    g = a.groupby("ticker")
    rows = []
    for v in ("revenue", "total_assets", "total_debt"):
        z = {"delivered": a[v], "nominal": a[v + "_nom"], "real": a[v + "_real"],
             # What a careful user would do without knowing the unit problem:
             # year-end CPI for balances, average CPI for revenue.
             "deflated_by_own_year": a[v] / (a.year.astype(str).map(AVG) if v == "revenue" else a.year.map(DEC))}
        use = a.ok & a.P_stock.notna() & g.P_stock.shift().notna()
        for k, s in z.items():
            q = (s / s.where(s > 0).groupby(a.ticker).shift() - 1).where(use)
            rows.append((v, k, *[q[a.year == y].median() for y in range(2021, 2026)]))
    save(pd.DataFrame(rows, columns=["item", "unit", *range(2021, 2026)]), "median_growth", index=False)


def borrowing_cost(a):
    pol = pd.read_csv(PROC / "macro_rates.csv").query("country=='TR'").set_index("year")
    d = a[a.rate_clean_delivered.notna() & a.rate_clean_nominal.notna() & a.year.between(2022, 2025)]
    t = d.groupby("year").agg(firms=("ticker", "size"), delivered=("rate_clean_delivered", "median"),
                              nominal=("rate_clean_nominal", "median"))
    save(t.join(pol[["policy_rate_eop", "policy_rate_avg"]]), "borrowing_cost")
    save(d.groupby(["state", "year"])[["rate_clean_delivered", "rate_clean_nominal"]].median().unstack(), "borrowing_cost_by_state")
    w = d.pivot(index="ticker", columns="year", values="rate_clean_nominal").dropna(subset=[2022, 2024])
    x = d.pivot(index="ticker", columns="year", values="rate_clean_delivered").loc[w.index]
    print("balanced 2022/2024 firms", len(w), "nominal", w[[2022, 2024]].median().round(3).to_dict(), "delivered", x[[2022, 2024]].median().round(3).to_dict())
    # How much do the magnitudes depend on where implausible rates are cut?
    base, rows = a[a.year.isin([2022, 2024])].copy(), []
    lag = a.groupby("ticker")[["total_debt", "total_debt_nom"]].shift().where(a.ok).loc[base.index]
    flow = base.year.astype(str).map(AVG) / base.P_flow
    pos = lambda s: s.where(s > 0)
    base["d"] = base.int_clean / pos((base.total_debt + lag.total_debt) / 2)
    base["n"] = base.int_clean * flow / pos((base.total_debt_nom + lag.total_debt_nom) / 2)
    dp = pol.policy_rate_avg[2024] - pol.policy_rate_avg[2022]
    for cut in (.5, 1, 2, 3, np.inf):
        z = base[base.d.between(0, cut) & base.n.between(0, cut)].pivot(index="ticker", columns="year", values=["d", "n"]).dropna()
        up = {k: 100 * (z[k][2024].median() - z[k][2022].median()) for k in "dn"}
        rows.append((cut, len(z), up["n"], up["d"], 1 - up["d"] / up["n"], up["n"] / dp, up["d"] / dp))
    save(pd.DataFrame(rows, columns=["max_rate", "firms", "rise_consistent", "rise_delivered", "understated", "per_point_consistent", "per_point_delivered"]), "borrowing_cost_trim", index=False)
    vn = pd.read_csv(PROC / "vn_panel.csv").groupby("year").implied_rate.agg(["count", "median"])
    vn = vn[vn["count"] >= 100].join(pd.read_csv(PROC / "macro_rates.csv").query("country=='VN'").set_index("year").lending_rate).dropna()
    save(pd.DataFrame([(vn.index.min(), vn.index.max(), vn["median"].corr(vn.lending_rate), vn["median"].diff().corr(vn.lending_rate.diff()))],
                      columns=["from", "to", "corr_level", "corr_change"]), "vietnam_check", index=False)
    b = a[a.rate_bundled_nominal.notna()].groupby("year").agg(firms=("ticker", "size"), bundled=("rate_bundled_nominal", "median"))
    b["fx_depreciation"] = fx_depreciation()
    save(b.join(pol[["policy_rate_eop", "policy_rate_avg"]]), "bundled_cost")
    q = a[(a.int_clean > 0) & a.interest_expense.abs().gt(0) & a.year.between(2022, 2025)]
    save((q.interest_expense.abs() / q.int_clean).groupby(q.year).describe(percentiles=[.25, .5, .75])[["count", "25%", "50%", "75%"]], "bundled_over_clean")


def bundled_fx(a):
    """Does the bundled expense line carry currency losses?"""
    fx = (-(a.net_fx_position / a.total_assets)).where(lambda z: z.between(-1, 1)).clip(lower=0)
    q = a.assign(fx_debt=fx.groupby(a.ticker).shift().where(a.ok))
    q["fx_debt_x_dep"] = q.fx_debt * q.year.map(fx_depreciation())
    q["bundled"] = q.interest_expense.abs() / q.total_assets
    q["clean"] = q.int_clean / q.total_assets
    q["excess"] = q.bundled - q.clean
    rows = []
    for y, lo, hi in (("bundled", 2016, 2021), ("bundled", 2016, 2025), ("clean", 2022, 2025), ("excess", 2022, 2025)):
        z = q[q.year.between(lo, hi)].dropna(subset=[y, "fx_debt", "fx_debt_x_dep"]).copy()
        z[y] = z[y].clip(*z[y].quantile([.01, .99]))
        z = z.set_index(["ticker", "year"])
        m = PanelOLS(z[y], z[["fx_debt", "fx_debt_x_dep"]], entity_effects=True, time_effects=True).fit(cov_type="clustered", cluster_entity=True)
        rows += [(y, f"{lo}-{hi}", k, m.params[k], m.std_errors[k], m.pvalues[k], len(z)) for k in m.params.index]
    save(pd.DataFrame(rows, columns=["outcome", "years", "regressor", "coef", "se", "p", "obs"]), "bundled_fx", index=False)
    z = q[q.year.between(2022, 2025) & q.fx_debt.notna()]
    save(z.groupby(z.fx_debt.gt(0).map({True: "net FX debt", False: "none"}))[["bundled", "clean", "excess"]].median(), "bundled_excess_by_fx")


def regressions(a):
    e = a[a.year == 2021].set_index("ticker")
    foreign = a[a.year.isin([2022, 2023])].pivot(index="ticker", columns="year", values="state")
    foreign = foreign.index[(foreign[2022] == "nominal") & (foreign[2023] == "nominal")]
    X = pd.DataFrame({"fx_debt": -(e.net_fx_position / e.total_assets).where(lambda s: s.between(-2, 2)),
                      "export_share": e.export_share.where(lambda s: s.between(0, 1)),
                      "short_term_share": e.st_debt_share.where(lambda s: s.between(0, 1)),
                      "leverage": e.debt_to_assets, "size": np.log(e.total_assets.where(e.total_assets > 0))})
    X = (X - X.mean()) / X.std()
    X["never_restated"] = X.index.isin(foreign).astype(float)
    d = a[a.P_stock.notna() & a.year.between(2017, 2025)].merge(X.add_prefix("x_"), left_on="ticker", right_index=True)
    d["logP"] = np.log(d.P_stock)
    d["rel_unit"] = np.log(d.P_stock / d.year.map(DEC))

    def fit(s, y, x):
        s = s.dropna(subset=[y, x]).copy()
        s["t"] = s[x] * (s.year >= 2022)
        s = s.set_index(["ticker", "year"])
        r = PanelOLS(s[y], s[["t"]], entity_effects=True, time_effects=True).fit(cov_type="clustered", cluster_entity=True)
        return r.params.t, r.std_errors.t, r.pvalues.t, s.index.get_level_values(0).nunique()
    rows = []
    for x in [c for c in d if c.startswith("x_")]:
        for v in ("total_debt", "total_assets"):
            s = d[d[v] > 0].assign(raw=lambda q: np.log(q[v]), real=lambda q: np.log(q[v + "_real"]))
            b = [fit(s, y, x) for y in ("raw", "real", "logP")]
            rows.append((x[2:], v, b[0][3], *b[0][:3], *b[1][:3], *b[2][:3]))
    save(pd.DataFrame(rows, columns=["exposure", "outcome", "firms", "b_delivered", "se_d", "p_d", "b_real", "se_r", "p_r", "b_unit", "se_u", "p_u"]), "did_units", index=False)
    print("never restated:", len(foreign), sorted(foreign))

    # Same comparison ending in 2023, and year by year.
    q = d[d.total_assets > 0].assign(raw=lambda z: np.log(z.total_assets), real=lambda z: np.log(z.total_assets_real))
    out = [("2022-23 only", y, *fit(q[q.year <= 2023], y, "x_never_restated")) for y in ("raw", "real", "logP")]
    for y in ("raw", "real", "logP"):
        z, cs = q.copy(), []
        for yr in range(2017, 2026):
            if yr != 2021:
                z[f"e{yr}"] = z.x_never_restated * (z.year == yr); cs.append(f"e{yr}")
        z = z.dropna(subset=[y]).set_index(["ticker", "year"])
        m = PanelOLS(z[y], z[cs], entity_effects=True, time_effects=True).fit(cov_type="clustered", cluster_entity=True)
        out += [(k[1:], y, m.params[k], m.std_errors[k], m.pvalues[k], z.index.get_level_values(0).nunique()) for k in cs]
    save(pd.DataFrame(out, columns=["period", "outcome", "coef", "se", "p", "firms"]), "never_restated_event", index=False)

    # Is the leverage collapse an accounting artefact? Restated v never restated.
    r = a[a.year.isin([2022, 2023])].pivot(index="ticker", columns="year", values="state")
    rest = r.index[(r[2022] == "restated") & (r[2023] == "restated")]
    s = a[(a.ticker.isin(rest) | a.ticker.isin(foreign)) & a.debt_to_assets.gt(0) & a.year.between(2017, 2025)].copy()
    s["restated"] = s.ticker.isin(rest).astype(float)
    s["lev"], s["loglev"] = s.debt_to_assets, np.log(s.debt_to_assets)
    save(s.pivot_table(index="year", columns="restated", values="debt_to_assets", aggfunc=["median", "count"]), "leverage_by_group")
    out = []
    for y in ("lev", "loglev"):
        q, cs = s.copy(), []
        for yr in range(2017, 2026):
            if yr != 2021:
                q[f"e{yr}"] = q.restated * (q.year == yr); cs.append(f"e{yr}")
        q = q.set_index(["ticker", "year"])
        m = PanelOLS(q[y], q[cs], entity_effects=True, time_effects=True).fit(cov_type="clustered", cluster_entity=True)
        out += [(y, int(k[1:]), m.params[k], m.std_errors[k], m.pvalues[k]) for k in cs]
        dd = fit(s, y, "restated"); out.append((y, "post", dd[0], dd[1], dd[2]))
    save(pd.DataFrame(out, columns=["outcome", "year", "coef", "se", "p"]), "leverage_event", index=False)


if __name__ == "__main__":
    a = load()
    for f in (rollforward, validate, filings, growth, borrowing_cost, bundled_fx, regressions):
        f(a)
    vendors()
