"""Checks on the asthma side of the data.

The 2019 county rates could not be downloaded from OASIS, so they were copied
from the results page by hand (data/raw/oasis_asthma_er_rate_2019_copied_from_screen.csv).
The visit counts did download as a file. This script checks the copied rates against
the downloaded counts so a copying mistake would show up.

Run after build_dataset.py:  python src/check_asthma_data.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"

a = pd.read_csv(PROC / "asthma_2019_by_county.csv", dtype={"fips": str})
problems = 0


def report(ok, text):
    global problems
    print(("ok    " if ok else "FAIL  ") + text)
    problems += 0 if ok else 1


# 1. Same 159 counties in both files, nothing duplicated
report(len(a) == 159 and a["fips"].is_unique and a["county"].is_unique, "159 unique counties, names line up across the two files")

# 2. OASIS hides a rate only when a county had 1-4 visits.
hidden = a["er_rate_2019"].isna()
should_hide = a["er_visits_2019"].between(1, 4)
report((hidden == should_hide).all(), f"rate is hidden exactly for counties with 1-4 visits ({hidden.sum()} counties)")
zero = a["er_visits_2019"] == 0
report((a.loc[zero, "er_rate_2019"] == 0).all(), f"counties with 0 visits have a rate of 0 ({zero.sum()} counties)")
report((a.loc[~hidden & ~zero, "er_rate_2019"] > 0).all(), "every other county has a positive rate")

# 3. Statewide total in the counts file
total = int(a["er_visits_2019"].sum())
report(total == 23068, f"2019 visits add up to 23,068 (got {total:,}); the OASIS page shows 23,068 for the state")

# 4. Implied child population = visits / rate * 100,000
shown = a[~hidden & ~zero].copy()
shown["implied_pop"] = shown["er_visits_2019"] / shown["er_rate_2019"] * 1e5
print(f"      implied children 0-17 across these {len(shown)} counties: {shown['implied_pop'].sum():,.0f}")
print(f"      smallest {shown['implied_pop'].min():,.0f} ({shown.loc[shown['implied_pop'].idxmin(), 'county']}), "
      f"largest {shown['implied_pop'].max():,.0f} ({shown.loc[shown['implied_pop'].idxmax(), 'county']})")
report(2.3e6 < shown["implied_pop"].sum() < 2.7e6, "implied total is about 2.5 million children, which fits a rate per 100,000 children")


# 5. Could each copied rate come from a whole-number population?
#    rate = round(visits / pop * 100000, 1). In small counties one extra child changes the
#    rate by more than the 0.1 rounding step, so a mistyped digit usually has no matching
#    population. In big counties nearly any rate fits, so those counties tell us nothing.
def fits_some_population(visits, rate):
    center = visits / rate * 1e5
    pops = np.arange(max(1, int(center) - 5), int(center) + 7)
    return bool((np.round(visits / pops * 1e5, 1) == rate).any())


shown["step"] = 1e5 * shown["er_visits_2019"] / shown["implied_pop"] ** 2  # rate change per extra child
shown["fits"] = [fits_some_population(v, r) for v, r in zip(shown["er_visits_2019"], shown["er_rate_2019"])]
informative = shown[shown["step"] >= 0.2]
print(f"      {len(informative)} of {len(shown)} counties are small enough for this check to catch a typo")
report(informative["fits"].all(), f"all {len(informative)} of those rates match a whole-number population")
bad = shown[~shown["fits"]]
if len(bad):
    print(bad[["county", "er_visits_2019", "er_rate_2019", "step"]].to_string(index=False))

print()
print("Counties whose rate is hidden or zero:")
print(a[hidden | zero][["county", "fips", "er_visits_2019", "status"]].to_string(index=False))
print(f"\n{problems} check(s) failed")
raise SystemExit(1 if problems else 0)
