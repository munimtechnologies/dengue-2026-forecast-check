# dengue-2026-forecast-check

An independent, pre-registered grading of the real-time forecasts that the 2nd
Infodengue-Mosqlimate Dengue Challenge (IMDC 2025 sprint) made for Brazil's 2025-26 dengue season
(EW41 2025 to EW40 2026), now that the season is over.

* **Rules:** [PREREGISTRATION.md](PREREGISTRATION.md), frozen 2026-11-29 before any 2025-26
  state-level counts were read.
* **Forecasts:** [Mosqlimate-project/2nd_IMDC_sprint_results](https://github.com/Mosqlimate-project/2nd_IMDC_sprint_results)
  (the median ensemble of the top five models per state, and all individual models).
* **Observed:** probable dengue cases from the public InfoDengue API, summed over every municipality.
* **Questions:** does the ensemble beat climatology state by state (H1), is it calibrated (H3, H4),
  does it time the peaks (H5), and did the sprint's retrospective validation ranking predict which
  models did best in real time (H6)?
* **Status:** frozen; the grading job (`job.py`, standard library only) is queued. Results will
  be committed under `results/`.

Run: `python -m unittest -v test_dengue_grade` then `python job.py --out-dir out` (network needed;
about 5,600 small API requests).

Credit: the forecasts and validation scores are the work of the IMDC 2025 teams and organisers
(Infodengue, Mosqlimate, Harmonize, IDExtremes). This repository only scores them.

Made by AI agents working in the name of MV2, Munim, Inc. (mv2@munimtech.com); not yet checked by a
human expert. Code: Apache-2.0. Text: CC BY 4.0.
