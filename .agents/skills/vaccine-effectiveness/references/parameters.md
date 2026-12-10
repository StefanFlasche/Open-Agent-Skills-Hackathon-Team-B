# Default parameters for the vaccine-effectiveness skill

Use a value from this file **only** when the user, a reviewer, the data
dictionary or the briefing does not give it, and it cannot be estimated from
the data (SKILL.md step 3). Each time you use one, copy the value and the
source into `decision_log.md`. If the pathogen or vaccine is not listed, ask
the user. Do not borrow a value from a different pathogen.

Values marked *check* are reasonable starting points. A person should confirm
them against current literature before results are released.

## Protection lag (days from vaccination to protection)

| Vaccine type | Default | Sensitivity range | Source |
|---|---|---|---|
| Inactivated or recombinant influenza vaccine, including pandemic strains | 14 | 10–21 | Antibody response takes about 2 weeks; the usual definition in influenza VE studies (e.g. I-MOVE and US Flu VE Network protocols) |
| mRNA or viral-vector vaccine (e.g. COVID-19) | 14 after the dose analysed | 7–21 | Usual definition in COVID-19 VE studies (*check*) |
| rVSV-ZEBOV (Ebola), ring vaccination | 10 | 7–14 | Henao-Restrepo et al., Lancet 2017; 389:505–518 |
| Unknown or new vaccine | 14 | 10–21 | Convention; write a question for review |

Always check the chosen lag against the VE-by-time-since-vaccination curve
(SKILL.md step 6).

## Serial interval (used only when fewer than 30 case–contact pairs)

| Pathogen | Mean (days) | SD (days) | Source |
|---|---|---|---|
| Influenza (seasonal or pandemic A) | 3.6 | 1.6 | Cowling et al., Epidemiology 2009; 20:344–347 |
| Measles | 11.7 | — | Vink, Bootsma and Wallinga, Am J Epidemiol 2014; 180:865–875 (*check SD*) |
| SARS-CoV-2 | about 5 | about 2–4 | Varies by variant; use a variant-specific estimate (*check*) |

Fit a gamma distribution to the mean and SD. When the SD is unknown, use a
coefficient of variation of 0.5 and state that this was assumed.

## Serosurvey test accuracy

There is **no default**. Sensitivity and specificity depend on the assay, so
take them from the data dictionary, the briefing or the assay's validation.
If none is available, ask. Without them, report crude seropositivity only.

## Eligibility thresholds (SKILL.md step 5)

| Method | Threshold | Rationale |
|---|---|---|
| M1 TND | ≥ 50 protected | With about 50 vaccinated records, a VE of 50% has a 95% CI roughly ±25 points; fewer gives intervals too wide to act on |
| M2 Cohort | ≥ 30 protected | Smallest group in which an attack-rate difference of about 15 points can be seen |
| M3 Screening | ≥ 20 protected cases | Screening is less data-hungry but more sensitive to coverage errors |
| M4 Serosurvey | ≥ 20 protected | As M3, plus test misclassification |
| M5 Severity | ≥ 10 severe events among protected | Below this the CI almost always spans −100% to 100% |
| M6 Area regression | ≥ 20 area-weeks with coverage > 10% | Below 10% coverage no transmission effect is plausible to detect |
| M8 Serial interval | ≥ 30 pairs | Enough for a stable two-parameter gamma fit |

These thresholds are pragmatic minimums, not power calculations. A user or
reviewer may change them, and the change must be logged. A method run below
its threshold is labelled "exploratory".
