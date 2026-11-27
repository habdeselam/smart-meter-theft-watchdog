"""Level-feature figures for the report (notebook 02 shows the same analysis without saving its plots).

Run from the project root, after notebooks/03_feature_table.ipynb:
    python report/make_level_figures.py
Same population as notebook 02: training and validation customers, test set and all-zero meters excluded.
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FIGURES = ROOT / "report" / "figures"
HONEST, THIEF = "#257DE0", "#F47230"

features = pd.read_csv(ROOT / "data" / "processed" / "features.csv", index_col="CONS_NO")
split = pd.read_csv(ROOT / "data" / "processed" / "split.csv", index_col="CONS_NO")
labels = pd.read_csv(ROOT / "data" / "raw" / "data.csv", usecols=["CONS_NO", "FLAG"], index_col="CONS_NO")["FLAG"]
keep = split["split"].ne("test") & split["active"]
level = features.loc[keep, [c for c in features.columns if c.startswith("lvl_")]]
y = labels[keep]

fig, axes = plt.subplots(2, 4, figsize=(15, 7))
for ax, column in zip(axes.flat, level.columns):
    parts = ax.boxplot([np.log1p(level.loc[y.eq(0), column]), np.log1p(level.loc[y.eq(1), column])],
                       showfliers=False, patch_artist=True, widths=0.6)
    for patch, color in zip(parts["boxes"], [HONEST, THIEF]):
        patch.set_facecolor(color)
        patch.set_alpha(0.75)
    for median in parts["medians"]:
        median.set_color("#1B2330")
    ax.set_xticks([1, 2], ["Honest", "Thief"])
    ax.set_title(column)
    ax.grid(axis="y", color="#EEF1F5")
axes.flat[0].set_ylabel("log(1 + value)")
axes.flat[4].set_ylabel("log(1 + value)")
axes.flat[-1].axis("off")
fig.suptitle(f"Level and volatility features, honest vs thieves ({keep.sum():,} customers, test set and all-zero meters excluded)")
fig.tight_layout()
fig.savefig(FIGURES / "lvl_01_by_class.png", dpi=150)

corr = level.corr(method="spearman")
fig, ax = plt.subplots(figsize=(7.5, 6))
image = ax.imshow(corr, cmap="RdBu_r", vmin=-1, vmax=1)
ax.set_xticks(range(len(corr)), corr.columns, rotation=45, ha="right")
ax.set_yticks(range(len(corr)), corr.columns)
for i in range(len(corr)):
    for j in range(len(corr)):
        ax.text(j, i, f"{corr.iloc[i, j]:.2f}", ha="center", va="center",
                color="white" if abs(corr.iloc[i, j]) > 0.6 else "#1B2330", fontsize=9)
fig.colorbar(image, ax=ax, label="Spearman correlation")
ax.set_title("Correlation of the level features")
fig.tight_layout()
fig.savefig(FIGURES / "lvl_02_correlation.png", dpi=150)
print("saved lvl_01_by_class.png and lvl_02_correlation.png |", keep.sum(), "customers,", round(y.mean() * 100, 2), "% thieves")
