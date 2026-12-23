"""
Checks of the Empirical Economics decision letter (EMEC-D-26-02164) against
the paper's own data. Run from anywhere; needs network access for the FX
series used by src/exposure.py.

A. What split-half correlation would we see if exposure were PERFECTLY
   permanent? Each firm keeps one true theta in every year; noise is set to
   that firm's own full-window residual variance (normal, iid), regressors
   are the real ones. The question is whether the low observed correlation
   rules permanence out, not whether it proves it.
B. Who is actually in the pooled exposure-by-dose regression, and does the
   significant implied-rate interaction survive logs and a 2022 exposure date?
"""
import pathlib, sys, warnings
warnings.filterwarnings("ignore")
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np
import pandas as pd
from linearmodels.panel import PanelOLS
import analysis_dose as ad
import split_half as sh

N_SPLITS, N_SIMS = 200, 400
rng = np.random.default_rng(0)


def slope_weights(X):
    """Row w such that w @ y is the OLS coefficient on d_rate."""
    return (np.linalg.inv(X.T @ X) @ X.T)[1]


def part_a():
    d = sh._firm_years()
    full = sh.full_window_estimates(d).set_index("firm")
    for c in ("VN", "TR"):
        f = full[full.country == c]
        groups = [(k, g) for k, g in d[d.country == c].groupby("firm") if k in f.index]
        L = max(len(g) for _, g in groups)
        n = len(groups)
        R, Y, S = np.zeros((n, L)), np.zeros((n, L)), np.zeros(n)
        W, WF = np.zeros((2, N_SPLITS, n, L)), np.zeros((n, L))
        ratio = []
        for i, (k, g) in enumerate(groups):
            X = np.column_stack([np.ones(len(g)), g.d_rate, g.d_lnfx])
            y, m = g.d_ir.to_numpy(), len(g)
            b = np.linalg.lstsq(X, y, rcond=None)[0]
            S[i] = np.sqrt(((y - X @ b) ** 2).sum() / (m - 3))
            R[i, :m], Y[i, :m] = X[:, 1], y
            WF[i, :m] = slope_weights(X)
            v_full = np.linalg.inv(X.T @ X)[1, 1]
            for s in range(N_SPLITS):
                p = rng.permutation(m)
                for h, idx in enumerate((p[:m // 2], p[m // 2:])):
                    try:
                        W[h, s, i, idx] = slope_weights(X[idx])
                        ratio.append(np.linalg.inv(X[idx].T @ X[idx])[1, 1] / v_full)
                    except np.linalg.LinAlgError:
                        W[h, s, i] = np.nan

        def rho(y):
            a, b = np.einsum("snl,nl->sn", W[0], y), np.einsum("snl,nl->sn", W[1], y)
            out = []
            for u, v in zip(a, b):
                ok = np.isfinite(u) & np.isfinite(v)
                u, v = (np.clip(z[ok], *np.quantile(z[ok], [.02, .98])) for z in (u, v))
                out.append(np.corrcoef(u, v)[0, 1])
            return float(np.mean(out))

        obs = rho(Y)
        V = sh._clip(f.beta_rate).var()

        def simulate(tau2):
            return (rng.normal(0, np.sqrt(tau2), n)[:, None] * R
                    + rng.normal(size=(n, L)) * S[:, None])

        # Calibrate the permanent variance so simulated full-window slopes have
        # the dispersion the paper reports (V). V minus the median sampling
        # variance overshoots, because sampling variance is right-skewed.
        def spread(tau2):
            return np.mean([sh._clip(pd.Series((WF * simulate(tau2)).sum(1))).var()
                            for _ in range(200)])
        a, b = 0.0, V
        for _ in range(12):
            mid = (a + b) / 2
            a, b = (mid, b) if spread(mid) < V else (a, mid)
        tau2 = (a + b) / 2
        print(f"{c}: Var(theta_hat)={V:.2e}; with NO true dispersion, noise alone gives "
              f"{spread(0.0):.2e}; calibrated permanent variance={tau2:.2e}")
        sims = np.array([rho(simulate(tau2)) for _ in range(N_SIMS)])
        lo, hi = np.quantile(sims, [.025, .975])
        print(f"{c}: firms={n}  observed rho={obs:.3f}  if fully permanent: "
              f"mean={sims.mean():.3f}, 95% range [{lo:.3f}, {hi:.3f}], "
              f"share of sims <= observed={np.mean(sims <= obs):.3f}")
        print(f"    half-window / full-window sampling variance, median ratio = {np.median(ratio):.1f}")


def part_b():
    df = ad.load_all()
    print("\nfirms by country-year:\n", df.groupby(["country", "year"]).firm.nunique().unstack())
    df["log_rate"] = np.log(df.implied_rate.where(df.implied_rate > 0))
    df["tvar"] = df.year * 100 + df.country.astype("category").cat.codes
    dz = pd.Series(ad.DOSE)
    dz = (dz - dz.mean()) / dz.std()
    for yr in (2021, 2022):
        pre = df[df.year == yr].groupby("firm").st_debt_share.mean().dropna().rename("expo")
        d = df.merge(pre, on="firm")
        d["treat"] = d.groupby("country").expo.transform(lambda s: (s - s.mean()) / s.std()) * d.post
        d["treat_dose"] = d.treat * d.country.map(dz)
        print(f"\nexposure dated {yr}: firms = {d.groupby('country').firm.nunique().to_dict()}")
        for y in ("implied_rate", "log_rate", "icr", "ebit_margin"):
            s = d.dropna(subset=[y, "treat", "treat_dose"]).set_index(["firm", "tvar"])
            r = PanelOLS(s[y], s[["treat", "treat_dose"]], entity_effects=True, time_effects=True
                         ).fit(cov_type="clustered", cluster_entity=True)
            print(f"  {y:13s} firms={s.index.get_level_values(0).nunique():5d}  "
                  f"exposure x dose = {r.params['treat_dose']:+.4f} (p={r.pvalues['treat_dose']:.3f})")


if __name__ == "__main__":
    part_a()
    part_b()
