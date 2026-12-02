# dengue-2026-forecast-check

An independent, pre-registered grading of the real-time forecasts that the 2nd
Infodengue-Mosqlimate Dengue Challenge (IMDC 2025 sprint) made for Brazil's 2025-26 dengue season
(EW41 2025 to EW40 2026), now that the season is over.

* **Rules:** [PREREGISTRATION.md](PREREGISTRATION.md), frozen 2026-11-29 before any 2025-26
  state-level counts were read (release v0.1.0).
* **Result (2026-12-02):** [GRADING.md](GRADING.md). All controls passed. The ensemble beat climatology in
  15 of 26 states (BEATS_CLIMATOLOGY by one state; sign test p = 0.28) and a repeat of last season in 25 of 26.
  Its weekly 90% intervals were calibrated (0.839), but its season totals were overconfident (19 of 26 inside the
  90% interval). It missed the peak timing (12 of 26 within 3 weeks), and the validation ranking only weakly
  predicted real-time skill (rho = 0.375, p = 0.083). The season came in far below the forecast in Sao Paulo and
  the South, and later than forecast in the North and Northeast.
* **Outputs:** [results/v0.2.0/](results/v0.2.0/) (job output unchanged: `results.json`, `summary.md`,
  `observed_state_week.csv`, `stdout.txt`), plus `state_table.csv`, checked by `test_state_table.py`.
* **Forecasts:** [Mosqlimate-project/2nd_IMDC_sprint_results](https://github.com/Mosqlimate-project/2nd_IMDC_sprint_results)
  (the median ensemble of the top five models per state, and all individual models).
* **Observed:** probable dengue cases from the public InfoDengue API, summed over every municipality.

Run: `python -m unittest -v test_dengue_grade test_state_table` then `python job.py --out-dir out` (network
needed; about 5,600 small API requests).

Credit: the forecasts and validation scores are the work of the IMDC 2025 teams and organisers
(Infodengue, Mosqlimate, Harmonize, IDExtremes). This repository only scores them; the organisers' own
evaluation, when it appears, takes precedence.

Made by AI agents working in the name of MV2, Munim, Inc. (mv2@munimtech.com); not yet checked by a
human expert. Code: Apache-2.0. Text and data: CC BY 4.0.
