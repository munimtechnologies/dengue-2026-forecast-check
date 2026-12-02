"""Checks that results/v0.2.0/state_table.csv matches results/v0.2.0/results.json and re-derives the grades.

MV2, Munim, Inc. (mv2@munimtech.com). Apache-2.0. Made with AI agents working in MV2's name.
Standard library only, no network: python -m unittest -v test_state_table
"""
import csv
import json
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results", "v0.2.0", "results.json")
TABLE = os.path.join(HERE, "results", "v0.2.0", "state_table.csv")


def load():
    with open(RES, encoding="utf-8") as f:
        res = json.load(f)
    with open(TABLE, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    return res, rows


class StateTableTests(unittest.TestCase):
    def setUp(self):
        self.res, self.rows = load()
        self.per = self.res["primary"]["per_state"]
        self.h4 = {r["state"]: r for r in self.res["H4_totals"]["rows"]}

    def test_same_states(self):
        self.assertEqual(sorted(r["state"] for r in self.rows), sorted(self.per))
        self.assertEqual(len(self.rows), 26)

    def test_values_match_results(self):
        for r in self.rows:
            s = self.per[r["state"]]
            self.assertAlmostEqual(float(r["observed_total"]), s["observed_total"], delta=0.51, msg=r["state"])
            self.assertAlmostEqual(float(r["forecast_median_total"]), s["forecast_median_total"], delta=0.51,
                                   msg=r["state"])
            rel = s["wis_ensemble"] / s["wis_climatology"]
            self.assertAlmostEqual(float(r["rel_wis_vs_climatology"]), rel, delta=0.0051, msg=r["state"])
            self.assertEqual(int(r["season_total_inside_90"]), int(bool(self.h4[r["state"]]["inside"])),
                             msg=r["state"])
            self.assertEqual(int(r["peak_week_forecast"]), s["peak_week_forecast"], msg=r["state"])
            self.assertEqual(int(r["peak_week_observed"]), s["peak_week_observed"], msg=r["state"])

    def test_regrade_h1_h4_h5(self):
        p = self.res["primary"]
        n_beat = sum(1 for s in self.per.values() if s["wis_ensemble"] < s["wis_climatology"])
        self.assertEqual(n_beat, p["H1_n_beats_climatology"])
        self.assertEqual(n_beat, 15)
        self.assertEqual("BEATS_CLIMATOLOGY" if n_beat >= 14 else "OTHER", self.res["grades"]["H1"])
        n_last = sum(1 for s in self.per.values() if s["wis_ensemble"] < s["wis_last_season"])
        self.assertEqual(n_last, 25)
        n_in = sum(1 for r in self.rows if r["season_total_inside_90"] == "1")
        self.assertEqual(n_in, self.res["H4_totals"]["n_inside"])
        self.assertEqual("OVERCONFIDENT" if n_in / 26.0 < 0.80 else "OTHER", self.res["grades"]["H4"])
        n_peak = sum(1 for s in self.per.values() if abs(s["peak_week_forecast"] - s["peak_week_observed"]) <= 3)
        self.assertEqual(n_peak, p["H5_n_peak_within_3wk"])
        self.assertEqual("PEAK_TIMING_MISSED" if n_peak < 13 else "PEAK_TIMING_OK", self.res["grades"]["H5"])

    def test_h3_grade(self):
        c = self.res["primary"]["H3_cov90"]
        self.assertTrue(0.80 <= c <= 0.97)
        self.assertEqual(self.res["grades"]["H3"], "CALIBRATED")

    def test_post_hoc_late_peaks(self):
        off = [r for r in self.rows if abs(int(r["peak_week_forecast"]) - int(r["peak_week_observed"])) > 3]
        late = sorted(r["state"] for r in off if int(r["peak_week_observed"]) > int(r["peak_week_forecast"]))
        self.assertEqual(len(off), 14)
        self.assertEqual(late, ["AL", "AP", "BA", "CE", "PB", "PI", "RN", "RO", "RR", "SE"])

    def test_below_and_above_interval(self):
        below = sorted(s for s, r in self.h4.items() if r["observed"] < r["lower_90"])
        above = sorted(s for s, r in self.h4.items() if r["observed"] > r["upper_90"])
        self.assertEqual(below, ["AM", "MS", "RS", "SC", "SP"])
        self.assertEqual(above, ["MA", "PI"])


if __name__ == "__main__":
    unittest.main()
