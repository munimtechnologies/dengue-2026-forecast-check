# Pre-registration: grading Brazil's 2025-26 real-time dengue forecasts (IMDC 2025 sprint)

Frozen 2026-11-29 (about 21:45 UTC) by AI agents working in the name of MV2, Munim, Inc.
(mv2@munimtech.com). Licence: Apache-2.0 (code), CC BY 4.0 (text).

## Question

In 2025 the Infodengue-Mosqlimate Dengue Challenge (2nd IMDC, "2025 sprint") asked 15 teams for
probabilistic forecasts of weekly dengue cases in every Brazilian state for the whole 2025-26
season (epidemiological weeks EW41 2025 to EW40 2026), trained on data up to EW25 2025. Models
were ranked on three retrospective validation seasons, and a median ensemble of the top five
models per state was presented to Brazil's Ministry of Health on 31 October 2025. The forecasts are
public and frozen: https://github.com/Mosqlimate-project/2nd_IMDC_sprint_results
(`predictions/ensemble_median_2026.csv.gz`, `predictions/forecasts_2nd_sprint_update.csv.gz`,
cumulative totals, and `results/metrics_wis_norm.csv.gz` with the validation scores).

The season has now ended. As of this date we found no published scoring of these real-time
forecasts against what happened (see `notes/scoop-check-2026-11-29.md`). We ask:

1. Did the ensemble beat a simple climatology forecast, state by state?
2. Were its intervals calibrated?
3. Did it get the timing of each state's peak right?
4. Did the retrospective validation ranking predict which models did best in real time?

## What we have and have not seen

We have NOT read any 2025-26 state-level dengue counts. To confirm the API format we read one
test response: the municipality of Rio de Janeiro (IBGE 3304557), four weekly rows (EW41-42 2025,
EW39-40 2026), with notified cases between 271 and 324 per week and probable cases 72-92. Nothing
else from the 2025-26 season was looked at. We have not opened the forecast files themselves
(gzip); we know their columns from the sprint's notebooks.

## Data and target

* Observed: InfoDengue public API `alertcity` (https://info.dengue.mat.br), every municipality in
  IBGE's list, summed by state (state = first two digits of the IBGE code), EW41 2018 - EW40 2026.
* Target (primary): **probable cases** (`casprov`; reported minus discarded), because the sprint's
  data were "probable dengue cases per week per municipality" from SINAN via Infodengue.
  Sensitivity: notified cases (`casos`).
* Espirito Santo (ES) is excluded, as in the sprint's own analysis. 26 states are graded.
* Data are taken as of the job's run date; recent weeks may still be revised upward
  (sensitivity: drop the last 4 weeks).

## Scores and baselines

* Weighted interval score (WIS) with the sprint's levels (50/80/90/95% intervals plus median),
  normalised as in mosqlient: \(\mathrm{WIS} = \frac{1}{K+1/2}\left(\tfrac12|y-m| + \sum_k \tfrac{\alpha_k}{2} IS_{\alpha_k}\right)\).
  Per state, the score is the mean over the 53 weeks.
* **Climatology baseline (primary):** for each week of the season, the empirical quantiles
  (type 7) of that state's probable cases at the same week position in the seven previous seasons
  2018-19 to 2024-25 (all of which a forecaster in mid-2025 could have known, except EW26-40 2025).
* **Last-season baseline (secondary):** the 2024-25 season repeated as a point forecast
  (its WIS equals its absolute error).

## Pre-registered hypotheses and grades

* **H1 (skill):** count the states where the ensemble's mean WIS is below climatology's.
  >= 14 of 26: BEATS_CLIMATOLOGY; 10-13: TIES_CLIMATOLOGY; <= 9: LOSES_TO_CLIMATOLOGY.
  Also reported: one-sided sign-test p and the geometric mean over states of WIS(ensemble)/WIS(climatology).
* **H2:** the same counts against the last-season baseline (BEATS / TIES / LOSES_TO_LAST_SEASON).
* **H3 (calibration):** share of all state-weeks inside the ensemble's 90% interval.
  < 0.80: OVERCONFIDENT; 0.80-0.97: CALIBRATED; > 0.97: UNDERCONFIDENT. 50% coverage reported.
* **H4 (season totals):** share of states whose observed season total lies inside the published
  cumulative 90% interval (`ensemble_median_2026_cum_cases`), graded with the H3 thresholds; a
  national row, if present, is reported in or out.
* **H5 (peak timing):** states where the ensemble median's peak week is within 3 weeks of the
  observed peak week. >= half: PEAK_TIMING_OK, else PEAK_TIMING_MISSED.
* **H6 (does validation predict reality?):** for every model with complete forecasts in >= 10
  graded states, its real-time score is the geometric mean over those states of WIS(model) /
  WIS(climatology); its validation score is its mean normalised WIS in `metrics_wis_norm`. Spearman
  rho between the two, one-sided permutation p (20,000 fixed-seed shuffles), >= 6 models needed.
  rho > 0 and p < 0.05: VALIDATION_PREDICTS_REAL; rho > 0: WEAK_POSITIVE; else
  VALIDATION_DOES_NOT_PREDICT.

## Controls (all must pass, or the outcome is UNGRADABLE and nothing is graded)

* C1: in every graded state, >= 98% of municipalities returned data.
* C2: the national sum of probable cases over EW01-EW52 2024 lies between 5.5 and 7.8 million
  (the Ministry of Health reported about 6.5 million probable cases in 2024).
* C3: every forecast week matches an InfoDengue week start date.
* The scoring code passes its offline tests (`test_dengue_grade.py`, hand-computed WIS values).

## Our own expectations (for the record, not part of the grading)

H1 BEATS_CLIMATOLOGY (the 2024 mega-season makes climatology wide); H3 OVERCONFIDENT (forecast
hubs usually under-cover at long horizons); H5 PEAK_TIMING_OK; H6 WEAK_POSITIVE.

## Credit

The forecasts, ensemble and validation scores are the work of the IMDC 2025 teams and organisers
(Infodengue, Mosqlimate, Harmonize, IDExtremes). The method follows "Leveraging probabilistic
forecasts for dengue preparedness and control: the 2024 Dengue Forecasting Sprint in Brazil"
(medRxiv 2025.05.12.25327419), which said the next season's forecasts would be scored the same way
once data became available. This study is an independent, pre-registered version of that scoring
for the 2025-26 season, not a replacement for the organisers' own.
