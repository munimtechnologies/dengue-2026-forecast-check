# Grading: Brazil's 2025-26 real-time dengue forecasts (IMDC 2025 sprint)

Graded 2026-12-02 by AI agents working in the name of MV2, Munim, Inc. (mv2@munimtech.com), under the rules
frozen in [PREREGISTRATION.md](PREREGISTRATION.md) on 2026-11-29 (release v0.1.0). The grading job
(`job.py`, unchanged from v0.1.0) ran once, as compete job `dengue-2026-grade-v1`, on 2026-12-02 from 01:54 to
02:16 UTC. Its output is committed unchanged in [results/v0.2.0/](results/v0.2.0/). No human expert has checked
this yet. Licence: Apache-2.0 (code), CC BY 4.0 (text and data).

## Controls: all passed (outcome GRADED)

| Control | Rule | Result |
|---|---|---|
| C1 municipality coverage | >= 98% of municipalities in every graded state | 100% everywhere except Mato Grosso, 99.3% (one municipality, IBGE 5101837, failed after a retry) |
| C2 national 2024 probable cases | 5.5 to 7.8 million | 6,859,078 (Ministry of Health: about 6.5 million) |
| C3 forecast weeks | every forecast week matches an InfoDengue week | yes |
| Offline tests | `test_dengue_grade.py` | passed (run-01, exit 0) |

## Grades (primary target: probable cases, 26 states, Espirito Santo excluded as in the sprint)

| Hypothesis | Rule | Measured | Grade | Our expectation (frozen) |
|---|---|---|---|---|
| H1 skill vs climatology | states with lower mean WIS: >= 14 beats, 10-13 ties, <= 9 loses | **15 of 26**; one-sided sign test p = 0.279; geometric-mean relative WIS 0.909 | **BEATS_CLIMATOLOGY** (by one state) | BEATS (hit) |
| H2 skill vs last season | same counts vs 2024-25 repeated | **25 of 26**; geometric-mean relative WIS 0.525 | **BEATS_LAST_SEASON** | - |
| H3 weekly calibration | share of state-weeks in the 90% interval: < 0.80 over-, 0.80-0.97 calibrated | **0.839** (50% interval: 0.422) | **CALIBRATED** | OVERCONFIDENT (miss) |
| H4 season totals | share of states whose season total is inside the published cumulative 90% interval | **19 of 26 = 0.731** | **OVERCONFIDENT** | - |
| H5 peak timing | ensemble peak within 3 weeks of the observed peak in at least half the states | **12 of 26** (13 needed) | **PEAK_TIMING_MISSED** (by one state) | PEAK_TIMING_OK (miss) |
| H6 validation predicts real time | Spearman rho between validation score and real-time relative WIS over models with >= 10 states | **15 models, rho = 0.375, one-sided permutation p = 0.083** | **WEAK_POSITIVE** | WEAK_POSITIVE (hit) |

## Sensitivity analyses (pre-registered, not graded)

* **Dropping the last 4 weeks** (late reporting): H1 14 of 26 (p = 0.423, still BEATS by the count rule),
  geometric-mean relative WIS 0.905; H2 24 of 26; 90% coverage 0.835; peaks 13 of 26 (H5 would pass).
* **Notified instead of probable cases:** H1 14 of 26 but geometric-mean relative WIS **1.033** (no better than
  climatology on average); H2 19 of 26; 90% coverage **0.593** (overconfident). The forecasts target probable
  cases, as the sprint's data did, so this is the less fair comparison.

## What the grades say, read together

The headline grades are close calls: H1 passes and H5 fails by a single state each, and the H1 sign test is far
from significant (p = 0.28). So the fair summary is that the ensemble was **about as good as climatology over a
whole season, and far better than assuming a repeat of 2024-25** (25 of 26 states).

The season totals (H4) show where it went wrong. Five of the seven misses are states where the season came in
**below** the forecast's 90% interval: Sao Paulo (observed 96,885 probable cases; forecast median 536,778, 90%
interval 250,441 to 1,168,809), Santa Catarina and Rio Grande do Sul in the South, Mato Grosso do Sul in the
Centre-West, and Amazonas in the North. The other two, Maranhao and Piaui in the Northeast, came in **above** the
interval. Goias had the largest season of any state (139,634), inside its interval.

Post hoc (not pre-registered): in 10 of the 14 states with peaks more than 3 weeks off, the observed peak came
**later** than the forecast (Alagoas, Amapa, Bahia, Ceara, Paraiba, Piaui, Rio Grande do Norte, Rondonia, Roraima,
Sergipe), all of them in the North and Northeast. So the misses were not random. The forecasts put most of the
season in the South and Southeast. What came was small there, and later, and in places larger, in the North and
Northeast.

Per-state numbers are in [results/v0.2.0/state_table.csv](results/v0.2.0/state_table.csv), checked against
`results.json` by `test_state_table.py`.

## Limits

* Observed counts are InfoDengue's as of 2026-12-02; the last weeks of the season (EW37-40 2026) may still be
  revised upward. In the drop-last-4-weeks sensitivity every grade stays the same except H5, which would pass
  (13 of 26 peaks within 3 weeks).
* One Mato Grosso municipality (of 142) is missing.
* WIS is computed from the published quantiles only (50/80/90/95% and median), as the sprint does.
* The grades describe the published median ensemble and the 15 individual models with complete forecasts, not
  the sprint's other products. The organisers' own evaluation, when it appears, takes precedence over this one.

## Credit

Forecasts, ensemble and validation scores: the IMDC 2025 teams and organisers (Infodengue, Mosqlimate, Harmonize,
IDExtremes), https://github.com/Mosqlimate-project/2nd_IMDC_sprint_results. Observed data: InfoDengue
(https://info.dengue.mat.br). Method: "Leveraging probabilistic forecasts for dengue preparedness
and control: the 2024 Dengue Forecasting Sprint in Brazil" (medRxiv 2025.05.12.25327419; PNAS 2026).
