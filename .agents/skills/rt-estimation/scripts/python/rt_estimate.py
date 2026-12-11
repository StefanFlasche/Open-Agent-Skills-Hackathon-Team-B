#!/usr/bin/env python3
"""Python port of the rt-estimation skill (standard library only, Python >= 3.8).

Subcommands mirror the R scripts and write the same CSV columns:

  python3 rt_estimate.py fit-delay --input pairs.csv --primary onset_infector \
      --secondary onset_infectee --truncation-date 2026-04-28 --out si_fit.csv
  python3 rt_estimate.py fit-delay --input inc.csv --primary-lower start \
      --primary-upper end --secondary onset --truncation-date auto --out inc_fit.csv
  python3 rt_estimate.py estimate --input cases.csv --date-col date_onset \
      --report-col date_reporting [--weight-col w] [--imported-col imported] \
      --gi-fit si_fit.csv --out-dir out/

Implemented: delay fitting (lognormal, gamma, weibull, normal; daily censoring,
exposure windows, right truncation, AIC), nowcasting, weighted and imported
cases, Cori with overdispersion, Wallinga-Teunis, growth rate -> R.
Not ported (use R): growth_report, cori_infection, --gi-from-si, plots,
check_ascertainment, validate. Random numbers differ from R, so results agree
within Monte Carlo error, not exactly.
"""
import argparse
import csv
import datetime as dt
import math
import os
import random
import sys

# ----------------------------------------------------------------- maths ---
def _gser(a, x):
    s = term = 1.0 / a
    ap = a
    for _ in range(1000):
        ap += 1
        term *= x / ap
        s += term
        if abs(term) < abs(s) * 1e-14:
            break
    return s * math.exp(-x + a * math.log(x) - math.lgamma(a))


def _gcf(a, x):
    tiny = 1e-300
    b = x + 1 - a
    c = 1 / tiny
    d = 1 / b
    h = d
    for i in range(1, 1000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = tiny if abs(d) < tiny else d
        c = b + an / c
        c = tiny if abs(c) < tiny else c
        d = 1 / d
        delta = d * c
        h *= delta
        if abs(delta - 1) < 1e-14:
            break
    return 1 - math.exp(-x + a * math.log(x) - math.lgamma(a)) * h


def gammainc(a, x):
    """Regularised lower incomplete gamma P(a, x)."""
    if x <= 0:
        return 0.0
    return _gser(a, x) if x < a + 1 else _gcf(a, x)


def _gamma_fn(x):
    return math.exp(math.lgamma(x))


def _lognormal_moments(m, s):
    sl = math.sqrt(math.log(1 + s * s / (m * m)))
    return [math.log(m) - sl * sl / 2, math.log(sl)]


def _weibull_moments(m, s):
    lo, hi = 0.1, 50.0
    f = lambda k: math.sqrt(_gamma_fn(1 + 2 / k) / _gamma_fn(1 + 1 / k) ** 2 - 1) - s / m
    for _ in range(100):
        mid = (lo + hi) / 2
        if f(lo) * f(mid) <= 0:
            hi = mid
        else:
            lo = mid
    k = (lo + hi) / 2
    return [math.log(k), math.log(m / _gamma_fn(1 + 1 / k))]


DISTS = {
    "lognormal": dict(
        cdf=lambda x, p: 0.0 if x <= 0 else 0.5 * math.erfc(-(math.log(x) - p[0]) / (math.exp(p[1]) * math.sqrt(2))),
        from_moments=_lognormal_moments,
        mean=lambda p: math.exp(p[0] + math.exp(p[1]) ** 2 / 2),
        sd=lambda p: math.sqrt((math.exp(math.exp(p[1]) ** 2) - 1) * math.exp(2 * p[0] + math.exp(p[1]) ** 2))),
    "gamma": dict(
        cdf=lambda x, p: gammainc(math.exp(p[0]), x * math.exp(p[1])),
        from_moments=lambda m, s: [math.log(m * m / (s * s)), math.log(m / (s * s))],
        mean=lambda p: math.exp(p[0] - p[1]),
        sd=lambda p: math.sqrt(math.exp(p[0])) / math.exp(p[1])),
    "weibull": dict(
        cdf=lambda x, p: 0.0 if x <= 0 else 1 - math.exp(-((x / math.exp(p[1])) ** math.exp(p[0]))),
        from_moments=_weibull_moments,
        mean=lambda p: math.exp(p[1]) * _gamma_fn(1 + 1 / math.exp(p[0])),
        sd=lambda p: math.exp(p[1]) * math.sqrt(_gamma_fn(1 + 2 / math.exp(p[0])) - _gamma_fn(1 + 1 / math.exp(p[0])) ** 2)),
    "normal": dict(
        cdf=lambda x, p: 0.5 * math.erfc(-(x - p[0]) / (math.exp(p[1]) * math.sqrt(2))),
        from_moments=lambda m, s: [m, math.log(s)],
        mean=lambda p: p[0],
        sd=lambda p: math.exp(p[1])),
}
POSITIVE = ["lognormal", "gamma", "weibull"]
UG = [(i - 0.5) / 20 for i in range(1, 21)]


def pc_pmf(d, dist, p):
    cdf = DISTS[dist]["cdf"]
    return sum(cdf(d + 1 - u, p) - cdf(d - u, p) for u in UG) / len(UG)


def pc_cdf(dmax, dist, p):
    cdf = DISTS[dist]["cdf"]
    return sum(cdf(dmax + 1 - u, p) for u in UG) / len(UG)


def quant(q, dist, p):
    lo, hi = (-1000.0 if dist == "normal" else 1e-10), 1000.0
    cdf = DISTS[dist]["cdf"]
    try:
        for _ in range(200):
            mid = (lo + hi) / 2
            if cdf(mid, p) < q:
                lo = mid
            else:
                hi = mid
    except (OverflowError, ValueError, ZeroDivisionError):
        return float("nan")
    return (lo + hi) / 2


def nelder_mead(f, x0, step=0.2, iters=400, tol=1e-9):
    n = len(x0)
    pts = [list(x0)] + [[x0[j] + (step if j == i else 0) for j in range(n)] for i in range(n)]
    vals = [f(p) for p in pts]
    for _ in range(iters):
        order = sorted(range(n + 1), key=lambda i: vals[i])
        pts = [pts[i] for i in order]
        vals = [vals[i] for i in order]
        if abs(vals[-1] - vals[0]) < tol:
            break
        cen = [sum(p[j] for p in pts[:-1]) / n for j in range(n)]
        xr = [cen[j] + (cen[j] - pts[-1][j]) for j in range(n)]
        fr = f(xr)
        if fr < vals[0]:
            xe = [cen[j] + 2 * (cen[j] - pts[-1][j]) for j in range(n)]
            fe = f(xe)
            pts[-1], vals[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < vals[-2]:
            pts[-1], vals[-1] = xr, fr
        else:
            xc = [cen[j] + 0.5 * (pts[-1][j] - cen[j]) for j in range(n)]
            fc = f(xc)
            if fc < vals[-1]:
                pts[-1], vals[-1] = xc, fc
            else:
                for i in range(1, n + 1):
                    pts[i] = [pts[0][j] + 0.5 * (pts[i][j] - pts[0][j]) for j in range(n)]
                    vals[i] = f(pts[i])
    i = min(range(n + 1), key=lambda i: vals[i])
    return pts[i], vals[i]


def hessian2(f, p, h=1e-4):
    H = [[0.0, 0.0], [0.0, 0.0]]
    f0 = f(p)
    for i in range(2):
        for j in range(2):
            if i == j:
                pp = list(p); pm = list(p)
                pp[i] += h; pm[i] -= h
                H[i][i] = (f(pp) - 2 * f0 + f(pm)) / h ** 2
            elif j > i:
                a = list(p); a[i] += h; a[j] += h
                b = list(p); b[i] += h; b[j] -= h
                c = list(p); c[i] -= h; c[j] += h
                d = list(p); d[i] -= h; d[j] -= h
                H[i][j] = H[j][i] = (f(a) - f(b) - f(c) + f(d)) / (4 * h * h)
    return H


def inv2(H):
    det = H[0][0] * H[1][1] - H[0][1] * H[1][0]
    if det <= 0 or H[0][0] <= 0:
        return [[1e-4, 0.0], [0.0, 1e-4]]
    return [[H[1][1] / det, -H[0][1] / det], [-H[1][0] / det, H[0][0] / det]]


def mvn2(mu, V, rng):
    a = math.sqrt(max(V[0][0], 1e-12))
    b = V[0][1] / a
    c = math.sqrt(max(V[1][1] - b * b, 1e-12))
    z1, z2 = rng.gauss(0, 1), rng.gauss(0, 1)
    return [mu[0] + a * z1, mu[1] + b * z1 + c * z2]


def quantile(xs, q):
    xs = sorted(x for x in xs if x is not None and not math.isnan(x))
    if not xs:
        return float("nan")
    h = (len(xs) - 1) * q
    lo = math.floor(h)
    return xs[lo] + (h - lo) * (xs[min(lo + 1, len(xs) - 1)] - xs[lo])


# --------------------------------------------------------------- sampling ---
def rpois(lam, rng):
    if lam <= 0:
        return 0
    if lam < 30:
        L, k, p = math.exp(-lam), 0, 1.0
        while True:
            p *= rng.random()
            if p <= L:
                return k
            k += 1
    # PTRS (Hormann 1993)
    slam = math.sqrt(lam)
    loglam = math.log(lam)
    b = 0.931 + 2.53 * slam
    a = -0.059 + 0.02483 * b
    inv_alpha = 1.1239 + 1.1328 / (b - 3.4)
    vr = 0.9277 - 3.6224 / (b - 2)
    while True:
        U = rng.random() - 0.5
        V = rng.random()
        us = 0.5 - abs(U)
        k = math.floor((2 * a / us + b) * U + lam + 0.43)
        if us >= 0.07 and V <= vr:
            return k
        if k < 0 or (us < 0.013 and V > us):
            continue
        if (math.log(V) + math.log(inv_alpha) - math.log(a / (us * us) + b)) <= (-lam + k * loglam - math.lgamma(k + 1)):
            return k


def rnbinom(size, prob, rng):
    """Number of failures before `size` successes."""
    if size <= 0 or prob >= 1:
        return 0
    return rpois(rng.gammavariate(size, (1 - prob) / prob), rng)


def rbinom(n, p, rng):
    if n <= 0 or p <= 0:
        return 0
    if p >= 1:
        return n
    if n < 40:
        return sum(1 for _ in range(n) if rng.random() < p)
    mu = n * p
    if min(mu, n - mu) < 30:  # exact inversion
        q = 1 - p
        pr = q ** n
        u = rng.random()
        k, cum = 0, pr
        while u > cum and k < n:
            pr *= (n - k) / (k + 1) * p / q
            k += 1
            cum += pr
        return k
    return max(0, min(n, round(rng.gauss(mu, math.sqrt(mu * (1 - p))))))


def rmultinom(n, probs, rng):
    tot = sum(probs)
    out = []
    left = n
    for i, pr in enumerate(probs):
        if left == 0 or tot <= 0:
            out.append(0)
            continue
        k = left if i == len(probs) - 1 else rbinom(left, min(1.0, pr / tot), rng)
        out.append(k)
        left -= k
        tot -= pr
    return out


# ---------------------------------------------------------------- delays ---
def fit_delay(d=None, dmax=None, lower=None, upper=None, sec=None, tmax=None,
              dists=POSITIVE, rng=None):
    rng = rng or random.Random(1)
    if d is not None:
        agg = {}
        for di, mi in zip(d, dmax):
            agg[(di, mi)] = agg.get((di, mi), 0) + 1
        ud = sorted(set(k[0] for k in agg))
        um = sorted(set(k[1] for k in agg if k[1] is not None and math.isfinite(k[1])))

        def nll_for(dist):
            def nll(p):
                try:
                    pm = {x: pc_pmf(x, dist, p) for x in ud}
                    cm = {x: pc_cdf(x, dist, p) for x in um}
                    s = 0.0
                    for (di, mi), n in agg.items():
                        s += n * math.log(max(pm[di], 1e-300))
                        if mi is not None and math.isfinite(mi):
                            s -= n * math.log(max(cm[mi], 1e-300))
                    return -s
                except (OverflowError, ValueError, ZeroDivisionError):
                    return 1e10
            return nll
        m0 = sum(d) / len(d) + 0.5
        s0 = max(math.sqrt(sum((x - m0 + 0.5) ** 2 for x in d) / max(len(d) - 1, 1)), 0.5)
        n = len(d)
    else:
        K = 40
        grid = [(k - 0.5) / K for k in range(1, K + 1)]

        def nll_for(dist):
            cdf = DISTS[dist]["cdf"]

            def nll(p):
                try:
                    s = 0.0
                    for lo, up, o in zip(lower, upper, sec):
                        es = [lo + (up + 1 - lo) * g for g in grid]
                        num = sum(cdf(o + 1 - e, p) - cdf(o - e, p) for e in es) / K
                        den = sum(cdf(tmax + 1 - e, p) for e in es) / K if tmax is not None else 1.0
                        s += math.log(max(num, 1e-300)) - math.log(max(den, 1e-300))
                    return -s
                except (OverflowError, ValueError, ZeroDivisionError):
                    return 1e10
            return nll
        mids = [o - (lo + up) / 2 for lo, up, o in zip(lower, upper, sec)]
        m0 = max(sum(mids) / len(mids), 1.0)
        s0 = 1.5
        n = len(sec)
    rows = []
    for dist in dists:
        D = DISTS[dist]
        f = nll_for(dist)
        try:
            st = D["from_moments"](m0 if dist == "normal" else max(m0, 0.5), s0)
        except (ValueError, ZeroDivisionError):
            st = [0.0, 0.0]
        par, val = nelder_mead(f, st)
        par, val = nelder_mead(f, par, step=0.05)
        V = inv2(hessian2(f, par))
        draws = [mvn2(par, V, rng) for _ in range(1000)]

        def ci(fn, k=1000):
            xs = []
            for p in draws[:k]:
                try:
                    xs.append(fn(p))
                except (OverflowError, ValueError, ZeroDivisionError):
                    pass
            return quantile(xs, 0.025), quantile(xs, 0.975)
        mlo, mhi = ci(D["mean"])
        slo, shi = ci(D["sd"])
        qlo, qhi = ci(lambda p: quant(0.5, dist, p), 300)
        q9lo, q9hi = ci(lambda p: quant(0.95, dist, p), 300)
        rows.append(dict(dist=dist, n=n, AIC=2 * val + 4, converged=True,
                         mean=D["mean"](par), mean_lo=mlo, mean_hi=mhi,
                         sd=D["sd"](par), sd_lo=slo, sd_hi=shi,
                         median=quant(0.5, dist, par), median_lo=qlo, median_hi=qhi,
                         q95=quant(0.95, dist, par), q95_lo=q9lo, q95_hi=q9hi,
                         p1=par[0], p2=par[1], v11=V[0][0], v12=V[0][1], v22=V[1][1]))
    best = min(r["AIC"] for r in rows)
    for r in rows:
        r["dAIC"] = r["AIC"] - best
        r["best"] = r["dAIC"] == 0
    return rows


def from_moments_row(dist, m, s, mse=0.0, sse=0.0, rng=None):
    rng = rng or random.Random(1)
    p = DISTS[dist]["from_moments"](m, s)
    if mse == 0 and sse == 0:
        V = [[1e-12, 0], [0, 1e-12]]
    else:
        sims = []
        for _ in range(4000):
            mm, ss = rng.gauss(m, mse), rng.gauss(s, sse)
            if mm > 0 and ss > 0:
                try:
                    sims.append(DISTS[dist]["from_moments"](mm, ss))
                except (ValueError, ZeroDivisionError):
                    pass
        a = [x[0] for x in sims]; b = [x[1] for x in sims]
        ma, mb = sum(a) / len(a), sum(b) / len(b)
        cov = lambda x, y, mx, my: sum((i - mx) * (j - my) for i, j in zip(x, y)) / (len(x) - 1)
        V = [[cov(a, a, ma, ma), cov(a, b, ma, mb)], [cov(a, b, ma, mb), cov(b, b, mb, mb)]]
    return dict(dist=dist, p1=p[0], p2=p[1], v11=V[0][0], v12=V[0][1], v22=V[1][1], best=True)


def draw_params(row, rng):
    return mvn2([row["p1"], row["p2"]], [[row["v11"], row["v12"]], [row["v12"], row["v22"]]], rng)


# -------------------------------------------------------------- Rt core ---
def disc_gi(dist, p, kmax=30):
    if dist not in POSITIVE:
        fail("GI family '%s' allows negatives; derive a GI in R with --gi-from-si" % dist)
    w = [pc_pmf(k, dist, p) for k in range(1, kmax + 1)]
    s = sum(w)
    return [x / s for x in w]


def lambda_of(I, w):
    out = []
    for t in range(len(I)):
        out.append(sum(I[t - s] * w[s - 1] for s in range(1, min(t, len(w)) + 1)))
    return out


def overdispersion_phi(I, Lam, window=7):
    n = len(I)
    span = 3 * window
    pr = [None] * n
    for t in range(window - 1, n):
        sl = sum(Lam[t - window + 1:t + 1])
        if sl > 0:
            mu = sum(I[t - window + 1:t + 1]) / sl * Lam[t]
            if mu >= 1:
                pr[t] = (I[t] - mu) ** 2 / mu
    phi = []
    for t in range(n):
        xs = [x for x in pr[max(0, t - span + 1):t + 1] if x is not None]
        phi.append(1.0 if len(xs) < window else max(1.0, sum(xs) / len(xs) * len(xs) / (len(xs) - 1)))
    return phi


def rt_cori(I_loc, w, window, I_tot, phi, rng, a=1.0, b=5.0):
    Lam = lambda_of(I_tot, w)
    R = [float("nan")] * len(I_loc)
    for t in range(window - 1, len(I_loc)):
        si = sum(I_loc[t - window + 1:t + 1])
        sl = sum(Lam[t - window + 1:t + 1])
        R[t] = rng.gammavariate(a + si / phi[t], 1 / (1 / b + sl / phi[t]))
    return R


def rt_wt(I_loc, w, window, I_tot, phi, rng):
    n, k = len(I_loc), len(w)
    assigned = [0.0] * n
    for u in range(n):
        if I_loc[u] == 0 or u == 0:
            continue
        ss = list(range(1, min(u, k) + 1))
        pr = [I_tot[u - s] * w[s - 1] for s in ss]
        if sum(pr) == 0:
            continue
        for s, c in zip(ss, rmultinom(int(I_loc[u]), pr, rng)):
            assigned[u - s] += c
    cumw = []
    for t in range(n):
        rem = n - 1 - t
        cumw.append(0.0 if rem <= 0 else sum(w[:min(rem, k)]))
    R = [float("nan")] * n
    for t in range(window - 1, n):
        den = sum(I_tot[i] * cumw[i] for i in range(t - window + 1, t + 1))
        if den > 0:
            Ra = sum(assigned[t - window + 1:t + 1]) / den
            R[t] = rng.gammavariate(Ra * den / phi[t], phi[t] / den) if Ra > 0 else 0.0
    return R, cumw


def glm_qpois(x, y):
    """Quasi-Poisson log-linear fit y ~ a + b x by IRLS: returns b, se, phi."""
    n = len(y)
    a = math.log(max(sum(y) / n, 0.5))
    b = 0.0
    for _ in range(50):
        mu = [math.exp(a + b * xi) for xi in x]
        z = [a + b * xi + (yi - mi) / mi for xi, yi, mi in zip(x, y, mu)]
        sw = sum(mu); swx = sum(m * xi for m, xi in zip(mu, x))
        swxx = sum(m * xi * xi for m, xi in zip(mu, x))
        swz = sum(m * zi for m, zi in zip(mu, z)); swxz = sum(m * xi * zi for m, xi, zi in zip(mu, x, z))
        det = sw * swxx - swx * swx
        if det <= 0:
            return None
        na = (swxx * swz - swx * swxz) / det
        nb = (sw * swxz - swx * swz) / det
        done = abs(na - a) + abs(nb - b) < 1e-10
        a, b = na, nb
        if done:
            break
    mu = [math.exp(a + b * xi) for xi in x]
    phi = max(1.0, sum((yi - mi) ** 2 / mi for yi, mi in zip(y, mu)) / (n - 2))
    sw = sum(mu); swx = sum(m * xi for m, xi in zip(mu, x)); swxx = sum(m * xi * xi for m, xi in zip(mu, x))
    se = math.sqrt(phi * sw / (sw * swxx - swx * swx))
    return b, se, phi


def rt_growth(I, w, window, rng):
    n = len(I)
    R = [float("nan")] * n
    x = list(range(window))
    for t in range(window - 1, n):
        y = [round(v) for v in I[t - window + 1:t + 1]]
        if sum(y) < 12 or sum(1 for v in y if v > 0) < window / 2:
            continue
        f = glm_qpois(x, y)
        if f is None:
            continue
        r = rng.gauss(f[0], f[1])
        R[t] = 1 / sum(wi * math.exp(-r * (i + 1)) for i, wi in enumerate(w))
    return R


# ------------------------------------------------------------------- I/O ---
def fail(msg):
    print("ERROR: " + msg, file=sys.stderr)
    sys.exit(1)


def read_csv(path, what="input"):
    if not path or not os.path.exists(path):
        fail("%s file not found: %s" % (what, path))
    with open(path, newline="") as fh:
        rd = csv.DictReader(fh)
        rows = list(rd)
        cols = rd.fieldnames or []
    return rows, cols


def need_col(cols, col, what="input"):
    if col is None or col not in cols:
        fail("column '%s' not found in %s (columns: %s)" % (col, what, ", ".join(cols)))


def to_date(s, col="date"):
    s = (s or "").strip()
    if not s or s.upper() == "NA":
        return None
    try:
        return dt.date.fromisoformat(s[:10])
    except ValueError:
        fail("could not read dates in column '%s' (for example '%s'): use YYYY-MM-DD" % (col, s))


def fmt(x, nd=3):
    if isinstance(x, bool):
        return "TRUE" if x else "FALSE"
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "NA"
    if isinstance(x, float):
        return ("%." + str(nd) + "f") % x
    return str(x)


def write_rows(path, rows, cols, nd=6):
    with open(path, "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(cols)
        for r in rows:
            wr.writerow([fmt(r.get(c), nd) for c in cols])


FIT_COLS = ["dist", "n", "AIC", "converged", "mean", "mean_lo", "mean_hi", "sd", "sd_lo", "sd_hi",
            "median", "median_lo", "median_hi", "q95", "q95_lo", "q95_hi",
            "p1", "p2", "v11", "v12", "v22", "dAIC", "best"]


def read_fit(path, dist=None):
    rows, cols = read_csv(path, "fit")
    for c in ("dist", "best", "p1", "p2"):
        need_col(cols, c, "fit file (not an output of fit-delay?)")
    for r in rows:
        for k in ("p1", "p2", "v11", "v12", "v22"):
            r[k] = float(r[k])
    pick = [r for r in rows if (r["dist"] == dist if dist else r["best"].upper() == "TRUE")]
    if not pick:
        fail("distribution %s not found in %s" % (dist, path))
    return pick[0]


# ------------------------------------------------------------- commands ---
def cmd_fit_delay(a):
    rng = random.Random(a.seed)
    data, cols = read_csv(a.input)
    need_col(cols, a.secondary)
    for c in (a.primary, a.primary_lower, a.primary_upper):
        if c:
            need_col(cols, c)
    if not a.primary and not a.primary_lower:
        fail("give --primary, or --primary-lower and --primary-upper")
    sec = [to_date(r[a.secondary], a.secondary) for r in data]
    allow_neg = a.allow_negative.lower() in ("yes", "true", "1")
    dists = (a.dists or ("normal" if allow_neg else "lognormal,gamma,weibull")).split(",")
    if a.truncation_date == "none":
        T = None
    elif a.truncation_date == "auto":
        T = max(s for s in sec if s)
    else:
        T = to_date(a.truncation_date)
    since = to_date(a.since) if a.since else None
    if a.primary:
        pri = [to_date(r[a.primary], a.primary) for r in data]
        d, dm = [], []
        neg = 0
        for p, s in zip(pri, sec):
            if p is None or s is None or (since and p < since):
                continue
            x = (s - p).days
            if x < 0 and not allow_neg:
                neg += 1
                continue
            d.append(x)
            dm.append((T - p).days if T else float("inf"))
        if neg:
            print("%d negative delays dropped (use --allow-negative yes for serial intervals)" % neg, file=sys.stderr)
        if len(d) < 10:
            fail("too few records (%d) to fit a delay: need at least 10" % len(d))
        rows = fit_delay(d=d, dmax=dm, dists=dists, rng=rng)
    else:
        lo = [to_date(r[a.primary_lower], a.primary_lower) for r in data]
        up = [to_date(r[a.primary_upper], a.primary_upper) for r in data]
        L, U, S = [], [], []
        bad = 0
        for l, u, s in zip(lo, up, sec):
            if l is None or s is None:
                continue
            if l > s:
                bad += 1
                continue
            if since and l < since:
                continue
            u = s if u is None else min(u, s)
            L.append(l); U.append(u); S.append(s)
        if bad:
            print("%d records dropped: exposure window starts after the secondary event" % bad, file=sys.stderr)
        if len(L) < 10:
            fail("too few records (%d) to fit a delay: need at least 10" % len(L))
        o = min(L)
        rows = fit_delay(lower=[(x - o).days for x in L], upper=[(x - o).days for x in U],
                         sec=[(x - o).days for x in S], tmax=(T - o).days if T else None,
                         dists=dists, rng=rng)
    print("dist        n    dAIC    mean (95% CI)          sd     median  q95    best")
    for r in rows:
        print("%-9s %5d %7.2f  %6.3f (%5.3f-%5.3f)  %6.3f  %6.3f  %6.3f  %s" % (
            r["dist"], r["n"], r["dAIC"], r["mean"], r["mean_lo"], r["mean_hi"], r["sd"], r["median"], r["q95"], r["best"]))
    if a.out:
        write_rows(a.out, rows, FIT_COLS)
        print("Saved", a.out)


def cmd_estimate(a):
    rng = random.Random(a.seed)
    os.makedirs(a.out_dir, exist_ok=True)
    log = []

    def say(s):
        log.append(s)
        print(s)
    rows, cols = read_csv(a.input)
    if not rows:
        fail("no rows in %s" % a.input)
    if a.filter:
        for f in a.filter.split(";"):
            if "=" not in f:
                fail("--filter must look like col=value")
            k, v = f.split("=", 1)
            need_col(cols, k)
            rows = [r for r in rows if r.get(k) == v]
        if not rows:
            fail("no rows match --filter %s" % a.filter)
    need_col(cols, a.date_col)
    for c in (a.report_col, a.weight_col, a.imported_col):
        if c:
            need_col(cols, c)
    ev = [to_date(r.get(a.date_col), a.date_col) for r in rows]
    rp = [to_date(r.get(a.report_col), a.report_col) if a.report_col else None for r in rows]
    wt = [float(r[a.weight_col]) if a.weight_col and r.get(a.weight_col) not in (None, "", "NA") else 1.0 for r in rows]
    if any(x < 0 or x > 1 for x in wt):
        fail("weights in column '%s' must be probabilities between 0 and 1" % a.weight_col)
    imp = [str(r.get(a.imported_col, "")).lower() in ("1", "true", "t", "yes") if a.imported_col else False for r in rows]
    keep = [i for i in range(len(rows)) if ev[i] or rp[i]]
    if len(keep) < len(rows):
        say("Dropped %d rows with no usable date" % (len(rows) - len(keep)))
    ev = [ev[i] for i in keep]; rp = [rp[i] for i in keep]; wt = [wt[i] for i in keep]; imp = [imp[i] for i in keep]
    if sum(w for w, i in zip(wt, imp) if not i) < 1:
        fail("no locally acquired cases: Rt cannot be estimated from imported cases only")
    ndays = len(set(x for x in ev if x))
    if sum(wt) < 12 or ndays < 7:
        fail("too few cases to estimate Rt (%.0f expected cases on %d days; need at least 12 cases on 7 or more days)" % (sum(wt), ndays))
    T_end = to_date(a.end_date) if a.end_date else max(x for x in ev + rp if x)
    T_start = to_date(a.start_date) if a.start_date else min(x for x in ev if x)
    nd = (T_end - T_start).days + 1
    days = [T_start + dt.timedelta(i) for i in range(nd)]

    if a.gi_fit:
        gi = read_fit(a.gi_fit, a.gi_dist)
    else:
        parts = a.gi.split(":")
        try:
            vals = [float(x) for x in parts[1:]] + [0.0, 0.0]
            assert len(parts) >= 3 and parts[0] in DISTS and vals[1] > 0
        except (ValueError, AssertionError):
            fail("--gi must be DIST:MEAN:SD[:MEAN_SE:SD_SE], e.g. gamma:5:2")
        gi = from_moments_row(parts[0], vals[0], vals[1], vals[2], vals[3], rng)
    gp = [gi["p1"], gi["p2"]]
    say("Generation interval: %s, mean %.2f, SD %.2f" % (gi["dist"], DISTS[gi["dist"]]["mean"](gp), DISTS[gi["dist"]]["sd"](gp)))

    rep = None
    if a.rep_fit:
        rep = read_fit(a.rep_fit, a.rep_dist)
    elif a.report_col:
        d, dm = [], []
        for e, r in zip(ev, rp):
            if e and r and r >= e and e > T_end - dt.timedelta(a.rep_days):
                d.append((r - e).days); dm.append((T_end - e).days)
        if len(d) < 10:
            fail("fewer than 10 cases with onset and report dates in the last %d days: cannot fit the reporting delay" % a.rep_days)
        rf = fit_delay(d=d, dmax=dm, rng=rng)
        write_rows(os.path.join(a.out_dir, "reporting_delay_fit.csv"), rf, FIT_COLS)
        rep = [r for r in rf if (r["dist"] == a.rep_dist if a.rep_dist else r["best"])][0]
    if rep:
        rpar = [rep["p1"], rep["p2"]]
        say("Reporting delay: %s, mean %.2f, SD %.2f (truncation-adjusted)" % (
            rep["dist"], DISTS[rep["dist"]]["mean"](rpar), DISTS[rep["dist"]]["sd"](rpar)))
    else:
        say("No reporting delay: no nowcast.")
    methods = a.methods.split(",")
    for m in methods:
        if m in ("growth_report", "cori_infection"):
            fail("method %s is only available in the R version" % m)
        if m not in ("cori", "wt", "growth"):
            fail("unknown method %s (choose from cori, wt, growth)" % m)
    od = a.overdispersion != "none"
    rem = [(T_end - x).days for x in days]
    miss = [i for i in range(len(ev)) if ev[i] is None]
    if miss:
        say("Imputing %d missing event dates from the report date" % len(miss))

    store = {m: [] for m in methods}
    N_s, O_s, phi_s, Imp_s = [], [], [], []
    wt_comp = None
    for k in range(a.nsim):
        gpk = draw_params(gi, rng)
        rpk = draw_params(rep, rng) if rep else None
        if miss and rpk is None:
            fail("rows without an event date need --report-col so they can be imputed")
        dp = [pc_pmf(x, rep["dist"], rpk) for x in range(41)] if miss else None
        loc = [0] * nd; impd = [0] * nd
        for i in range(len(ev)):
            if rng.random() >= wt[i]:
                continue
            if ev[i] is not None:
                e = (ev[i] - T_start).days
            else:
                e = (rp[i] - T_start).days - rng.choices(range(41), weights=dp)[0]
            if 0 <= e < nd:
                if imp[i]:
                    impd[e] += 1
                else:
                    loc[e] += 1
        if rpk:
            F = [max(pc_cdf(r, rep["dist"], rpk), 1e-6) for r in rem]
            locN = [o + (rnbinom(o, f, rng) if o > 0 else 0) for o, f in zip(loc, F)]
            impN = [o + (rnbinom(o, f, rng) if o > 0 else 0) for o, f in zip(impd, F)]
        else:
            locN, impN = loc, impd
        tot = [x + y for x, y in zip(locN, impN)]
        w = disc_gi(gi["dist"], gpk)
        Lam = lambda_of(tot, w)
        phi = overdispersion_phi(locN, Lam, a.window) if od else [1.0] * nd
        N_s.append(tot); O_s.append([x + y for x, y in zip(loc, impd)]); phi_s.append(phi); Imp_s.append(impN)
        if "cori" in methods:
            store["cori"].append(rt_cori(locN, w, a.window, tot, phi, rng))
        if "wt" in methods:
            R, wt_comp = rt_wt(locN, w, a.window, tot, phi, rng)
            store["wt"].append(R)
        if "growth" in methods:
            store["growth"].append(rt_growth(tot, w, a.growth_window, rng))

    comp_rep = [pc_cdf(r, rep["dist"], rpar) if rep else 1.0 for r in rem]
    col = lambda M, t: [row[t] for row in M]
    observed = [sum(col(O_s, t)) / a.nsim for t in range(nd)]
    inc_rows = [dict(date=days[t].isoformat(), observed=observed[t],
                     nowcast_median=quantile(col(N_s, t), .5), nowcast_lo95=quantile(col(N_s, t), .025),
                     nowcast_hi95=quantile(col(N_s, t), .975), completeness=comp_rep[t],
                     overdispersion=quantile(col(phi_s, t), .5)) for t in range(nd)]
    write_rows(os.path.join(a.out_dir, "incidence.csv"), inc_rows,
               ["date", "observed", "nowcast_median", "nowcast_lo95", "nowcast_hi95", "completeness", "overdispersion"], 2)
    win_obs = [sum(observed[t - a.window + 1:t + 1]) if t >= a.window - 1 else None for t in range(nd)]
    w0 = disc_gi(gi["dist"], gp)
    comp_off = [sum(w0[s - 1] * (comp_rep[t + s] if t + s < nd else 0.0) for s in range(1, len(w0) + 1)) for t in range(nd)]
    out = []
    labels = dict(cori="Renewal (Cori), Rt by onset date", wt="Wallinga-Teunis, case Rt by infector onset",
                  growth="Growth rate of nowcast onsets")
    for m in methods:
        for t in range(nd):
            v = [x for x in col(store[m], t) if not math.isnan(x)]
            enough = win_obs[t] is not None and win_obs[t] >= 12
            comp = min(comp_rep[t], comp_off[t]) if m == "wt" else comp_rep[t]
            r = dict(date=days[t].isoformat(), method=m, completeness=comp, enough_cases=enough,
                     curvature_p=None, date_type="onset", r_stable=None)
            if enough and len(v) > a.nsim / 2:
                r.update(median=quantile(v, .5), lo50=quantile(v, .25), hi50=quantile(v, .75),
                         lo95=quantile(v, .025), hi95=quantile(v, .975),
                         p_above_1=sum(1 for x in v if x > 1) / len(v))
                r["reliable"] = comp >= a.reliable
            else:
                r["reliable"] = False
            out.append(r)
    if "cori" in methods and "growth" in methods:
        cm = {r["date"]: r.get("median") for r in out if r["method"] == "cori"}
        for r in out:
            if r["method"] != "growth":
                continue
            t = days.index(to_date(r["date"]))
            v = [cm[days[i].isoformat()] for i in range(max(0, t - a.growth_window + 1), t + 1)
                 if cm.get(days[i].isoformat()) is not None]
            st = None if len(v) < a.growth_window / 2 else (max(v) - min(v)) / (sum(v) / len(v)) <= 0.15
            r["r_stable"] = st
            r["reliable"] = r["reliable"] and bool(st)
    if "growth" in methods:
        imp_mean = [sum(col(Imp_s, t)) / a.nsim for t in range(nd)]
        nmed = [r["nowcast_median"] for r in inc_rows]
        g = a.growth_window
        share = [sum(imp_mean[max(0, t - g + 1):t + 1]) / max(sum(nmed[max(0, t - g + 1):t + 1]), 1) for t in range(nd)]
        for r in out:
            if r["method"] == "growth":
                t = days.index(to_date(r["date"]))
                if share[t] > 0.1:
                    r["reliable"] = False
        if any(x > 0.1 for x in share):
            say("Imported cases exceed 10%% of a growth window on %d days: growth-rate estimates there are not reliable." % sum(1 for x in share if x > 0.1))
    cols = ["date", "method", "median", "lo50", "hi50", "lo95", "hi95", "p_above_1", "completeness",
            "enough_cases", "reliable", "curvature_p", "date_type", "r_stable"]
    write_rows(os.path.join(a.out_dir, "rt_estimates.csv"), out, cols, 3)
    say("")
    if od:
        say("Overdispersion of daily cases (median phi over the last 4 weeks): %.2f (1 = Poisson)"
            % quantile([r["overdispersion"] for r in inc_rows[-28:]], .5))
    say("Latest reliable estimate per method (completeness >= %.2f, >= 12 cases):" % a.reliable)
    for m in methods:
        rr = [r for r in out if r["method"] == m and r["reliable"]]
        if not rr:
            say("  %-42s none" % labels[m])
            continue
        z = rr[-1]
        say("  %-42s %s  R = %.2f (95%% CrI %.2f-%.2f), P(R>1) = %.2f" % (
            labels[m], z["date"], z["median"], z["lo95"], z["hi95"], z["p_above_1"]))
    low = [days[t] for t in range(nd) if comp_rep[t] < a.reliable]
    say("Days with completeness < %.2f: %s" % (a.reliable, "%s to %s" % (low[0], T_end) if low else "none"))
    with open(os.path.join(a.out_dir, "summary.txt"), "w") as fh:
        fh.write("\n".join(log) + "\n")
    print("Outputs in", os.path.abspath(a.out_dir))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fit-delay")
    f.add_argument("--input", required=True)
    f.add_argument("--primary"); f.add_argument("--primary-lower"); f.add_argument("--primary-upper")
    f.add_argument("--secondary", required=True)
    f.add_argument("--truncation-date", default="auto")
    f.add_argument("--since"); f.add_argument("--dists"); f.add_argument("--allow-negative", default="no")
    f.add_argument("--out"); f.add_argument("--seed", type=int, default=1)
    e = sub.add_parser("estimate")
    e.add_argument("--input", required=True)
    e.add_argument("--date-col", default="date_onset"); e.add_argument("--report-col")
    e.add_argument("--weight-col"); e.add_argument("--imported-col"); e.add_argument("--filter")
    e.add_argument("--gi-fit"); e.add_argument("--gi-dist"); e.add_argument("--gi")
    e.add_argument("--rep-fit"); e.add_argument("--rep-dist"); e.add_argument("--rep-days", type=int, default=28)
    e.add_argument("--methods", default="cori,wt,growth")
    e.add_argument("--window", type=int, default=7); e.add_argument("--growth-window", type=int, default=14)
    e.add_argument("--nsim", type=int, default=500); e.add_argument("--overdispersion", default="auto")
    e.add_argument("--reliable", type=float, default=0.8)
    e.add_argument("--end-date"); e.add_argument("--start-date")
    e.add_argument("--seed", type=int, default=1); e.add_argument("--out-dir", default="rt_output")
    a = ap.parse_args()
    if a.cmd == "fit-delay":
        cmd_fit_delay(a)
    else:
        if not a.gi_fit and not a.gi:
            fail("no generation interval: give --gi-fit or --gi DIST:MEAN:SD")
        cmd_estimate(a)


if __name__ == "__main__":
    main()
