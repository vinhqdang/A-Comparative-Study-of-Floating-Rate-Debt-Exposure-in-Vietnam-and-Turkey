"""
Can annual statements reveal which firms are exposed to interest rates?

Each firm's yearly change in borrowing cost is regressed on the change in the
market rate and the exchange rate. The slope is estimated on two random halves
of the firm's years and correlated across firms. The observed correlation is
compared with what the same procedure gives on simulated data in which every
firm's exposure is perfectly permanent: real regressors, normal noise with the
firm's own residual variance, and a dispersion of true slopes calibrated to the
observed dispersion of estimates.

Türkiye stops in 2021, before the first restated column, and drops the firms
whose 2021 unit is unknown. Vietnam runs to 2022.

Output: results/units/exposure_reliability.csv
"""
from __future__ import annotations

import warnings

warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd

import split_half as sh
from units import PROC, ROOT

N_SPLITS, N_SIMS = 100, 300


def slope_weights(X):
    """Row w such that w @ y is the least-squares coefficient on the rate."""
    return (np.linalg.inv(X.T @ X) @ X.T)[1]


def sample():
    d = sh._firm_years()
    u = pd.read_csv(PROC / "tr_units.csv")
    known = set(u[(u.year == 2021) & (u.state == "nominal")].ticker)
    tr = d.country == "TR"
    return d[~tr | ((d.year <= 2021) & d.firm.str[3:].isin(known))]


def run(d, c, rng):
    f = sh.full_window_estimates(d[d.country == c]).set_index("firm")
    groups = [g for k, g in d[d.country == c].groupby("firm") if k in f.index]
    n, L = len(groups), max(map(len, groups))
    R, Y, S = np.zeros((n, L)), np.zeros((n, L)), np.zeros(n)
    W, WF = np.zeros((2, N_SPLITS, n, L)), np.zeros((n, L))
    for i, g in enumerate(groups):
        X, y, m = np.column_stack([np.ones(len(g)), g.d_rate, g.d_lnfx]), g.d_ir.to_numpy(), len(g)
        b = np.linalg.lstsq(X, y, rcond=None)[0]
        S[i] = np.sqrt(((y - X @ b) ** 2).sum() / (m - 3))
        R[i, :m], Y[i, :m], WF[i, :m] = X[:, 1], y, slope_weights(X)
        for s in range(N_SPLITS):
            p = rng.permutation(m)
            for h, idx in enumerate((p[:m // 2], p[m // 2:])):
                try:
                    W[h, s, i, idx] = slope_weights(X[idx])
                except np.linalg.LinAlgError:
                    W[h, s, i] = np.nan

    def rho(y):
        a, b = (np.einsum("snl,nl->sn", w, y) for w in W)
        out = []
        for u, v in zip(a, b):
            ok = np.isfinite(u) & np.isfinite(v)
            u, v = (np.clip(z[ok], *np.quantile(z[ok], [.02, .98])) for z in (u, v))
            out.append(np.corrcoef(u, v)[0, 1])
        return float(np.mean(out))

    def simulate(tau2):
        return rng.normal(0, np.sqrt(tau2), n)[:, None] * R + rng.normal(size=(n, L)) * S[:, None]

    def spread(tau2):
        return np.mean([sh._clip(pd.Series((WF * simulate(tau2)).sum(1))).var() for _ in range(200)])

    V = sh._clip(f.beta_rate).var()
    lo, hi = 0.0, V
    for _ in range(12):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if spread(mid) < V else (lo, mid)
    sims = np.array([rho(simulate((lo + hi) / 2)) for _ in range(N_SIMS)])
    yrs = d[d.country == c].year
    return (c, yrs.min(), yrs.max(), n, np.median([len(g) for g in groups]), rho(Y), sims.mean(),
            *np.quantile(sims, [.025, .975]), spread(0.0) / V, (lo + hi) / 2 / V)


if __name__ == "__main__":
    d, rng = sample(), np.random.default_rng(0)
    out = pd.DataFrame([run(d, c, rng) for c in ("VN", "TR")],
                       columns=["country", "from", "to", "firms", "median_years", "observed", "sim_mean", "sim_lo", "sim_hi",
                                "noise_share_of_dispersion", "calibrated_true_share"])
    out.to_csv(ROOT / "results" / "units" / "exposure_reliability.csv", index=False)
    print(out.round(3).to_string())
