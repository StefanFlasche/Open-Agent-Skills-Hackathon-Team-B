# Example model for sensitivity.R run: a simple 4-week case projection.
# Parameters (names must match the parameter file):
#   R         reproduction number now
#   gi_mean   mean generation interval (days)
#   gi_sd     SD of the generation interval (days)
#   report    fraction of infections reported
#   cases0    reported cases in the last week
# Growth rate from R and a gamma generation interval (Wallinga-Lipsitch):
#   r = (R^(1/k) - 1) / theta, with k = (mean/sd)^2, theta = sd^2 / mean
model <- function(p) {
  k <- (p$gi_mean / p$gi_sd)^2
  theta <- p$gi_sd^2 / p$gi_mean
  r <- (p$R^(1 / k) - 1) / theta
  weekly <- p$cases0 * exp(r * 7 * (1:4))
  c(growth_rate = r,
    doubling_days = if (r > 0) log(2) / r else NA_real_,
    cases_week4 = weekly[4],
    infections_4wk = sum(weekly) / p$report)
}
