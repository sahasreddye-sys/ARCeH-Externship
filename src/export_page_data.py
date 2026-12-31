"""Write assets/page_data.js, the data behind the chart on index.html.

Run after build_dataset.py:  python src/export_page_data.py
County outlines in assets/ga_counties.json come from the us-atlas package
(US Census Bureau shapes), already projected and simplified.
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def main():
    asthma = pd.read_csv(ROOT / "data/processed/asthma_2019_by_county.csv", dtype={"fips": str})
    pm = pd.read_csv(ROOT / "data/raw/cdc_pm25_georgia_by_county_2001-2020.csv",
                     dtype={"CountyFIPS": str}, index_col=False)
    shapes = json.loads((ROOT / "assets/ga_counties.json").read_text())

    def mean_since(start):
        return pm[pm["Year"].between(start, 2019)].groupby("CountyFIPS")["Value"].mean()

    air = {start: mean_since(start) for start in (2019, 2015, 2010)}
    rows = []
    for c in asthma.itertuples():
        shape = shapes[c.fips]
        rows.append({
            "n": c.county,
            "v": int(c.er_visits_2019),
            "r": None if pd.isna(c.er_rate_2019) else c.er_rate_2019,
            "a": [round(float(air[s][c.fips]), 3) for s in (2019, 2015, 2010)],
            "x": shape["x"], "y": shape["y"], "d": shape["d"],
        })
    assert len(rows) == 159
    out = ROOT / "assets/page_data.js"
    out.write_text("const COUNTIES = " + json.dumps(rows, separators=(",", ":")) + ";\n")
    print(f"wrote {len(rows)} counties to {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
