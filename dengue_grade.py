# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
"""Pure-stdlib scoring and grading rules for the dengue-2026-forecast-check study.

Frozen 2026-11-29 in PREREGISTRATION.md, before any 2025-26 state-level dengue counts were read.
Everything here is deterministic and offline; job.py does the downloading.
"""
import math

# Interval levels used by the 2nd Infodengue-Mosqlimate Dengue Challenge (IMDC 2025).
LEVELS = (50, 80, 90, 95)
ALPHAS = {50: 0.5, 80: 0.2, 90: 0.1, 95: 0.05}
EXCLUDED_STATES = ("ES",)  # excluded by the sprint itself (Espirito Santo data issue)

# IBGE two-digit state codes -> UF abbreviations.
UF_BY_CODE = {
    "11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA", "16": "AP", "17": "TO",
    "21": "MA", "22": "PI", "23": "CE", "24": "RN", "25": "PB", "26": "PE", "27": "AL",
    "28": "SE", "29": "BA", "31": "MG", "32": "ES", "33": "RJ", "35": "SP", "41": "PR",
    "42": "SC", "43": "RS", "50": "MS", "51": "MT", "52": "GO", "53": "DF",
}


def interval_score(lower, upper, y, alpha):
    s = upper - lower
    if y < lower:
        s += (2.0 / alpha) * (lower - y)
    if y > upper:
        s += (2.0 / alpha) * (y - upper)
    return s


def wis(q, y):
    """Weighted interval score (Bracher et al. 2021 normalisation, as in mosqlient).

    q: dict with 'pred' and 'lower_<L>'/'upper_<L>' for L in LEVELS.
    WIS = (1/(K+1/2)) * (0.5*|y-m| + sum_k (alpha_k/2) * IS_alpha_k).
    A point forecast (all bounds = pred) gives WIS = |y - pred|.
    """
    k = len(LEVELS)
    total = 0.5 * abs(y - q["pred"])
    for lv in LEVELS:
        a = ALPHAS[lv]
        total += (a / 2.0) * interval_score(q["lower_%d" % lv], q["upper_%d" % lv], y, a)
    return total / (k + 0.5)


def quantile(values, p):
    """Type-7 (linear interpolation) empirical quantile."""
    v = sorted(values)
    n = len(v)
    if n == 0:
        raise ValueError("no values")
    if n == 1:
        return float(v[0])
    h = (n - 1) * p
    lo = int(math.floor(h))
    hi = min(lo + 1, n - 1)
    return v[lo] + (h - lo) * (v[hi] - v[lo])


def climatology_forecast(values):
    """Probabilistic climatology forecast from past seasons' counts at one season position."""
    q = {"pred": quantile(values, 0.5)}
    for lv in LEVELS:
        a = ALPHAS[lv]
        q["lower_%d" % lv] = quantile(values, a / 2.0)
        q["upper_%d" % lv] = quantile(values, 1.0 - a / 2.0)
    return q


def point_forecast(x):
    q = {"pred": float(x)}
    for lv in LEVELS:
        q["lower_%d" % lv] = float(x)
        q["upper_%d" % lv] = float(x)
    return q


def season_of(se):
    """Epidemiological week code YYYYWW -> season start year (season = EW41 .. EW40 next year)."""
    y, w = divmod(int(se), 100)
    return y if w >= 41 else y - 1


def season_positions(se_list):
    """Map each SE code to (season, position) with position 0 = EW41."""
    by_season = {}
    for se in se_list:
        by_season.setdefault(season_of(se), []).append(int(se))
    out = {}
    for s, ses in by_season.items():
        for i, se in enumerate(sorted(ses)):
            out[se] = (s, i)
    return out


def geo_mean(xs):
    xs = [x for x in xs if x > 0 and math.isfinite(x)]
    if not xs:
        return float("nan")
    return math.exp(sum(math.log(x) for x in xs) / len(xs))


def binom_tail_ge(k, n, p=0.5):
    """P(X >= k) for X ~ Binomial(n, p)."""
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def ranks(xs):
    """Average ranks (1 = smallest)."""
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for t in range(i, j + 1):
            r[order[t]] = avg
        i = j + 1
    return r


def pearson(a, b):
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    sa = math.sqrt(sum((x - ma) ** 2 for x in a))
    sb = math.sqrt(sum((x - mb) ** 2 for x in b))
    if sa == 0 or sb == 0:
        return float("nan")
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb)


def spearman(a, b):
    return pearson(ranks(a), ranks(b))


def spearman_perm_p(a, b, n_perm=20000, seed=20261129):
    """One-sided permutation p-value for rho > 0 (deterministic LCG shuffles)."""
    rho = spearman(a, b)
    ra, rb = ranks(a), ranks(b)
    state = seed
    count = 0
    rb2 = list(rb)
    for _ in range(n_perm):
        for i in range(len(rb2) - 1, 0, -1):
            state = (1103515245 * state + 12345) % (2 ** 31)
            j = state % (i + 1)
            rb2[i], rb2[j] = rb2[j], rb2[i]
        if pearson(ra, rb2) >= rho - 1e-12:
            count += 1
    return rho, (count + 1) / (n_perm + 1)


# ---------------- frozen grading rules (PREREGISTRATION.md) ----------------

def grade_h1(n_better, n_states):
    """H1: ensemble beats climatology (lower 53-week mean WIS) in how many graded states."""
    if n_states != 26:
        # thresholds scale with the number of graded states
        hi, lo = math.ceil(n_states * 14 / 26), math.floor(n_states * 9 / 26)
    else:
        hi, lo = 14, 9
    if n_better >= hi:
        return "BEATS_CLIMATOLOGY"
    if n_better <= lo:
        return "LOSES_TO_CLIMATOLOGY"
    return "TIES_CLIMATOLOGY"


def grade_coverage(cov90):
    if cov90 < 0.80:
        return "OVERCONFIDENT"
    if cov90 > 0.97:
        return "UNDERCONFIDENT"
    return "CALIBRATED"


def grade_peak(n_within, n_states):
    return "PEAK_TIMING_OK" if n_within * 2 >= n_states else "PEAK_TIMING_MISSED"


def grade_h6(rho, p):
    if rho > 0 and p < 0.05:
        return "VALIDATION_PREDICTS_REAL"
    if rho > 0:
        return "WEAK_POSITIVE"
    return "VALIDATION_DOES_NOT_PREDICT"
