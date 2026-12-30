# Groundwater levels in a karst aquifer: Floridan aquifer system, Florida

How did water levels vary in wells of the Floridan aquifer system that have a daily record of at least about ten years?

This is a small, reproducible analysis of open data from the US Geological Survey (USGS). It covers download, quality checks, annual levels, trends and an independent check of the numbers.

![Water levels in eight wells, 2015 to 2026](figures/water_levels.png)

## Main results

- Twelve wells met the search criteria. **Eight were analysed**; four were left out for the reasons given below.
- Over water years 2015 to 2026, the slope of the annual mean level ranged from −30 to +2 cm/yr. The 95% interval excludes zero in four wells, all with falling levels.
- **Only one decline is robust.** At Verna 1A the interval excludes zero in every variant tested, and the result holds after adjusting for testing eight wells at once (adjusted p = 0.046). The decline at Weeki Wachee depends on 2026: without that year, its interval includes zero.
- The two Verna wells also have the largest seasonal range, about 6 to 7 m between the highest and lowest months of a year. In the other six wells it is 0.7 to 1.6 m.

| Well | Slope (cm/yr) | 95% interval | Adjusted p | Seasonal range (m) | Interval excludes zero without 2026? |
|---|---|---|---|---|---|
| Manatee Springs | −0.1 | −5.2 to 5.8 | 1.000 | 0.8 | No |
| CE-76 (Ocala) | −2.5 | −10.4 to 2.6 | 0.499 | 0.7 | No |
| Weeki Wachee | −8.6 | −18.5 to −0.9 | 0.243 | 1.6 | No |
| Bay Lake | −3.1 | −7.4 to 1.3 | 0.458 | 1.1 | No |
| Lake Oliver | 1.6 | −0.2 to 3.1 | 0.346 | 0.7 | Yes |
| Bexley 2 | −3.8 | −5.6 to −1.1 | 0.243 | 0.8 | Yes |
| Verna 0-1 | −14.4 | −24.1 to −1.4 | 0.217 | 6.8 | No |
| Verna 1A | −30.3 | −51.5 to −9.8 | 0.046 | 5.8 | Yes |

![Map of the wells](figures/wells_map.png)

## Data

- **Levels:** daily maximum groundwater level above datum, in feet, from the [USGS Water Data API](https://api.waterdata.usgs.gov/). Downloaded on 30 December 2026 and kept up to 30 September 2026, the end of water year 2026.
- **Selection:** wells in Florida coded to the Floridan aquifer system (`S400FLORDN`), with a daily series that starts by the end of 2016 and was still active in November 2026.
- **Outline of Florida:** US Census Bureau.

A copy of the data is in `data/`, so the analysis can be repeated even if the USGS revises its records. A few recent values are still provisional (`results/screening.csv` has the count).

## Method

1. **Months and years.** A month counts with at least 20 days of data, and a water year (October to September) with at least 10 valid months. The annual level is the mean of the monthly means.
2. **Screening.** A well is analysed if it has at least 10 valid years out of 12, a depth of at least 50 ft, and few abrupt jumps (more than 5 ft in one day on no more than 1% of the days).
3. **Datum.** Some wells use NGVD 29 and others NAVD 88. Levels are never compared between wells: each one is shown relative to its own mean.
4. **Trend.** Theil–Sen slope with a 95% interval, and the Mann–Kendall test, with Holm's adjustment for eight wells.
5. **Checks.** `05_verify.py` recomputes slopes and p-values with the Python standard library only. `06_sensitivity.py` repeats the analysis with other choices of period and completeness.

### Wells left out

| Well | Reason |
|---|---|
| Sarasota 23rd St and Sarasota Hickory Ave | Levels jump by more than 5 ft on 12% and 15% of the days, a pattern consistent with pumping |
| Sea World Drive | Only 2 valid years in the period, after a gap of more than 18 years |
| Starke | A 32 ft well named "surficial", which may not represent the Floridan aquifer |

## Limitations

- **Twelve years is short.** One dry or wet year can change a slope, as Weeki Wachee shows.
- **Cause is not tested.** The data show how levels changed, not why. Separating rainfall, pumping and other effects would need more data.
- The series are daily **maximum** levels, not daily means.
- The test assumes independent years. Aquifers have memory, so the p-values may be too optimistic.
- The local aquifer code of Verna 1A is "Limestone Aquifer", while the nearby Verna 0-1 is coded "Floridan Aquifer System". Both have the national Floridan code, but they may not tap exactly the same interval.
- Eight wells, chosen by record length, do not represent the whole aquifer.
- The pumping explanation for the Sarasota wells is an interpretation of the pattern, not a documented fact.

## Run it again

```
conda env create -f environment.yml
conda activate karst-levels
python src/02_check.py
python src/03_analysis.py
python src/04_figures.py
python src/05_verify.py
python src/06_sensitivity.py
```

`python src/01_download.py` fetches the data again. It needs no key, but the USGS may have revised some values since.

## Files

| Folder | Content |
|---|---|
| `src/` | The six scripts, numbered in order |
| `data/` | Well list, daily levels, state outline and download record |
| `results/` | Screening, monthly and annual levels, trends, sensitivity |
| `figures/` | The two figures above |

## About

Lucas Daniel Cunha de Paula, geologist and PhD candidate in hydrogeology. The code was written with the help of an AI assistant (Claude).

Code under the MIT License. USGS and US Census Bureau data are in the public domain.
