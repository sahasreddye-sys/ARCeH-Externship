"""Build the analysis dataset from the three raw files in data/raw.

Run from the repo root:  python src/build_dataset.py
Writes data/processed/analysis_ready_dataset.csv (one row per county) and
data/processed/asthma_2019_by_county.csv (all 159 counties, with a status column).
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"

COUNTS_FILE = RAW / "oasis_asthma_er_visits_0-17_by_county_2002-2020.xlsx"
RATE_FILE = RAW / "oasis_asthma_er_rate_2019_copied_from_screen.csv"
PM_FILE = RAW / "cdc_pm25_georgia_by_county_2001-2020.csv"


def load_counts():
    # Two header rows: column names, then a row that just says "ER Visits".
    df = pd.read_excel(COUNTS_FILE, header=2, dtype={"FIPS": str})
    df = df[df["FIPS"].astype(str).str.fullmatch(r"\d{5}")]
    out = df[["Geography", "FIPS", "2019"]].copy()
    out.columns = ["county", "fips", "er_visits_2019"]
    out["er_visits_2019"] = out["er_visits_2019"].astype(int)
    return out.reset_index(drop=True)


def load_rates():
    r = pd.read_csv(RATE_FILE)
    r.columns = ["county", "er_rate_2019"]
    # OASIS prints * instead of a rate when a county had only 1 to 4 events.
    r["er_rate_2019"] = pd.to_numeric(r["er_rate_2019"], errors="coerce")
    return r


def load_pm25():
    pm = pd.read_csv(RAW / PM_FILE.name, dtype={"CountyFIPS": str}, index_col=False)
    pm = pm.loc[:, ~pm.columns.str.startswith("Unnamed")]
    return pm


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    counts, rates, pm = load_counts(), load_rates(), load_pm25()

    asthma = counts.merge(rates, on="county", how="outer", validate="one_to_one", indicator=True)
    assert (asthma["_merge"] == "both").all(), "county names differ between the counts and rate files"
    asthma = asthma.drop(columns="_merge")

    asthma["status"] = "rate reported"
    asthma.loc[asthma["er_rate_2019"].isna(), "status"] = "rate hidden (1-4 visits)"
    asthma.loc[asthma["er_visits_2019"] == 0, "status"] = "zero visits"
    asthma.to_csv(OUT / "asthma_2019_by_county.csv", index=False)

    pm19 = pm[pm["Year"] == 2019][["CountyFIPS", "Value"]]
    pm19.columns = ["fips", "pm25"]
    assert pm19["fips"].is_unique and len(pm19) == 159

    merged = asthma.merge(pm19, on="fips", how="inner", validate="one_to_one")
    final = merged.dropna(subset=["er_rate_2019"])[["fips", "county", "pm25", "er_rate_2019"]].reset_index(drop=True)
    final.to_csv(OUT / "analysis_ready_dataset.csv", index=False)

    print(f"counties in counts file: {len(counts)}")
    print(f"counties after joining PM2.5: {len(merged)}")
    print(f"dropped, rate hidden: {merged['er_rate_2019'].isna().sum()}")
    print(f"rows in analysis_ready_dataset.csv: {len(final)}")


if __name__ == "__main__":
    main()
