# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
"""Offline tests of the frozen scoring and grading rules (no network)."""
import unittest

import dengue_grade as G


def q_example():
    return {"pred": 10.0, "lower_50": 8.0, "upper_50": 12.0, "lower_80": 6.0, "upper_80": 14.0,
            "lower_90": 5.0, "upper_90": 15.0, "lower_95": 4.0, "upper_95": 16.0}


class TestWIS(unittest.TestCase):
    def test_hand_values(self):
        # y inside every interval: (0.25*4 + 0.1*8 + 0.05*10 + 0.025*12) / 4.5
        self.assertAlmostEqual(G.wis(q_example(), 10.0), 2.6 / 4.5, places=12)
        # y = 20 above every interval: (5 + 9 + 6.8 + 5.5 + 4.3) / 4.5 = 6.8
        self.assertAlmostEqual(G.wis(q_example(), 20.0), 6.8, places=12)

    def test_point_forecast_is_absolute_error(self):
        for y in (0.0, 3.0, 17.5, 1000.0):
            self.assertAlmostEqual(G.wis(G.point_forecast(7.0), y), abs(y - 7.0), places=9)

    def test_below(self):
        # y = 0: |y-m| = 10 -> 5; IS50 = 4 + 4*8 = 36; IS80 = 8 + 10*6 = 68; IS90 = 10 + 20*5 = 110; IS95 = 12 + 40*4 = 172
        exp = (5 + 0.25 * 36 + 0.1 * 68 + 0.05 * 110 + 0.025 * 172) / 4.5
        self.assertAlmostEqual(G.wis(q_example(), 0.0), exp, places=12)


class TestClimatology(unittest.TestCase):
    def test_quantile_type7(self):
        v = [1, 2, 3, 4, 5, 6, 7]
        self.assertEqual(G.quantile(v, 0.5), 4)
        self.assertAlmostEqual(G.quantile(v, 0.25), 2.5)
        self.assertAlmostEqual(G.quantile(v, 0.025), 1.15)
        self.assertEqual(G.quantile([5], 0.9), 5.0)

    def test_forecast_monotone(self):
        q = G.climatology_forecast([10, 50, 20, 400, 30, 15, 80])
        seq = [q["lower_95"], q["lower_90"], q["lower_80"], q["lower_50"], q["pred"],
               q["upper_50"], q["upper_80"], q["upper_90"], q["upper_95"]]
        self.assertEqual(seq, sorted(seq))
        self.assertEqual(q["pred"], 30)


class TestSeasons(unittest.TestCase):
    def test_season_of(self):
        self.assertEqual(G.season_of(202541), 2025)
        self.assertEqual(G.season_of(202640), 2025)
        self.assertEqual(G.season_of(202552), 2025)
        self.assertEqual(G.season_of(202601), 2025)
        self.assertEqual(G.season_of(202540), 2024)

    def test_positions(self):
        ses = [202441, 202452, 202501, 202540, 202541, 202553, 202601, 202640]
        p = G.season_positions(ses)
        self.assertEqual(p[202441], (2024, 0))
        self.assertEqual(p[202541], (2025, 0))
        self.assertEqual(p[202553], (2025, 1))
        self.assertEqual(p[202640], (2025, 3))

    def test_uf_codes(self):
        self.assertEqual(len(G.UF_BY_CODE), 27)
        self.assertEqual(G.UF_BY_CODE["33"], "RJ")
        self.assertEqual(G.UF_BY_CODE["53"], "DF")


class TestStats(unittest.TestCase):
    def test_binom(self):
        self.assertAlmostEqual(G.binom_tail_ge(0, 10), 1.0)
        self.assertAlmostEqual(G.binom_tail_ge(10, 10), 1 / 1024)
        self.assertAlmostEqual(G.binom_tail_ge(14, 26), 0.42251, places=4)

    def test_spearman(self):
        self.assertAlmostEqual(G.spearman([1, 2, 3, 4], [10, 20, 30, 40]), 1.0)
        self.assertAlmostEqual(G.spearman([1, 2, 3, 4], [4, 3, 2, 1]), -1.0)
        rho, p = G.spearman_perm_p(list(range(10)), list(range(10)), n_perm=2000)
        self.assertAlmostEqual(rho, 1.0)
        self.assertLess(p, 0.01)
        rho, p = G.spearman_perm_p(list(range(10)), list(range(10))[::-1], n_perm=2000)
        self.assertGreater(p, 0.9)

    def test_geo_mean(self):
        self.assertAlmostEqual(G.geo_mean([0.5, 2.0]), 1.0)
        self.assertAlmostEqual(G.geo_mean([4.0, float("nan"), 1.0]), 2.0)


class TestGrades(unittest.TestCase):
    def test_h1(self):
        self.assertEqual(G.grade_h1(14, 26), "BEATS_CLIMATOLOGY")
        self.assertEqual(G.grade_h1(13, 26), "TIES_CLIMATOLOGY")
        self.assertEqual(G.grade_h1(10, 26), "TIES_CLIMATOLOGY")
        self.assertEqual(G.grade_h1(9, 26), "LOSES_TO_CLIMATOLOGY")

    def test_coverage(self):
        self.assertEqual(G.grade_coverage(0.79), "OVERCONFIDENT")
        self.assertEqual(G.grade_coverage(0.80), "CALIBRATED")
        self.assertEqual(G.grade_coverage(0.97), "CALIBRATED")
        self.assertEqual(G.grade_coverage(0.98), "UNDERCONFIDENT")

    def test_peak_and_h6(self):
        self.assertEqual(G.grade_peak(13, 26), "PEAK_TIMING_OK")
        self.assertEqual(G.grade_peak(12, 26), "PEAK_TIMING_MISSED")
        self.assertEqual(G.grade_h6(0.6, 0.01), "VALIDATION_PREDICTS_REAL")
        self.assertEqual(G.grade_h6(0.2, 0.3), "WEAK_POSITIVE")
        self.assertEqual(G.grade_h6(-0.1, 0.6), "VALIDATION_DOES_NOT_PREDICT")


if __name__ == "__main__":
    unittest.main()
