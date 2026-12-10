# Algorithms in language-neutral form

Use these to implement the skill outside R. The R reference is
`scripts/rt_lib.R`; function names match. Days are integers from the first
date; T is the extract day.

## Distributions (parameters on an unconstrained scale)

| Family | params | CDF | from mean m, SD s |
|---|---|---|---|
| lognormal | (μ, log σ) | Φ((ln x − μ)/σ) | σ² = ln(1 + s²/m²), μ = ln m − σ²/2 |
| gamma | (log k, log rate) | regularised lower incomplete gamma | k = m²/s², rate = m/s² |
| Weibull | (log k, log λ) | 1 − exp(−(x/λ)^k) | solve CV(k) = s/m, λ = m / Γ(1 + 1/k) |

CDF(x ≤ 0) = 0.

## pc_pmf / pc_cdf (daily censoring, primary uniform in its day)

```
U = [(i - 0.5)/20 for i in 1..20]
pc_pmf(d) = mean_u [F(d + 1 - u) - F(d - u)]
pc_cdf(dmax) = mean_u F(dmax + 1 - u)
```

## fit_delay

```
nll(θ) = - Σ_i [ log pc_pmf(d_i; θ) - log pc_cdf(T - primary_i; θ) ]
exposure windows: replace pc_pmf by mean over e on a 40-point grid of
[L_i, U_i + 1) of F(o_i + 1 - e) - F(o_i - e); truncation term
mean_e F(T + 1 - e).
θ̂ = argmin nll (BFGS), V = inverse Hessian, AIC = 2 nll + 4.
```

## disc_gi

```
w_s = pc_pmf(s; θ_GI) for s = 1..30, then w = w / sum(w)   (w_0 = 0)
```

## lambda_of

```
Λ_t = Σ_{s=1}^{min(t-1, 30)} I_{t-s} w_s
```

## nowcast_draw

```
F_t = pc_cdf(T - t; θ_rep)
N_t = O_t + NegBin(size = O_t, p = F_t)      (0 if O_t = 0)
```

## overdispersion_phi

```
for t ≥ τ: mu_t = (Σ_window I / Σ_window Λ) · Λ_t
pearson_t = (I_t − mu_t)² / mu_t      (only where mu_t ≥ 1)
phi_t = max(1, mean(pearson over the 3τ days ending at t) · n/(n−1))
        (1 if fewer than τ values)
```

## rt_cori

```
for t ≥ τ: shape = 1 + Σ_window I_local / phi_t
           rate  = 1/5 + Σ_window Λ(I_total) / phi_t
R_t ~ Gamma(shape, rate)
```

## rt_wallinga_teunis

```
assigned = zeros
for each day u with I_local[u] > 0:
    p_s ∝ I_total[u - s] * w_s  (s = 1..min(u-1, 30))
    counts ~ Multinomial(I_local[u], p)
    assigned[u - s] += counts
c_t = Σ_{s ≤ T - t} w_s          (0 if t = T)
n_t = Σ_window (I_total * c);  Ra = Σ_window assigned / n_t
R_t ~ Gamma(shape = Ra n_t / phi_t, rate = n_t / phi_t)
reliable if min(F_t, Σ_s w_s F_{t+s}) ≥ 0.8   (F = reporting completeness)
```

## rt_growth (and growth by report date)

```
for each window of 14 days ending at t (skip if < 12 cases):
    fit quasi-Poisson GLM log E[y] = a + r x  [+ weekday dummies for report dates]
    φ = max(1, Pearson χ² / df);  se(r) = sqrt(φ) * model se
    r* ~ Normal(r̂, se);  R_t = 1 / Σ_s w_s exp(-r* s)
reliable only if: no significant quadratic term (F test, p ≥ 0.05) and the
Cori median varies ≤ 15% (range / mean) over the same window
report-date version: dates shifted back by round(mean reporting delay)
```

## gi_from_si

```
mean_GI = mean_SI;  var_GI = max(var_SI − 2 var_inc, (0.15 mean_GI)²)
GI ~ gamma with these moments (per draw of SI and incubation parameters)
```

## deconvolve_rl (infections from onsets)

```
p_d = pc_pmf(d; θ_inc), d = 0..K (K = 99.9th percentile), normalised
P[t, j] = p_{t + K − j} for infection days j − K = 1−K..n, onset days t = 1..n
q_j = Σ_t P[t, j]            (share of day-j infections with onset by T)
x = onsets shifted back by the mean incubation (+0.1 everywhere)
repeat ≤ 50 times:
    E = P x;  x ← x / q · Pᵀ(o / E)
    stop if mean((E − o)² / max(E, 1)) < 1
completeness_j = Σ_d p_d F_{j + d};  reliable if ≥ 0.9
then rt_cori on x
```

## Python port (`scripts/python/rt_estimate.py`)

Standard library only (Python ≥ 3.8; no numpy needed). Same options and CSV
columns as the R scripts. Tested against R on the scenario data: delay fits
agree to 3 decimals; Rt medians differ by 0.004–0.012 on average (Monte Carlo
error); interval widths agree; reliable flags agree on 97% of days.

| Feature | R | Python |
|---|---|---|
| fit_delay: single dates, exposure windows, truncation, normal for negatives | yes | yes (exposure windows are slow, ~1 min for 750 records) |
| per-week delay trend, reporting-delay stability check | yes | no |
| nowcast, weights, imported cases, filter | yes | yes |
| Cori, Wallinga-Teunis with overdispersion | yes | yes |
| growth rate, R-stable check | yes | yes |
| growth curvature check, growth by report date | yes | no |
| --gi-from-si, Rt by infection date | yes | no |
| plots, check_ascertainment, validate | yes | no |

With numpy/scipy available, replace the hand-written pieces with
`scipy.stats` (distributions), `scipy.optimize.minimize` (fitting),
`numpy.random.default_rng` (sampling) and `statsmodels` GLM; keep the outputs
identical so results from different languages can be compared.
