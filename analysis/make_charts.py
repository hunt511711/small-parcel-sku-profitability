"""Charts for the README, drawn from output/ after run_analysis.py."""
from __future__ import annotations

from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd

matplotlib.use("Agg")
ROOT = Path(__file__).resolve().parents[1]
OUT, IMG = ROOT / "output", ROOT / "images"
BLUE, RED, GRAY, INK, INK2, GRID = "#257de0", "#ec4647", "#9c9c9c", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": GRID,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.labelcolor": INK2,
                     "axes.grid": True, "grid.color": GRID, "axes.axisbelow": True})


def waterfall(s: pd.Series) -> None:
    steps = [("Revenue", s.revenue), ("Product cost", -s.product_cost), ("Parcel freight", -s.parcel_cost),
             ("Cartons", -s.box_cost), ("Pick-pack labor", -s.labor_cost), ("Labels & dunnage", -s.label_dunnage)]
    fig, ax = plt.subplots(figsize=(8, 4), dpi=150)
    running = 0.0
    for i, (name, v) in enumerate(steps):
        bottom = running if v >= 0 else running + v
        ax.bar(i, abs(v) / 1e3, bottom=bottom / 1e3, color=BLUE if v >= 0 else GRAY, width=0.6)
        ax.text(i, (running + max(v, 0)) / 1e3 + 25, (f"-${-v / 1e3:,.0f}k" if v < 0 else f"${v / 1e3:,.0f}k"), ha="center", color=INK, fontsize=8)
        running += v
    ax.bar(len(steps), running / 1e3, color=BLUE, width=0.6)
    ax.text(len(steps), running / 1e3 + 25, f"${running / 1e3:,.0f}k", ha="center", color=INK, fontsize=8)
    ax.set_xticks(range(len(steps) + 1), [n for n, _ in steps] + ["Contribution"], fontsize=8)
    ax.set_ylabel("$ thousands")
    ax.grid(axis="x", visible=False)
    ax.set_title(f"Parcel orders keep {running / s.revenue:.0%} of revenue after fulfillment costs",
                 loc="left", color=INK, fontsize=11)
    fig.tight_layout()
    fig.savefig(IMG / "contribution_waterfall.png")


def pareto(skus: pd.DataFrame) -> None:
    losers = skus[skus.contribution < 0].sort_values("contribution")
    cum = (-losers.contribution).cumsum() / -losers.contribution.sum()
    n80 = int((cum < 0.8).sum()) + 1
    fig, ax = plt.subplots(figsize=(8, 3.6), dpi=150)
    ax.plot(range(1, len(cum) + 1), cum * 100, color=RED, lw=2)
    ax.axhline(80, color=GRAY, lw=1, ls="--")
    ax.axvline(n80, color=GRAY, lw=1, ls="--")
    ax.text(n80 + 6, 40, f"{n80} SKUs cause 80%\nof the losses", color=INK, fontsize=9)
    ax.set_xlabel("Money-losing SKUs, largest loss first")
    ax.set_ylabel("% of total loss")
    ax.set_ylim(0, 102)
    ax.set_title(f"{len(losers)} SKUs lose money, but a short list explains most of it", loc="left", color=INK, fontsize=11)
    fig.tight_layout()
    fig.savefig(IMG / "loss_pareto.png")


def drivers(skus: pd.DataFrame) -> None:
    d = (skus[skus.contribution < 0].groupby("loss_driver")
         .agg(loss=("contribution", lambda x: -x.sum()), n=("sku", "count")).sort_values("loss"))
    fig, ax = plt.subplots(figsize=(8, 3.2), dpi=150)
    ax.barh(d.index, d.loss / 1e3, color=RED, height=0.55)
    for i, (loss, n) in enumerate(zip(d.loss, d.n)):
        ax.text(loss / 1e3 + 0.5, i, f"${loss / 1e3:,.1f}k  ({n} SKUs)", va="center", color=INK, fontsize=8)
    ax.set_xlim(0, d.loss.max() / 1e3 * 1.3)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Lost contribution, $ thousands")
    ax.set_title("Why SKUs lose money on parcel", loc="left", color=INK, fontsize=11)
    fig.tight_layout()
    fig.savefig(IMG / "loss_drivers.png")


if __name__ == "__main__":
    IMG.mkdir(exist_ok=True)
    summary = pd.read_csv(OUT / "summary.csv", index_col=0)["value"].astype(float)
    skus = pd.read_csv(OUT / "sku_profitability.csv")
    waterfall(summary)
    pareto(skus)
    drivers(skus)
    print("charts written")
