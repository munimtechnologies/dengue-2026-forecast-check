# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
"""dengue-2026-forecast-check: grade the IMDC 2025 sprint's real-time forecasts of Brazil's
2025-26 dengue season (EW41 2025 - EW40 2026) against InfoDengue counts, under the rules frozen
in PREREGISTRATION.md (2026-11-29). Pure standard library.

usage: python job.py --out-dir /out
"""
import argparse
import concurrent.futures as cf
import csv
import gzip
import io
import json
import math
import sys
import time
import urllib.request

import dengue_grade as G

RAW = "https://raw.githubusercontent.com/Mosqlimate-project/2nd_IMDC_sprint_results/main/"
F_ENS = [RAW + "predictions/ensemble_median_2026.csv.gz"]
F_ALL = [RAW + "predictions/forecasts_2nd_sprint_update.csv.gz"]
F_CUM = [RAW + "predictions/ensemble_median_2026_cum_cases.csv.gz", RAW + "ensemble_median_2026_cum_cases.csv.gz"]
F_MET = [RAW + "results/metrics_wis_norm.csv.gz"]
IBGE = "https://servicodados.ibge.gov.br/api/v1/localidades/municipios"
ALERT = ("https://info.dengue.mat.br/api/alertcity?geocode={g}&disease=dengue&format=csv"
         "&ew_start=41&ew_end=40&ey_start=2018&ey_end=2026")
UA = {"User-Agent": "dengue-2026-forecast-check/0.1 (open research; github.com/munimtechnologies)"}
T0 = time.time()


def log(*a):
    print("[%7.1fs]" % (time.time() - T0), *a, flush=True)


def get(url, tries=4, timeout=90):
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 * (k + 1))
    raise RuntimeError("GET failed %s: %r" % (url, last))


def get_csv(urls):
    for u in urls:
        try:
            b = get(u)
            if u.endswith(".gz"):
                b = gzip.decompress(b)
            rows = list(csv.DictReader(io.StringIO(b.decode("utf-8"))))
            log("read", u, len(rows), "rows; columns", list(rows[0].keys()) if rows else [])
            return rows, u
        except Exception as e:  # noqa: BLE001
            log("failed", u, repr(e))
    return None, None


def fnum(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def qrow(r):
    q = {"pred": fnum(r.get("pred"))}
    for lv in G.LEVELS:
        q["lower_%d" % lv] = fnum(r.get("lower_%d" % lv))
        q["upper_%d" % lv] = fnum(r.get("upper_%d" % lv))
    if any(v is None for v in q.values()):
        return None
    return q


def fetch_city(geo):
    txt = get(ALERT.format(g=geo)).decode("utf-8", "replace")
    rows = list(csv.DictReader(io.StringIO(txt)))
    out = []
    for r in rows:
        se = r.get("SE")
        d = (r.get("data_iniSE") or "")[:10]
        c = fnum(r.get("casos"))
        p = fnum(r.get("casprov"))
        if se and c is not None:
            out.append((int(float(se)), d, c, p))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="out")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--max-cities", type=int, default=0, help="debug only")
    a = ap.parse_args()
    import os
    os.makedirs(a.out_dir, exist_ok=True)
    res = {"study": "dengue-2026-forecast-check", "prereg": "PREREGISTRATION.md (2026-11-29)",
           "controls": {}, "grades": {}, "notes": []}

    # ---- 1. forecasts (frozen since Oct 2025) ----
    ens, _ = get_csv(F_ENS)
    allf, _ = get_csv(F_ALL)
    cum, cum_url = get_csv(F_CUM)
    met, _ = get_csv(F_MET)
    if not ens:
        res["outcome"] = "UNGRADABLE_NO_FORECASTS"
        json.dump(res, open(os.path.join(a.out_dir, "results.json"), "w"), indent=1)
        log("OUTCOME", res["outcome"])
        return 0
    ensq = {}  # state -> date -> q
    for r in ens:
        q = qrow(r)
        if q:
            ensq.setdefault(r["state"], {})[r["date"][:10]] = q
    target_dates = sorted({d for st in ensq.values() for d in st})
    log("ensemble states", len(ensq), "target weeks", len(target_dates), target_dates[:1], target_dates[-1:])
    res["n_target_weeks"] = len(target_dates)

    # ---- 2. observed counts: every municipality, summed by state ----
    munis = json.loads(get(IBGE).decode("utf-8"))
    geos = sorted(str(m["id"]) for m in munis)
    if a.max_cities:
        geos = geos[: a.max_cities]
    log("municipalities", len(geos))
    agg_c, agg_p = {}, {}  # (uf, se) -> sum
    se_date = {}
    n_ok, n_tot, failed = {}, {}, []

    def add_rows(uf, rows):
        n_ok[uf] = n_ok.get(uf, 0) + 1
        for se, d, c, p in rows:
            agg_c[(uf, se)] = agg_c.get((uf, se), 0.0) + c
            if p is not None:
                agg_p[(uf, se)] = agg_p.get((uf, se), 0.0) + p
            if d:
                se_date[se] = d

    with cf.ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = {ex.submit(fetch_city, g): g for g in geos}
        done = 0
        for f in cf.as_completed(futs):
            g = futs[f]
            uf = G.UF_BY_CODE.get(g[:2], "??")
            n_tot[uf] = n_tot.get(uf, 0) + 1
            try:
                rows = f.result()
            except Exception:  # noqa: BLE001
                rows = None
            if rows:
                add_rows(uf, rows)
            else:
                failed.append(g)
            done += 1
            if done % 500 == 0:
                log("cities fetched", done, "failed", len(failed))
    # one slow sequential retry of anything that failed or came back empty
    still = []
    for g in failed:
        time.sleep(1.0)
        try:
            rows = fetch_city(g)
        except Exception:  # noqa: BLE001
            rows = None
        if rows:
            add_rows(G.UF_BY_CODE.get(g[:2], "??"), rows)
        else:
            still.append(g)
    log("retry: recovered", len(failed) - len(still), "still failed", len(still))
    failed = still
    with open(os.path.join(a.out_dir, "observed_state_week.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["state", "SE", "data_iniSE", "casos", "casprov"])
        for (uf, se) in sorted(agg_c):
            w.writerow([uf, se, se_date.get(se, ""), int(agg_c[(uf, se)]), int(agg_p.get((uf, se), 0))])

    # ---- 3. controls ----
    cov = {uf: n_ok.get(uf, 0) / n_tot[uf] for uf in n_tot}
    c1 = all(v >= 0.98 for uf, v in cov.items() if uf not in G.EXCLUDED_STATES)
    # The sprint's target is PROBABLE cases (reported minus discarded) = InfoDengue 'casprov'.
    # Brazil's Ministry of Health reported about 6.5-6.6 million probable cases in 2024.
    nat2024_p = sum(v for (uf, se), v in agg_p.items() if 202401 <= se <= 202453)
    nat2024_c = sum(v for (uf, se), v in agg_c.items() if 202401 <= se <= 202453)
    c2 = 5.5e6 <= nat2024_p <= 7.8e6
    date_se = {d: se for se, d in se_date.items()}
    c3 = all(d in date_se for d in target_dates)
    res["controls"] = {"C1_municipality_coverage_ok": c1, "coverage_by_state": cov, "failed_geocodes": failed[:50],
                       "n_failed": len(failed), "C2_national_2024_casprov": nat2024_p,
                       "national_2024_casos_notified": nat2024_c, "C2_ok": c2,
                       "C3_target_weeks_matched": c3}
    log("controls C1", c1, "C2", c2, nat2024_p, "(notified %d)" % nat2024_c, "C3", c3)
    if not (c1 and c2 and c3):
        res["outcome"] = "UNGRADABLE_CONTROLS_FAILED"
        json.dump(res, open(os.path.join(a.out_dir, "results.json"), "w"), indent=1)
        log("OUTCOME", res["outcome"])
        return 0

    pos = G.season_positions(sorted({se for (_, se) in agg_c}))
    rev = {v: k for k, v in pos.items()}
    tpos = [pos[date_se[d]][1] for d in target_dates]
    states = sorted(s for s in ensq if s not in G.EXCLUDED_STATES and s in n_tot)

    def obs(agg, uf, d):
        return agg.get((uf, date_se[d]), 0.0)

    def past(agg, uf, season, p):
        se = rev.get((season, p))
        if se is None:
            return None
        return agg.get((uf, se), 0.0)

    def evaluate(agg, drop_last=0):
        dates = target_dates[: len(target_dates) - drop_last] if drop_last else target_dates
        per = {}
        for uf in states:
            ys = [obs(agg, uf, d) for d in dates]
            e_w, c_w, l_w, cov50, cov90 = [], [], [], 0, 0
            for d, y, p in zip(dates, ys, tpos):
                q = ensq[uf].get(d)
                hist = [past(agg, uf, s, p) for s in range(2018, 2025)]
                hist = [h for h in hist if h is not None]
                last = past(agg, uf, 2024, p)
                if last is None:
                    last = past(agg, uf, 2024, p - 1)
                if q is None or len(hist) < 5 or last is None:
                    continue
                e_w.append(G.wis(q, y))
                c_w.append(G.wis(G.climatology_forecast(hist), y))
                l_w.append(G.wis(G.point_forecast(last), y))
                cov50 += q["lower_50"] <= y <= q["upper_50"]
                cov90 += q["lower_90"] <= y <= q["upper_90"]
            n = len(e_w)
            if n == 0:
                continue
            preds = [ensq[uf][d]["pred"] for d in dates if d in ensq[uf]]
            pk_f = max(range(len(preds)), key=lambda i: preds[i])
            pk_o = max(range(len(ys)), key=lambda i: ys[i])
            per[uf] = {"n_weeks": n, "wis_ensemble": sum(e_w) / n, "wis_climatology": sum(c_w) / n,
                       "wis_last_season": sum(l_w) / n, "cov50": cov50 / n, "cov90": cov90 / n,
                       "peak_week_forecast": pk_f, "peak_week_observed": pk_o,
                       "observed_total": sum(ys), "forecast_median_total": sum(preds)}
        nb = sum(1 for v in per.values() if v["wis_ensemble"] < v["wis_climatology"])
        nl = sum(1 for v in per.values() if v["wis_ensemble"] < v["wis_last_season"])
        nw = sum(v["n_weeks"] for v in per.values())
        c90 = sum(v["cov90"] * v["n_weeks"] for v in per.values()) / nw if nw else float("nan")
        c50 = sum(v["cov50"] * v["n_weeks"] for v in per.values()) / nw if nw else float("nan")
        npk = sum(1 for v in per.values() if abs(v["peak_week_forecast"] - v["peak_week_observed"]) <= 3)
        return {"per_state": per, "n_states": len(per), "H1_n_beats_climatology": nb,
                "H1_sign_test_p": G.binom_tail_ge(nb, len(per)),
                "H1_geo_mean_rel_wis_vs_clim": G.geo_mean([v["wis_ensemble"] / max(v["wis_climatology"], 1e-9) for v in per.values()]),
                "H2_n_beats_last_season": nl,
                "H2_geo_mean_rel_wis_vs_last": G.geo_mean([v["wis_ensemble"] / max(v["wis_last_season"], 1e-9) for v in per.values()]),
                "H3_cov90": c90, "H3_cov50": c50, "H5_n_peak_within_3wk": npk}

    main_ev = evaluate(agg_p)  # primary target: probable cases (casprov)
    res["primary_target"] = "casprov (probable cases), summed over municipalities"
    res["primary"] = main_ev
    ns = main_ev["n_states"]
    res["grades"]["H1"] = G.grade_h1(main_ev["H1_n_beats_climatology"], ns)
    res["grades"]["H2"] = G.grade_h1(main_ev["H2_n_beats_last_season"], ns).replace("CLIMATOLOGY", "LAST_SEASON")
    res["grades"]["H3"] = G.grade_coverage(main_ev["H3_cov90"])
    res["grades"]["H5"] = G.grade_peak(main_ev["H5_n_peak_within_3wk"], ns)
    res["sensitivity_drop_last_4_weeks"] = {k: v for k, v in evaluate(agg_p, 4).items() if k != "per_state"}
    res["sensitivity_notified_casos"] = {k: v for k, v in evaluate(agg_c).items() if k != "per_state"}

    # ---- H4: season totals vs the published cumulative 90% intervals ----
    if cum:
        inside, n4, rows4 = 0, 0, []
        for r in cum:
            st = r.get("state")
            lo, md, hi = fnum(r.get("lower_90")), fnum(r.get("pred")), fnum(r.get("upper_90"))
            if lo is None or hi is None:
                continue
            if st in states:
                y = main_ev["per_state"].get(st, {}).get("observed_total")
            elif st in ("BR", "Brasil", "Brazil", "total"):
                y = sum(obs(agg_p, uf, d) for uf in n_tot for d in target_dates)
            else:
                continue
            if y is None:
                continue
            ok = lo <= y <= hi
            rows4.append({"state": st, "lower_90": lo, "pred": md, "upper_90": hi, "observed": y, "inside": ok})
            if st in states:
                n4 += 1
                inside += ok
        res["H4_totals"] = {"source": cum_url, "rows": rows4, "n_states": n4, "n_inside": inside,
                            "coverage": inside / n4 if n4 else None}
        if n4:
            res["grades"]["H4"] = G.grade_coverage(inside / n4)

    # ---- H6: does the sprint's validation ranking predict real-time skill? ----
    if allf and met:
        mq = {}
        for r in allf:
            q = qrow(r)
            if q:
                mq.setdefault(str(r["model_id"]).split(".")[0], {}).setdefault(r["state"], {})[r["date"][:10]] = q
        real = {}
        for mid, bys in mq.items():
            rel = []
            for uf in states:
                f = bys.get(uf, {})
                if not all(d in f for d in target_dates):
                    continue
                mw = sum(G.wis(f[d], obs(agg_p, uf, d)) for d in target_dates) / len(target_dates)
                rel.append(mw / max(main_ev["per_state"][uf]["wis_climatology"], 1e-9) if uf in main_ev["per_state"] else float("nan"))
            if len(rel) >= 10:
                real[mid] = {"n_states": len(rel), "geo_rel_wis_vs_clim": G.geo_mean(rel),
                             "n_beats_clim": sum(1 for x in rel if x < 1)}
        val = {}
        for r in met:
            w = fnum(r.get("WIS"))
            if w is not None:
                val.setdefault(str(r["model"]).split(".")[0], []).append(w)
        common = sorted(m for m in real if m in val)
        res["H6_models"] = {m: dict(real[m], validation_mean_norm_wis=sum(val[m]) / len(val[m])) for m in common}
        if len(common) >= 6:
            rho, p = G.spearman_perm_p([sum(val[m]) / len(val[m]) for m in common],
                                       [real[m]["geo_rel_wis_vs_clim"] for m in common])
            res["H6"] = {"n_models": len(common), "spearman_rho": rho, "perm_p_one_sided": p}
            res["grades"]["H6"] = G.grade_h6(rho, p)
        else:
            res["H6"] = {"n_models": len(common), "note": "fewer than 6 models graded; ungraded"}

    res["outcome"] = "GRADED"
    json.dump(res, open(os.path.join(a.out_dir, "results.json"), "w"), indent=1, default=str)
    lines = ["# dengue-2026-forecast-check results", "", "grades: " + json.dumps(res["grades"]),
             "H1 ensemble beats climatology in %d of %d states (sign p = %.4f); geo-mean relative WIS %.3f" % (
                 main_ev["H1_n_beats_climatology"], ns, main_ev["H1_sign_test_p"], main_ev["H1_geo_mean_rel_wis_vs_clim"]),
             "H2 beats last season in %d of %d; H3 cov90 %.3f cov50 %.3f; H5 peaks within 3 wk %d of %d" % (
                 main_ev["H2_n_beats_last_season"], ns, main_ev["H3_cov90"], main_ev["H3_cov50"],
                 main_ev["H5_n_peak_within_3wk"], ns)]
    open(os.path.join(a.out_dir, "summary.md"), "w").write("\n".join(lines) + "\n")
    log("OUTCOME GRADED", json.dumps(res["grades"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
