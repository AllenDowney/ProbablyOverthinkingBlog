# Planning: fitting the Cauchy in PyMC

Task 6 on the board. Status: notebook prose revised with the blog-writing skill and a reader test, 2026-12-20; waiting on Allen's review.

## The idea

Replicate Michael Betancourt's case study "Fitting The Cauchy Distribution" (January 2018, [betanalpha.github.io/assets/case_studies/fitting_the_cauchy.html](https://betanalpha.github.io/assets/case_studies/fitting_the_cauchy.html)) in Python, with PyMC and nutpie in place of RStan 2.18.

The case study is about computation, not data: how to write a Cauchy distribution so that dynamic Hamiltonian Monte Carlo can sample it cheaply. The direct implementation works in Stan, but only with very long trajectories. Three reparameterizations give the same distribution with much better geometry.

The notebook will be `notebooks/sampling_the_cauchy.md` (jupytext, paired with `.ipynb`). Whether it becomes a blog article or stays a notebook is open (see the questions at the end).

## What the case study does

### Setup

Every model has 50 independent standard Cauchy variables, `x[1..50]`, and a generated indicator `I = |x[1]| < 1`. The variables have no finite mean or variance, so their means and ESS are not meaningful; the case study judges accuracy by quantiles of each `x[i]` and efficiency by the ESS of `I`, which has a finite mean and variance.

Stan settings for every fit: `seed=4938483`, `warmup=1000`, `iter=11000`, rstan's default 4 chains, so 40,000 post-warmup draws. The nominal fit uses `max_treedepth=20`; the others use the default, 10.

### Section 1: the distribution

Density $\pi(x) = \frac{1}{\pi s} \frac{s^2}{(x - m)^2 + s^2}$. Two figures: the standard Cauchy density on $[-10, 10]$, and the Cauchy and normal quantile functions on $[0, 1]$. Numbers in the text: 95% of the probability is within 1.6 of the center for the normal and 6.3 for the Cauchy; 99% is within 2.3 and 31.8.

All four numbers are one-sided quantiles (the 95th and 99th percentiles: 1.64 and 2.33 for the normal, $\tan(0.45\pi) = 6.31$ and $\tan(0.49\pi) = 31.8$ for the Cauchy), although the text describes them as distances that contain 95% and 99% of the probability. The central intervals would be ±1.96 and ±2.58 for the normal and ±12.7 and ±63.7 for the Cauchy. Either way the comparison makes the same point; the notebook should say which one it uses.

### Section 2: nominal implementation

```stan
parameters { vector[50] x; }
model { x ~ cauchy(0, 1); }
```

Result: no divergences, no saturated tree depth (with max 20), no E-FMI warnings, R-hat and n_eff fine. Tail $\hat{k}$ between 0.65 and 0.85 for every `x[i]`, which means the draws probably don't have a finite variance. The 5%, 50% and 95% quantiles of each `x[i]` are recovered accurately (figure from `plot_estimated_quantiles`). Explanation: dynamic HMC can run very long trajectories in the tails, which bring it back to the bulk, but the cost is high.

### Section 3: first alternative (scale mixture, with division)

$x = m + x_a / \sqrt{x_b}$ with $x_a \sim \text{Normal}(0, 1)$ and $x_b \sim \text{Gamma}(\frac{1}{2}, \frac{s^2}{2})$ (Stan's shape-rate convention). 100 parameters. Figure: contours of the joint density of $x_a$ and $\log x_b$. Fits with default settings, no warnings except $\hat{k}$, quantiles recovered.

### Section 4: second alternative (scale mixture, no division)

$x = m + x_a \sqrt{x_b}$ with $x_b \sim \text{Inv-Gamma}(\frac{1}{2}, \frac{s^2}{2})$. Same geometry as the first alternative, mirrored; the claim is that a multiplication is cheaper than a division and its derivatives. Same contour figure, same clean diagnostics.

### Section 5: third alternative (inverse CDF)

$\tilde{x} \sim \text{Uniform}(0, 1)$, $x = m + s \tan(\pi(\tilde{x} - \frac{1}{2}))$. Stan samples $\text{logit}(\tilde{x})$, which has a logistic density; figure of that density. Clean diagnostics, quantiles recovered.

### Section 6: comparing performance

- ESS per second of `I`, using total sampling time across chains: the alternatives are far better than the nominal implementation, and the second alternative is almost twice as fast as the first.
- Gradient evaluations (leapfrog steps) per iteration, shown as nested bands for the 10th to 90th percentiles. The nominal implementation needs up to thousands per iteration (y-axis to 8,000); the alternatives need fewer than 50 (zoomed figure). The third alternative needs the fewest, but `tan` is expensive, so the second alternative is the most efficient overall.

### Section 7: half-Cauchy

Nominal: `vector<lower=0>[50] x; x ~ cauchy(0, 1)`. Alternative: the second alternative with `x_a` constrained positive (the third would be $x = \tan(\frac{\pi}{2}\tilde{x})$, described but not fit). Both fit cleanly; overlaid histograms of `x[10]` (values below 25) show the same distribution.

### Section 8: conclusion

The alternatives give the same distribution without the cost. In practice it may not matter much: a Cauchy prior doesn't mean a heavy-tailed posterior, and a little data can tame the tails, so the user should watch for signs of heavy tails rather than always reparameterize.

## Translating to PyMC

| Case study | PyMC |
|---|---|
| `x ~ cauchy(0, 1)` | `pm.Cauchy("x", 0, 1, shape=50)` |
| `x_b ~ gamma(0.5, 0.5)` | `pm.Gamma("x_b", alpha=0.5, beta=0.5, shape=50)` (PyMC's `beta` is a rate, as in Stan) |
| `x_b ~ inv_gamma(0.5, 0.5)` | `pm.InverseGamma("x_b", alpha=0.5, beta=0.5, shape=50)` |
| `vector<lower=0, upper=1> x_tilde` | `pm.Uniform("x_tilde", 0, 1, shape=50)` (PyMC's default interval transform is the logit, as in Stan) |
| `vector<lower=0>[50] x` with `cauchy` | `pm.HalfCauchy("x", beta=1, shape=50)` |
| `vector<lower=0>[50] x_a` with `normal` | `pm.HalfNormal("x_a", sigma=1, shape=50)` |
| transformed parameters, generated quantities | `pm.Deterministic` |
| `seed`, `warmup`, `iter`, `max_treedepth` | `random_seed`, `tune=1000`, `draws=10000`, `chains=4`; nutpie's tree-depth option (name to check) |
| `check_all_diagnostics` | ArviZ: R-hat, ESS, E-BFMI, Pareto $\hat{k}$ of each tail; divergences and tree depth from `sample_stats` (names to check in ArviZ 1.x and nutpie) |
| `get_elapsed_time` | sampling time per chain (where nutpie and PyMC record it, to check) |
| `n_leapfrog__` | number of steps per draw in `sample_stats` (name to check) |

The quantile figure comes from `plot_estimated_quantiles` in Betancourt's `plot_utility.R`, which the case study doesn't show. Its source is probably in his `knitr_case_studies` repository on GitHub, with `stan_utility.R`; read both before writing the Python version, so the figure and the $\hat{k}$ check do what his do.

## Choices to settle before running

Following the usual rule, decide these from what each option measures, before looking at results:

1. Sampler. nutpie (the stack used in the other PyMC notebooks) or PyMC's own NUTS. Both are dynamic HMC, which is what the case study is about. Recommendation: nutpie as the main run, since that's what readers would use; PyMC's sampler only as a labeled check if needed.
2. What to compare. Absolute ESS per second can't match Stan's, since the implementations differ (C++ in 2018 vs. nutpie with a compiled backend today), so the replication target is the relative results: ranking of ESS per second, gradient evaluations per iteration, quantile accuracy, diagnostics. Say so in the notebook.
3. Timing. Use sampling time only (excluding compilation), summed over chains as in the case study. Run the four fits one at a time, not in parallel processes, so timings are comparable and the laptop isn't overloaded.
4. Tree depth for the nominal fit: 20, as in the case study, if nutpie allows it.

## Observations to check

- In the case study output, the tail $\hat{k}$ values are identical to 15 digits in all five fits (for example 0.656038231612564 for `x[1]` every time), although the models and their draws differ. Cause found (2026-12-20): `check_tail_khat(fit)` in `stan_utility.R` reads the global `fit_nom` instead of its `fit` argument, so every call reported the nominal fit. (It also prints `khats[1]` twice when both tails are flagged.) We report our own values for each fit.
- The contour figures for the scale mixtures use `dgamma(exp(y), 0.5, 1 / 0.5)`; R's third argument is the rate, so the figures show rate 2, not the model's rate 1/2 (the joint density for a Cauchy with scale 1/2). The notebook uses the model's parameters and says so. For the second alternative the parameter is the inverse gamma's scale (1/2 in the model, 2 in the plot), not a rate.
- The quantile numbers in Section 1 are one-sided (see above).
- License (from `license.txt` in `betanalpha/knitr_case_studies/fitting_the_cauchy`): code BSD 3-clause, text CC BY-NC 4.0. The notebook says so; our code is new except the port of `khat`, and our prose is our own.

## Steps

1. Done 2026-12-20: Allen chose to upgrade the repo env rather than make a new one. `environment.yml` now has Python 3.12 (PyMC 6 needs it), `pymc>=6`, `arviz>=1.1`, `nutpie` and `numba`; updated in place with mamba (PyMC 6.5.1, ArviZ 1.3.0, nutpie 0.16.11). For Colab, the notebook's install cell upgrades all three together, before importing PyMC.
2. Read Betancourt's `stan_utility.R` and `plot_utility.R`; settle the choices above and write them into the notebook.
3. Section 1 figures (density, quantile functions).
4. Fit the four models; diagnostics table; quantile figure for each.
5. Contour figures for the two scale-mixture parameterizations and the logistic density for the third.
6. Performance: ESS per second of `I`, and gradient evaluations per iteration (all four, then the three alternatives zoomed).
7. Half-Cauchy: nominal vs. second alternative, overlaid histograms of `x[10]`.
8. Summary: what replicated, what didn't, and how PyMC's defaults compare (for example, whether PyMC already handles the nominal Cauchy without warnings).

## First run (2026-12-20)

Allen's decisions: notebook first, article later; no extensions for now; match the case study's run size. He suggested Unity for the long chains, but the whole notebook runs in about a minute on the laptop (the nominal fit with max depth 20 takes 20 s of summed chain time), so we didn't use Unity; running every fit on one machine also keeps the timings comparable.

Choices as written into the notebook: nutpie with Stan's settings; ESS of `I` with ArviZ `method="mean"` (classic ESS, as Stan 2.18 reported); split R-hat with threshold 1.1 as the main check, rank R-hat as a labeled check; tail $\hat{k}$ from a port of Betancourt's `khat`; post-warmup time per chain from nutpie's `progress_callback` (`runtime_ms` when tuning ends and at the end, polled every 10 ms), summed over chains.

What replicated:

- All four fits pass every diagnostic except tail $\hat{k}$, as in the case study. Nominal: no divergences or saturated trees with max depth 20, split R-hat at most 1.07, E-BFMI 0.25 (close to the 0.2 threshold), ESS per iteration 0.0017 (close to the 0.001 threshold).
- Quantiles recovered by all four, the nominal noticeably noisier.
- Gradient evaluations: nominal median 191 per iteration, 90th percentile 767, 99th about 3,000 (the case study's axis went to 8,000). Alternatives 1 and 2 take exactly 15 steps on every iteration and alternative 3 exactly 7.
- ESS per second of `I`: the alternatives are about 100 times better than the nominal (about 330 vs. 27,000 to 34,000).

What didn't:

- Alternative 2 is not twice as fast as alternative 1. In five more runs of each alternative with seeds 1 to 5 (added as a labeled check in the notebook), alternatives 1 and 2 overlap at roughly 30,000 to 35,000 ESS per second; alternative 3 is consistently lower, about 27,000. Alternative 3 has lower ESS for `I` (18,000 vs. 25,000), so it's slightly behind on ESS per second despite fewer steps.
- Nominal tail $\hat{k}$ ranges from 0.63 to 1.44, wider than the alternatives' 0.71 to 0.78 (independent Cauchy draws give about 0.74), probably because of the nominal chains' long excursions.

Caveats: the alternatives run in under a second of summed chain time, so the 10 ms polling and timing noise matter at the level of a few percent; with the same seed, nutpie gave slightly different ESS for alternative 1 on two runs.

## Questions for Allen

- Is this a blog article (a `jb/` post with an angle of its own, such as "the Cauchy is fine, until it isn't") or a reference notebook only?
- Add something the case study doesn't do? For example, a Cauchy prior with a little data, to show the point of Section 8 that the tails of the posterior can be tame.
