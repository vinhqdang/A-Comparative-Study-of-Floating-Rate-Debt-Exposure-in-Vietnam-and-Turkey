"""
Exhibits for the purchasing-power unit analysis (static PDF, greyscale).

Reads data/processed/tr_units.csv, data/processed/vn_panel.csv,
data/processed/macro_rates.csv and the CSVs in results/units/, and writes
paper/tex/figs/units_rollforward.pdf, units_growth.pdf, units_borrowing.pdf.
Every plotted number comes from those files; nothing is typed in.
"""
from __future__ import annotations

import pathlib
import warnings

warnings.filterwarnings("ignore")

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import NullLocator, PercentFormatter

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROC, RES = ROOT / "data" / "processed", ROOT / "results" / "units"
FIG = ROOT / "paper" / "tex" / "figs"
FIG.mkdir(parents=True, exist_ok=True)


def serif_family() -> str:
    names = {f.name for f in font_manager.fontManager.ttflist}
    for c in ("Times New Roman", "Nimbus Roman", "Liberation Serif", "FreeSerif", "DejaVu Serif"):
        if c in names:
            return c
    return "serif"


plt.rcParams.update({
    "font.family": "serif",
    "font.serif": [serif_family()],
    "font.size": 7.5,
    "axes.labelsize": 7.5,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
    "legend.fontsize": 7,
    "axes.linewidth": 0.6,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "xtick.major.size": 2.5,
    "ytick.major.size": 2.5,
    "lines.linewidth": 1.0,
    "lines.markersize": 3.2,
    "mathtext.fontset": "stix",
    "pdf.fonttype": 42,
    "savefig.dpi": 300,
})

BLACK, DARK, MID = "black", "0.25", "0.5"


def panel_label(ax, text):
    """Panel letter and name sit above the frame, outside the plotting area."""
    ax.text(0.0, 1.02, text, transform=ax.transAxes, va="bottom", ha="left", fontsize=7.5)


# ---------------------------------------------------------------- rollforward
def fig_rollforward():
    u = pd.read_csv(PROC / "tr_units.csv")
    cp = pd.read_csv(RES / "cpi_predictions.csv", index_col=0)["cpi_ratio"]
    fig, axes = plt.subplots(2, 3, figsize=(6.3, 4.5), sharex=True, sharey=True)
    edges = np.geomspace(0.7, 4, 41)
    clipped = {}
    for ax, y in zip(axes.flat, range(2021, 2026)):
        r = u.loc[u.year.eq(y), "R"].dropna()
        clipped[y] = int((~r.between(0.7, 4)).sum())
        # Denominator is all firm-years with an observed R, including those outside the view.
        ax.hist(r, bins=edges, weights=np.full(len(r), 1 / len(r)),
                color="0.82", edgecolor="0.25", linewidth=0.3)
        ax.axvline(1, color=BLACK, lw=0.8, ls=(0, (3, 2)))
        ax.text(1, 0.03, "1", transform=ax.get_xaxis_transform(), ha="right", va="bottom",
                fontsize=6.8, bbox=dict(fc="white", ec="none", pad=0.6))
        keys = sorted([k for k in cp.index if k.startswith(f"{y}:")], key=lambda k: cp[k])
        for k in keys:
            v = cp[k]
            short = "Jun " if "Jun" in k else "Mar " if "Mar" in k else ""
            if y == 2025 and short == "Mar ":        # lower of the two 2025 lines
                ax.axvline(v, color=BLACK, lw=0.8, ls="-.")
                ax.text(v, 0.92, f"{short}{v:.3f}", transform=ax.get_xaxis_transform(),
                        ha="right", va="top", fontsize=6.8, bbox=dict(fc="white", ec="none", pad=0.6))
            elif y == 2025:
                ax.axvline(v, color=BLACK, lw=0.8, ls="-.")
                ax.text(v, 0.74, f"{short}{v:.3f}", transform=ax.get_xaxis_transform(),
                        ha="left", va="top", fontsize=6.8, bbox=dict(fc="white", ec="none", pad=0.6))
            else:
                ax.axvline(v, color=BLACK, lw=0.8, ls="-.")
                ax.text(v, 0.92, f"{v:.3f}", transform=ax.get_xaxis_transform(),
                        ha="left", va="top", fontsize=6.8, bbox=dict(fc="white", ec="none", pad=0.6))
        ax.set_xscale("log")
        ax.set_xlim(0.7, 4)
        ax.set_ylim(0, 1.0)
        ax.xaxis.set_minor_locator(NullLocator())
        ax.set_xticks([0.7, 1, 2, 4])
        ax.set_xticklabels(["0.7", "1", "2", "4"])
        ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
        ax.text(0.97, 0.97, str(y), transform=ax.transAxes, ha="right", va="top", fontsize=8)

    # Sixth cell carries the key; it is not a data panel.
    key = axes.flat[5]
    key.axis("off")
    handles = [Patch(fc="0.82", ec="0.25", lw=0.3, label="Firm-years, share of firms"),
               Line2D([], [], color=BLACK, lw=0.8, ls=(0, (3, 2)), label="R = 1 (no restatement)"),
               Line2D([], [], color=BLACK, lw=0.8, ls="-.", label="Published CPI ratio for the year")]
    key.legend(handles=handles, loc="center left", frameon=False, handlelength=2.2)
    for ax in axes[1]:
        ax.set_xlabel(r"Ratio $R$ (log scale)")
    for ax in axes[:, 0]:
        ax.set_ylabel("Share of firms")
    fig.subplots_adjust(hspace=0.22, wspace=0.12, left=0.1, right=0.985, top=0.97, bottom=0.11)
    fig.savefig(FIG / "units_rollforward.pdf", bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)
    print("wrote", FIG / "units_rollforward.pdf")
    print("R values outside 0.7-4 (not drawn):", clipped)


# ---------------------------------------------------------------- growth
def fig_growth():
    g = pd.read_csv(RES / "median_growth.csv")
    yrs = [str(y) for y in range(2021, 2026)]
    x = np.arange(len(yrs))
    series = [("deflated_by_own_year", "Database value deflated by own-year CPI",
               dict(color=BLACK, ls="-", marker="o", mfc=BLACK)),
              ("real", "Consistent units",
               dict(color=DARK, ls="--", marker="s", mfc="white"))]
    fig, axes = plt.subplots(1, 2, figsize=(6.3, 2.55), sharey=True)
    for ax, (item, label) in zip(axes, [("total_assets", "Total assets"), ("revenue", "Revenue")]):
        for unit, _, st in series:
            row = g[(g.item == item) & (g.unit == unit)][yrs].iloc[0].astype(float) * 100
            ax.plot(x, row.values, **st)
        ax.axhline(0, color="0.6", lw=0.6)
        ax.set_xticks(x)
        ax.set_xticklabels(yrs)
        ax.set_xlim(-0.3, len(yrs) - 0.7)
        panel_label(ax, label)
    axes[0].set_ylabel("Median growth (%)")
    for ax in axes:
        ax.set_xlabel("Year")
    handles = [Line2D([], [], label=lab, **{k: v for k, v in st.items() if k != "mfc"},
                      mfc=st.get("mfc")) for _, lab, st in series]
    fig.legend(handles=handles, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.04))
    fig.subplots_adjust(left=0.09, right=0.985, top=0.80, bottom=0.17, wspace=0.12)
    fig.savefig(FIG / "units_growth.pdf", bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)
    print("wrote", FIG / "units_growth.pdf")


# ---------------------------------------------------------------- borrowing
def fig_borrowing():
    bc = pd.read_csv(RES / "borrowing_cost.csv").set_index("year")
    bc = bc.loc[2022:2025]
    vn = pd.read_csv(PROC / "vn_panel.csv")
    macro = pd.read_csv(PROC / "macro_rates.csv")
    fig, axes = plt.subplots(1, 2, figsize=(6.3, 2.75))

    ax = axes[0]
    ax.plot(bc.index, bc.delivered * 100, "o-", color=BLACK, label="As delivered")
    ax.plot(bc.index, bc.nominal * 100, "s--", color=DARK, mfc="white", label="Consistent units")
    ax.plot(bc.index, bc.policy_rate_avg, ls="-.", color=MID, marker="^", ms=3.2,
            label="Average policy rate")
    ax.set_xticks(list(bc.index))
    ax.set_ylabel("Percent")
    ax.set_ylim(0, 55)
    ax.legend(frameon=False, loc="upper left")
    panel_label(ax, "Türkiye")

    ax = axes[1]
    v = vn[vn.implied_rate.between(0, 1) & vn.year.between(2011, 2025)]
    med = v.groupby("year").implied_rate.median() * 100
    lend = macro[macro.country.eq("VN")].set_index("year").lending_rate.reindex(med.index)
    ax.plot(med.index, med.values, "o-", color=BLACK, label="Implied rate (median)")
    ax.plot(lend.index, lend.values, "s--", color=DARK, mfc="white", label="Lending rate")
    ax.set_xticks(range(2011, 2026, 2))
    ax.set_ylim(0, 25)
    ax.legend(frameon=False, loc="upper right")
    panel_label(ax, "Vietnam")
    for ax in axes:
        ax.set_xlabel("Year")
    fig.subplots_adjust(left=0.09, right=0.985, top=0.88, bottom=0.17, wspace=0.22)
    fig.savefig(FIG / "units_borrowing.pdf", bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)
    print("wrote", FIG / "units_borrowing.pdf")
    print("VN lending rate years with data:", int(lend.notna().sum()), "of", len(lend))


if __name__ == "__main__":
    fig_rollforward()
    fig_growth()
    fig_borrowing()
