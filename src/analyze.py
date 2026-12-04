"""PM2.5 vs. children's asthma ER visit rate, Georgia counties, 2019.

Run after build_dataset.py:  python src/analyze.py
Prints the results and writes results/results.txt and results/chart.png.
"""
import io
from contextlib import redirect_stdout
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import seaborn as sns

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import pearsonr, spearmanr

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
RESULTS = ROOT / "results"

# Child population (ages 0-17) for the four counties whose rate OASIS hides. We do not have
# the real numbers, so the hidden-county check tries a wide range instead.
ASSUMED_CHILD_POP = (250, 2000)


def corr(label, x, y):
    r, p = pearsonr(x, y)
    rho, rho_p = spearmanr(x, y)
    se = 1 / np.sqrt(len(x) - 3)
    lo, hi = np.tanh(np.arctanh(r) - 1.96 * se), np.tanh(np.arctanh(r) + 1.96 * se)
    print(f"{label:<34} n={len(x):<4} r={r:.3f}  p={p:.4f}  95% CI [{lo:.2f}, {hi:.2f}]  R2={r**2:.3f}  rho={rho:.3f} (p={rho_p:.4f})")
    return r


def main():
    df = pd.read_csv(PROC / "analysis_ready_dataset.csv", dtype={"fips": str})
    asthma = pd.read_csv(PROC / "asthma_2019_by_county.csv", dtype={"fips": str})
    pm = pd.read_csv(ROOT / "data" / "raw" / "cdc_pm25_georgia_by_county_2001-2020.csv",
                     dtype={"CountyFIPS": str}, index_col=False)

    print("PM2.5 range in the 155 counties:", df["pm25"].min(), "to", df["pm25"].max(), f"(sd {df['pm25'].std():.2f})")
    print("Share of 2019 PM2.5 values that are modeled, not monitored:",
          f"{(pm[pm['Year'] == 2019]['Data Comment'] == 'Modeled').mean():.0%}")
    print()

    print("Main result and checks")
    corr("main: 2019 PM2.5 vs. 2019 rate", df["pm25"], df["er_rate_2019"])
    nz = df[df["er_rate_2019"] > 0]
    corr("without the 2 zero-visit counties", nz["pm25"], nz["er_rate_2019"])
    corr("log(1 + rate)", df["pm25"], np.log1p(df["er_rate_2019"]))
    for start in (2015, 2010):
        avg = pm[(pm["Year"] >= start) & (pm["Year"] <= 2019)].groupby("CountyFIPS")["Value"].mean().rename("pm25_avg")
        tmp = df.merge(avg, left_on="fips", right_index=True)
        corr(f"mean PM2.5 {start}-2019", tmp["pm25_avg"], tmp["er_rate_2019"])

    print()
    print("Adding back the 4 counties with a hidden rate")
    hidden = asthma[asthma["er_rate_2019"].isna() & (asthma["er_visits_2019"] > 0)]
    pm19 = pm[pm["Year"] == 2019].set_index("CountyFIPS")["Value"]
    hidden = hidden.assign(pm25=hidden["fips"].map(pm19))
    print(hidden[["county", "er_visits_2019", "pm25"]].to_string(index=False))
    for pop in ASSUMED_CHILD_POP[::-1]:
        add = hidden.assign(er_rate_2019=hidden["er_visits_2019"] / pop * 1e5)
        both = pd.concat([df[["pm25", "er_rate_2019"]], add[["pm25", "er_rate_2019"]]])
        corr(f"if each has {pop:,} children", both["pm25"], both["er_rate_2019"])

    return df


def make_chart(df):
    sns.set_style("white")
    fig, ax = plt.subplots(figsize=(9, 6))
    sns.regplot(data=df, x="pm25", y="er_rate_2019", ax=ax,
                scatter_kws={"alpha": 0.4, "color": "#2E5EAA", "s": 20},
                line_kws={"color": "#D62728"})
    ax.set_title("Georgia Counties With More Fine-Particle Pollution\nShow No Clear Rise in Children's Asthma ER Visits", loc="left", fontsize=14)
    ax.set_xlabel("Annual Average PM2.5, 2019 (µg/m³)")
    ax.set_ylabel("Children's Asthma ER Visits, 2019\n(per 100,000 children ages 0-17)")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{int(v):,}"))
    ax.set_xticks([7, 8, 9, 10, 11])
    ax.set_xlim(6.9, 11.0)
    sns.despine()
    fig.savefig(RESULTS / "chart.png", dpi=150, bbox_inches="tight")


if __name__ == "__main__":
    RESULTS.mkdir(exist_ok=True)
    buf = io.StringIO()
    with redirect_stdout(buf):
        data = main()
    text = buf.getvalue()
    print(text, end="")
    (RESULTS / "results.txt").write_text(text)
    make_chart(data)
