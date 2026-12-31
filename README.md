# ARCeH Externship

Work from the ARCeH children's environmental health data analytics externship (run through Extern, October to November 2026).

**Question:** Do Georgia counties with more fine-particle air pollution (PM2.5) have higher rates of children's asthma ER visits?

**Answer:** Not clearly. Across 155 Georgia counties in 2019 the correlation was weak and could not be told apart from zero.

| | |
|---|---|
| Pearson r | 0.137 (95% CI -0.02 to 0.29) |
| p-value | 0.0895 |
| Spearman rho | 0.098 (p = 0.2228) |
| R² | 0.019, so PM2.5 accounts for about 2% of the difference between counties |
| Counties | 155 of 159 |

A strong link is ruled out. A small one is not. The project page, with an interactive map and chart, is at https://sahasreddye-sys.github.io/ARCeH-Externship/. The written brief for a public health program lead is in `brief.html`.

![Scatter plot of PM2.5 against asthma ER visit rate by county](results/chart.png)

## Run it

Python 3.10 or newer.

```
pip install -r requirements.txt
python src/build_dataset.py
python src/check_asthma_data.py
python src/analyze.py
```

`build_dataset.py` reads the three files in `data/raw/` and writes `data/processed/analysis_ready_dataset.csv`. `check_asthma_data.py` tests the asthma data (see below). `analyze.py` prints the results, saves them to `results/results.txt` and draws `results/chart.png`. The numbers in `results/results.txt` match the ones submitted to Extern. `export_page_data.py` is only needed if the data changes; it rewrites `assets/page_data.js` for the project page.

## Data

All three files are in `data/raw/` as downloaded or copied.

**Asthma ER visits.** Georgia Department of Public Health, OASIS web query tool. Query: ER Visits by Residence, 0-17 years of age, asthma, all counties, 2002 to 2020. The file is hospital billing data for Georgia residents seen in non-federal acute care hospitals in Georgia. It has visit counts only, not rates.
`oasis_asthma_er_visits_0-17_by_county_2002-2020.xlsx` (downloaded 25 Oct 2026)

**Asthma ER visit rates, 2019.** OASIS shows rates on its results page but had no download for them. The 2019 column was copied from the screen into a csv. Rates are per 100,000 children; the page does not say so, and the check below supports it. OASIS hides a rate when a county had only 1 to 4 visits, so four counties have no rate.
`oasis_asthma_er_rate_2019_copied_from_screen.csv`

**PM2.5.** CDC National Environmental Public Health Tracking Network, Data Explorer. Query: Air Quality, "PM2.5: Highest Annual Average Concentration (Monitor + Modeled Data)", state by county, Georgia, all years. Values are µg/m³. The file is 2001 to 2020; the analysis uses 2019. About 89% of the 2019 values are modeled, not measured by a monitor.
`cdc_pm25_georgia_by_county_2001-2020.csv`

The two sources are joined on the 5-digit county FIPS code. The rate file has county names only, so it is matched to the visits file (which has FIPS) by name; the script stops if any name fails to match.

## Checking the copied asthma rates

Because the rates were typed in by copying, `src/check_asthma_data.py` checks them against the downloaded visit counts:

- A rate is hidden for exactly the counties with 1 to 4 visits, and the two counties with 0 visits show a rate of 0.
- The 2019 visits add up to the state total on the OASIS page, 23,068.
- Visits divided by rate gives an implied child population. It sums to about 2.5 million, which is right for Georgia children and confirms the rates are per 100,000.
- In 53 of the 153 counties, the population is small enough that one extra child moves the rate by more than the 0.1 rounding. For those, each copied rate has to match a whole-number population, and all 53 do. A mistyped digit would probably fail this test. For the larger counties almost any rate would pass, so the test says nothing about them.

The checks do not prove the copy is perfect, but a copying error that matters would need to survive all of them.

## The counties without a clean rate

- **Four counties with a hidden rate** (Echols, Glascock, Taliaferro, Webster, 2 to 4 visits each) were left out of the main result. `analyze.py` adds them back using a wide range of assumed child populations (250 to 2,000, an assumption, because the real numbers are not in these files). With them in, r is between 0.133 and 0.148, so leaving them out does not change the conclusion.
- **Two counties with zero visits** (Dade, Quitman) are kept in the main result. Dropping them gives r = 0.124. OASIS only counts visits to Georgia hospitals, so zero may partly mean residents were seen in hospitals across a state line. That has not been checked.

## Other checks

Same file, same script (`results/results.txt`):

| Version | n | r | p |
|---|---|---|---|
| Main result | 155 | 0.137 | 0.0895 |
| Without the 2 zero-visit counties | 153 | 0.124 | 0.1274 |
| log(1 + rate) | 155 | 0.118 | 0.1422 |
| Average PM2.5 over 2015 to 2019 | 155 | 0.119 | 0.1394 |
| Average PM2.5 over 2010 to 2019 | 155 | 0.147 | 0.0671 |

## Limits

- Counties are compared with each other, so this says nothing about any one child.
- PM2.5 only varies from 7.2 to 10.8 µg/m³ across Georgia, which leaves little contrast to detect an effect.
- Small counties have few visits, so their rates jump around.
- One year (2019). Visits reflect access to care as well as asthma.
- Income, housing and other things that affect asthma are not in the data.

## Files

```
index.html                   project page (published with GitHub Pages)
assets/                      county data and outlines the project page draws
brief.html, my_chart.png     written brief and its chart
src/                         build_dataset.py, check_asthma_data.py, analyze.py, export_page_data.py
data/raw/                    the three source files
data/processed/              files built by the scripts, plus the copy used for the Extern submission
results/                     results.txt and chart.png from analyze.py
notebooks/                   the original Colab notebooks (Project 2 data prep and analysis, Project 4 stress test)
```

The notebooks are what was run during the externship and they read from Google Drive paths, so they will not run as they are. The `src/` scripts are the same steps rewritten to run from this repo.
