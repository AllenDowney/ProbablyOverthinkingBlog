---
jupyter:
  jupytext:
    text_representation:
      extension: .md
      format_name: markdown
      format_version: '1.3'
      jupytext_version: 1.19.1
  kernelspec:
    display_name: Python 3 (ipykernel)
    language: python
    name: python3
---

# Sampling from the Cauchy distribution in PyMC

The Cauchy distribution has tails so heavy that its mean and variance are undefined, which makes it hard to sample with Markov chain Monte Carlo (MCMC).
In 2018, Michael Betancourt wrote a case study, [Fitting The Cauchy Distribution](https://betanalpha.github.io/assets/case_studies/fitting_the_cauchy.html), which shows why, using Stan.
A straightforward implementation works, but only by taking very long trajectories through the tails.
He then shows three other ways to write the same distribution, which are much easier to sample.

This notebook replicates the case study with PyMC and the [nutpie](https://github.com/pymc-devs/nutpie) sampler, to see whether his results hold up with a different sampler, eight years later.
It is written for readers who know PyMC and the basics of MCMC; I define the diagnostics as they come up.

Betancourt's code is under the BSD 3-clause license and his text is under CC BY-NC 4.0 ([license](https://github.com/betanalpha/knitr_case_studies/blob/master/fitting_the_cauchy/license.txt)).
The code here is a new implementation in Python, except for the function that computes his diagnostic for heavy tails, which is a port of `compute_xi_hat` from his current diagnostic code, [mcmc_diagnostics](https://github.com/betanalpha/mcmc_diagnostics), also under the BSD 3-clause license.

[Click here to run this notebook on Colab](https://colab.research.google.com/github/AllenDowney/ProbablyOverthinkingBlog/blob/main/notebooks/sampling_the_cauchy.ipynb)

```python
import sys

if "google.colab" in sys.modules:
    %pip install -q "pymc>=6" "arviz>=1.1" nutpie
```

```python
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
```

```python
def decorate(**options):
    """Set labels and other properties of the current axes."""
    ax = plt.gca()
    ax.set(**options)
    handles, labels = ax.get_legend_handles_labels()
    if handles:
        ax.legend(handles, labels)
    plt.tight_layout()
```

```python
# Betancourt's palette, from plot_utility.R
c_light = "#DCBCBC"
c_light_highlight = "#C79999"
c_mid = "#B97C7C"
c_mid_highlight = "#A25050"
c_dark = "#8F2727"
c_dark_highlight = "#7C0000"
```

## The Cauchy distribution

The Cauchy density with location $m$ and scale $s$ is

$$f(x) = \frac{1}{\pi s} \frac{s^2}{(x - m)^2 + s^2}$$

```python
from scipy.stats import cauchy, norm

xs = np.linspace(-10, 10, 501)
plt.plot(xs, cauchy.pdf(xs), color=c_dark_highlight, lw=2)
decorate(xlabel="x", ylabel="Probability density", title="Standard Cauchy")
```

It looks a lot like a normal distribution, but its tails are much heavier.
To see how much heavier, we can compare the quantile functions of the standard Cauchy and the standard normal.

```python
ps = np.linspace(0.001, 0.999, 999)
plt.plot(ps, cauchy.ppf(ps), color=c_dark_highlight, lw=2, label="Cauchy")
plt.plot(ps, norm.ppf(ps), color=c_light_highlight, lw=2, label="Normal")
decorate(xlabel="Probability", ylabel="Quantile", ylim=[-20, 20])
```

Near the middle, the two curves are similar, but near the ends the Cauchy curve is much steeper: it climbs far above the normal curve near 1 and drops far below it near 0.

To put numbers on that difference, the following table shows how far from the center we have to go, in each direction, to contain 95% or 99% of the probability.

```python
table = pd.DataFrame(
    {
        "Normal": [norm.ppf(0.975), norm.ppf(0.995)],
        "Cauchy": [cauchy.ppf(0.975), cauchy.ppf(0.995)],
    },
    index=["95%", "99%"],
)
table["Ratio"] = table["Cauchy"] / table["Normal"]
table.round(1)
```

To contain 95% of the probability, the Cauchy interval has to be about 6.5 times as wide as the normal interval; to contain 99%, about 25 times.

## What I compared, and how

Now we'll sample from four versions of the same distribution: the direct implementation and three alternatives that write the Cauchy in terms of other distributions.
For each version, we'll check:

- Does it pass the standard diagnostics for Hamiltonian Monte Carlo (HMC)?
- Does it recover the right distribution? To check, I compare estimated percentiles with the true values.
- How much does it cost? I measure cost two ways: effective samples per second, and gradient evaluations per iteration.

To make the comparison fair, I ran each version with the same sampler and the same settings, following the original case study as closely as PyMC allows.

The models in the case study don't involve any data: the goal is to sample from a known distribution, 50 independent standard Cauchy variables, so we can compare the results with the right answer.
In the alternatives, the sampler draws other parameters, and the Cauchy variables are computed from them.
Betancourt ran the models with Stan 2.18, through RStan.

nutpie, like Stan's sampler, uses the No-U-Turn Sampler (NUTS), a form of HMC that chooses the length of each trajectory as it goes.
It builds a trajectory by doubling its length until the path starts to turn back on itself.
The number of doublings is the tree depth, and each doubling roughly doubles the number of leapfrog steps, each of which needs one evaluation of the gradient of the log density.
To keep the cost of one iteration bounded, the sampler stops doubling at a maximum depth.
For the same trajectory, nutpie reports a depth one less than Stan does, so with its default maximum depth, 10, a trajectory can take up to 2,047 steps, compared with 1,023 in Stan.

For each implementation, I used 4 chains, each with 1,000 tuning iterations and 10,000 draws.
As in the case study, the maximum tree depth is 20 for the direct implementation and the default, 10, for the others.
As we'll see, the direct implementation sometimes needs trajectories much longer than the default allows.

Run times on my laptop in 2026 can't be compared with Stan's run times in 2018, so I compare the costs of the implementations with each other, not with the numbers in the case study.

To measure cost, I use the time each chain spends sampling after tuning, summed over the chains.
The following function compiles a model, samples it, and returns the results along with the sampling time of each chain.
nutpie reports the running time of each chain as it goes, so the function records the time when tuning ends and the time at the end; it checks every 10 milliseconds, so the times are accurate to about that much per chain.
The time it takes to compile the model is not included.
The function also takes a seed, which I'll use later to run some of the models again.

```python
import nutpie

SEED = 4938483
TUNE = 1000
DRAWS = 10000
CHAINS = 4


def sample(model, maxdepth=10, seed=SEED):
    """Sample a PyMC model with nutpie.

    Returns the inference data and an array of post-warmup sampling times
    in seconds, one per chain.
    """
    compiled = nutpie.compile_pymc_model(model)
    log = []

    def callback(progress):
        log.append([(p.tuning, p.finished_draws, p.runtime_ms) for p in progress])

    idata = nutpie.sample(
        compiled,
        draws=DRAWS,
        tune=TUNE,
        chains=CHAINS,
        seed=seed,
        maxdepth=maxdepth,
        progress_bar=False,
        progress_callback=callback,
        progress_rate=10,
    )

    times = []
    for c in range(CHAINS):
        tuning, finished, runtime = log[-1][c]
        assert not tuning and finished == TUNE + DRAWS
        start = next(entry[c][2] for entry in log if not entry[c][0])
        times.append((runtime - start) / 1000)
    return idata, np.array(times)
```

To check each run, I use the standard diagnostics for HMC:

- Divergences, which are trajectories where the numerical integration breaks down, usually in regions of high curvature.
- Saturated trees, which are iterations that reach the maximum tree depth, so the sampler stops before the trajectory would have ended.
- E-BFMI (energy Bayesian fraction of missing information). In HMC, each iteration draws a new momentum, which sets the total energy, potential plus kinetic, of the next trajectory. E-BFMI measures how well those draws move the sampler between energy levels; a value below 0.2 in any chain suggests the sampler can't explore the tails efficiently.
- Effective sample size (ESS) per iteration below 0.001. ESS is the number of independent draws that would estimate the mean of a quantity as precisely as the MCMC draws do; a ratio this low suggests that the ESS estimate itself is not reliable.
- Split R-hat above 1.1, which suggests the chains have not mixed. It compares the variance within chains with the variance between them, after splitting each chain in half.

ESS and R-hat assume that the distribution has a finite mean and variance, which the Cauchy does not.
So Betancourt added a diagnostic of his own for heavy tails.
It splits the draws of a parameter at the median and fits a generalized Pareto distribution to the distances from the median on each side, using the estimator of [Zhang and Stephens (2009)](https://doi.org/10.1198/tech.2009.08017).
The shape parameter of that distribution measures how heavy the tail is: it's negative for short tails, like those of the normal distribution, and bigger for heavier tails.

Betancourt has updated this diagnostic since the case study, which calls the estimated shape $\hat{k}$ and computes it from all chains together.
In his current code, [mcmc_diagnostics](https://github.com/betanalpha/mcmc_diagnostics), it's called $\hat{\xi}$, it's computed for each chain separately, and it warns if the estimate for either tail is 0.25 or more, which suggests that the tails might be too heavy for MCMC estimates to be reliable.
The following functions follow his current version, `compute_xi_hat` and `compute_tail_xi_hats`, with one difference: his version includes a step that drops some values from each half before fitting, to isolate the tails, and mine leaves that step out.

```python
def xi_hat(x):
    """Shape of a generalized Pareto distribution fit to positive values x."""
    x = np.sort(x)
    N = len(x)
    q = x[int(0.25 * N + 0.5)]
    M = 20 + int(np.sqrt(N))
    m = np.arange(M)

    b_hat_vec = 1 / x[-1] + (1 - np.sqrt(M / (m + 0.5))) / (3 * q)
    xi_hat_vec = np.log1p(-np.outer(b_hat_vec, x)).mean(axis=1)
    log_w_vec = N * (np.log(-b_hat_vec / xi_hat_vec) - xi_hat_vec - 1)

    w = np.exp(log_w_vec - log_w_vec.max())
    b_hat = np.sum(b_hat_vec * w) / np.sum(w)
    return np.mean(np.log1p(-b_hat * x))


def tail_xi_hats(x):
    """Left and right tail xi-hat of draws x from one chain."""
    center = np.median(x)
    left = center - x[x <= center]
    right = x[x > center] - center
    return xi_hat(left), xi_hat(right)
```

To check the port, I computed the left and right tail $\hat{\xi}$ for 10,000 independent draws, the length of one chain, from a standard Cauchy and from a standard normal.

The tail of a Cauchy has shape 1, but this estimator fits a generalized Pareto distribution to the whole half-sample, including the values near the median, where the distribution doesn't look like a Pareto tail.
So the estimate comes out lower than 1: about 0.73 for the Cauchy draws, still well above the threshold of 0.25.
For the normal draws it gives negative values.

```python
rng = np.random.default_rng(17)
tail_xi_hats(rng.standard_cauchy(10000)), tail_xi_hats(rng.normal(size=10000))
```

To match the versions of ESS and R-hat that Stan 2.18 computed, I use the ones without rank normalization, which ArviZ provides as `method="mean"` for ESS and `method="split"` for R-hat.
For comparison, the diagnostics tables below also include the rank-normalized R-hat that ArviZ and Stan use now, in the column `max_rhat_rank`.

The following function computes these diagnostics for one run and returns them as one row of a table.

```python
import arviz as az


def flatten(idata, name):
    """Draws of a variable as an array with shape (chains * draws, ...)."""
    values = idata.posterior[name].values
    return values.reshape(-1, *values.shape[2:])


def diagnose(idata, maxdepth=10, name="x"):
    """Summarize the diagnostics of a run in a dictionary."""
    stats = idata.sample_stats
    posterior = idata.posterior.to_dataset()

    rhat_split = az.rhat(posterior, method="split")
    rhat_rank = az.rhat(posterior, method="rank")
    ess_rel = az.ess(posterior, method="mean", relative=True)

    def worst(ds, func):
        return float(func([func(ds[v].values) for v in ds.data_vars]))

    # largest tail xi-hat over chains and tails, for each variable
    x = idata.posterior[name].values
    C, _, K = x.shape
    xi_hats = np.array([max(max(tail_xi_hats(x[c, :, k])) for c in range(C)) for k in range(K)])

    return dict(
        divergences=int(stats["diverging"].sum()),
        saturated=int((stats["depth"] >= maxdepth).sum()),
        min_ebfmi=float(az.bfmi(stats.to_dataset())["energy"].min()),
        min_ess_per_iter=worst(ess_rel, np.min),
        max_rhat_split=worst(rhat_split, np.max),
        max_rhat_rank=worst(rhat_rank, np.max),
        min_xi_hat=xi_hats.min(),
        max_xi_hat=xi_hats.max(),
    )
```

For each run, `min_ebfmi` is the smallest E-BFMI among the chains, `min_ess_per_iter` and `max_rhat_split` are the worst values over all variables, and `min_xi_hat` and `max_xi_hat` are the smallest and largest tail $\hat{\xi}$ over the 50 variables, taking the largest value over the chains and the two tails for each one.

Good diagnostics alone don't show that the draws have the right distribution, so I also check whether each run recovers the 5th, 50th and 95th percentiles of each of the 50 variables.
The following function plots a histogram of the estimated percentiles, with vertical lines at the true values.

```python
def plot_estimated_quantiles(idata, title, name="x"):
    x = flatten(idata, name)
    probs = [0.05, 0.5, 0.95]
    estimates = np.quantile(x, probs, axis=0)
    bins = np.linspace(-10, 10, 101)

    for row in estimates:
        plt.hist(row, bins=bins, color=c_dark, edgecolor=c_dark_highlight)
    for p in probs:
        q = cauchy.ppf(p)
        plt.axvline(q, color=c_light, lw=2)
        plt.text(q, 31, f"{p:.0%}", ha="center", backgroundcolor="white")

    plt.yticks([])
    decorate(xlabel="x", ylim=[0, 33], title=title)
```

## The direct implementation

Betancourt calls the direct implementation the nominal one: it defines 50 independent standard Cauchy variables, $x_1$ through $x_{50}$.
To measure efficiency, we would usually use ESS, but ESS describes how precisely the draws estimate a mean, and the Cauchy variables have no mean to estimate.
So, following Betancourt, the model also computes an indicator `I`, which is 1 when $|x_1| < 1$ and 0 otherwise.
Its mean is the probability that $|x_1| < 1$, which is 1/2, and its variance is finite, so its ESS is well defined.

```python
import pymc as pm

with pm.Model() as model_nom:
    x = pm.Cauchy("x", 0, 1, shape=50)
    pm.Deterministic("I", (abs(x[0]) < 1) * 1.0)

idata_nom, times_nom = sample(model_nom, maxdepth=20)
```

Here are the diagnostics.

```python
results = {}
results["Nom"] = diagnose(idata_nom, maxdepth=20)
pd.Series(results["Nom"])
```

There are no divergences, and with a maximum depth of 20, no iteration reaches the limit.
Split R-hat is 1.07, below the threshold of 1.1.
But two diagnostics are close to their thresholds: the smallest E-BFMI is 0.25, compared to the threshold of 0.2, and the smallest ESS per iteration is 0.0017, compared to 0.001.
The tail $\hat{\xi}$ values are between 0.72 and 2.89, all above 0.25, as we expect for a distribution with tails this heavy.
In the case study, Stan's run also passed every check except the older tail $\hat{k}$, which was between 0.65 and 0.85.

Betancourt reports the same tail $\hat{k}$ values, to 15 digits, for every model in the case study.
That's because of a bug in `check_tail_khat` in `stan_utility.R`, which computes the diagnostic for the variable `fit_nom`, which holds the results for the direct implementation, rather than for its argument.
So the case study's tail $\hat{k}$ values are correct for the direct implementation, but it doesn't report them for the alternatives.

Here are the estimated percentiles.

```python
plot_estimated_quantiles(idata_nom, "Nominal")
```

The estimates are centered on the true values, so the direct implementation recovers the distribution, as it did in the case study.
But the estimates of the 5th and 95th percentiles are spread out, and one estimate of the 5th percentile is near $-9$, compared to the true value, $-6.3$.

Next we'll look at three other ways to write the same distribution.

## First alternative

A Cauchy variable can be written as a normal variable divided by the square root of an independent gamma variable, which is a scale mixture of normal distributions:

$$x = m + \frac{x_a}{\sqrt{x_b}}, \quad x_a \sim \text{Normal}(0, 1), \quad x_b \sim \text{Gamma}\left(\tfrac{1}{2}, \tfrac{s^2}{2}\right)$$

where the second parameter of the gamma distribution is a rate.
This version has twice as many parameters, but they are easier to sample.
Like Stan, PyMC samples a positive variable like $x_b$ on the log scale, so the sampler works with $x_a$ and $\log x_b$, and their joint density is much more concentrated than the Cauchy, as the following contour plot shows.

```python
from scipy.stats import gamma


def plot_contours(xa, log_xb, density, title):
    XA, LB = np.meshgrid(xa, log_xb)
    Z = density(XA, LB)
    levels = np.arange(0.05, 1.0001, 0.05) * Z.max()
    plt.contour(XA, LB, Z, levels=levels, colors=c_dark_highlight, linewidths=1.5)
    decorate(xlabel="$x_a$", ylabel="$\\log(x_b)$", title=title)


def density_alt_1(xa, y):
    # density of (x_a, log x_b) when x_b ~ Gamma(shape=1/2, rate=1/2)
    xb = np.exp(y)
    return norm.pdf(xa) * gamma.pdf(xb, 0.5, scale=1 / 0.5) * xb


plot_contours(np.arange(-3, 3.01, 0.05), np.arange(-9, 3.01, 0.05), density_alt_1, "First alternative")
```

This plot differs slightly from the one in the case study.
The code for that plot calls `dgamma(exp(y), 0.5, 1 / 0.5)`, and in R the third argument of `dgamma` is the rate, so it shows a gamma distribution with rate 2, not the rate 1/2 in the model.
This plot uses the model's rate, which moves the contours up by $\log 4 \approx 1.4$ without changing their shape.

Here's the model in PyMC, the sample, and the diagnostics.

```python
with pm.Model() as model_1:
    x_a = pm.Normal("x_a", 0, 1, shape=50)
    x_b = pm.Gamma("x_b", alpha=0.5, beta=0.5, shape=50)
    x = pm.Deterministic("x", x_a / pm.math.sqrt(x_b))
    pm.Deterministic("I", (abs(x[0]) < 1) * 1.0)

idata_1, times_1 = sample(model_1)
results["Alt 1"] = diagnose(idata_1)
pd.Series(results["Alt 1"])
```

There are no divergences or saturated trees, E-BFMI and ESS per iteration are far from their thresholds, and split R-hat is 1.00.
Tail $\hat{\xi}$ for the 50 components is between about 0.73 and 0.84, which is close to what the check of the port found for independent draws from a Cauchy.
In the case study, too, this implementation passed the other diagnostics.

And here are the estimated percentiles.

```python
plot_estimated_quantiles(idata_1, "First alternative")
```

The estimates are close to the true values, and less spread out than with the direct implementation.

## Second alternative

The second alternative multiplies by the square root of an inverse gamma variable, instead of dividing by the square root of a gamma variable:

$$x = m + x_a \sqrt{x_b}, \quad x_a \sim \text{Normal}(0, 1), \quad x_b \sim \text{Inv-Gamma}\left(\tfrac{1}{2}, \tfrac{s^2}{2}\right)$$

Betancourt's argument for this version is that a multiplication and its derivatives are cheaper to compute than a division.
For the inverse gamma distribution, the second parameter is a scale.
The joint density of $x_a$ and $\log x_b$ is the mirror image of the first alternative, so the geometry is just as good.
The contour plot in the case study has the same problem as the first one: it shows a scale of 2, not the scale of 1/2 in the model.
This plot uses the model's scale, so the contours are shifted down by $\log 4$ compared to the case study.

```python
def density_alt_2(xa, y):
    # density of (x_a, log x_b) when 1 / x_b ~ Gamma(shape=1/2, rate=1/2)
    u = np.exp(-y)
    return norm.pdf(xa) * gamma.pdf(u, 0.5, scale=1 / 0.5) * u


plot_contours(np.arange(-3, 3.01, 0.05), np.arange(-3, 9.01, 0.05), density_alt_2, "Second alternative")
```

Here's the model, the sample, and the diagnostics.

```python
with pm.Model() as model_2:
    x_a = pm.Normal("x_a", 0, 1, shape=50)
    x_b = pm.InverseGamma("x_b", alpha=0.5, beta=0.5, shape=50)
    x = pm.Deterministic("x", x_a * pm.math.sqrt(x_b))
    pm.Deterministic("I", (abs(x[0]) < 1) * 1.0)

idata_2, times_2 = sample(model_2)
results["Alt 2"] = diagnose(idata_2)
pd.Series(results["Alt 2"])
```

Again, every diagnostic passes except tail $\hat{\xi}$, which is between about 0.73 and 0.85.
And the estimated percentiles are close to the true values.

```python
plot_estimated_quantiles(idata_2, "Second alternative")
```

## Third alternative

The third alternative uses the inverse CDF: if $\tilde{x}$ is uniform on $(0, 1)$, then

$$x = m + s \tan\left(\pi \left(\tilde{x} - \tfrac{1}{2}\right)\right)$$

is Cauchy.
Like Stan, PyMC samples a uniform variable on the logit scale, where it has a logistic distribution.
As the following plot shows, the logistic density has light tails, which are easy to sample.

```python
ys = np.linspace(-10, 10, 501)
plt.plot(ys, np.exp(-ys) / (1 + np.exp(-ys)) ** 2, color=c_dark_highlight, lw=2)
decorate(xlabel="logit($\\tilde{x}$)", ylabel="Probability density", title="Third alternative")
```

Here's the model, the sample, and the diagnostics.

```python
with pm.Model() as model_3:
    x_tilde = pm.Uniform("x_tilde", 0, 1, shape=50)
    x = pm.Deterministic("x", pm.math.tan(np.pi * (x_tilde - 0.5)))
    pm.Deterministic("I", (abs(x[0]) < 1) * 1.0)

idata_3, times_3 = sample(model_3)
results["Alt 3"] = diagnose(idata_3)
pd.Series(results["Alt 3"])
```

As with the other alternatives, every diagnostic passes except tail $\hat{\xi}$, which is between 0.74 and 0.82, and the estimated percentiles are close to the true values.

```python
plot_estimated_quantiles(idata_3, "Third alternative")
```

## Do the samples pass the diagnostics?

Here are the diagnostics of the four runs together.
In this table and the ones that follow, "Nom" is the direct implementation and "Alt 1" to "Alt 3" are the alternatives.
To pass, a run should have no divergences or saturated trees, E-BFMI of at least 0.2, ESS per iteration of at least 0.001, split R-hat of at most 1.1, and tail $\hat{\xi}$ less than 0.25.

```python
diagnostics = pd.DataFrame(results).T
diagnostics.round(3)
```

All four fail only the tail $\hat{\xi}$ check, which they should, because the tails of the Cauchy are much heavier than the diagnostic allows.
The direct implementation is close to the thresholds for E-BFMI and ESS per iteration, and its tail $\hat{\xi}$ values are more spread out than those of the alternatives.

## Which implementation is most efficient?

To compare efficiency, I divide the ESS of the indicator `I` by the sampling time, which is the time after tuning, summed over the chains.
The following table shows these numbers for the four implementations.

```python
idatas = {"Nom": idata_nom, "Alt 1": idata_1, "Alt 2": idata_2, "Alt 3": idata_3}
times = {"Nom": times_nom, "Alt 1": times_1, "Alt 2": times_2, "Alt 3": times_3}

perf = pd.DataFrame(
    {
        "ess_I": {k: float(az.ess(v.posterior.to_dataset(), var_names=["I"], method="mean")["I"]) for k, v in idatas.items()},
        "time_s": {k: t.sum() for k, t in times.items()},
    }
)
perf["ess_per_s"] = perf["ess_I"] / perf["time_s"]
perf.round(2)
```

The alternatives yield roughly 100 times as many effective samples per second as the direct implementation (between about 80 and 105 times, in the runs I did), which is consistent with the case study.
The following plot shows the comparison.

```python
plt.plot(range(4), perf["ess_per_s"], "o-", color=c_dark, lw=2)
plt.xticks(range(4), perf.index)
decorate(ylabel="ESS / time (s)", ylim=[0, None])
```

One result differs from the case study, where the second alternative was almost twice as fast as the first.
Here, the difference between them is much smaller, and the third alternative is a little behind both, mainly because its ESS for `I` is lower.

The alternatives take less than a second each, so these differences could be due to chance and to variation in run time.
To see how much they vary, I ran each alternative five more times with different seeds.

```python
models = {"Alt 1": model_1, "Alt 2": model_2, "Alt 3": model_3}
rows = []
for name, model in models.items():
    for seed in range(1, 6):
        idata, times_rep = sample(model, seed=seed)
        ess = float(az.ess(idata.posterior.to_dataset(), var_names=["I"], method="mean")["I"])
        rows.append(dict(model=name, seed=seed, ess_per_s=ess / times_rep.sum()))

repeats = pd.DataFrame(rows)
repeats.groupby("model")["ess_per_s"].describe()[["min", "50%", "max"]].round(0)
```

Across the five runs, the first and second alternatives overlap: both yield roughly 29,000 to 34,000 effective samples per second.
The exact numbers change a little each time the notebook runs, because the run times vary.
So with nutpie, I don't see a difference between them.
The third alternative is consistently a little lower, about 28,000.

Another way to compare the implementations is to count gradient evaluations per iteration, which measures the geometry of each one, regardless of what each evaluation costs.
nutpie records the number of leapfrog steps in each iteration as `n_steps`, and each step takes one gradient evaluation.
The following function plots the distribution of `n_steps` for each implementation.
Each implementation gets a column; the outer band runs from the 10th to the 90th percentile of the number of steps per iteration, the next band from the 20th to the 80th, and so on, and the line shows the median.

```python
def plot_gradient_bands(names):
    probs = np.arange(10, 91, 10)
    for i, name in enumerate(names):
        steps = idatas[name].sample_stats["n_steps"].values.ravel()
        q = np.percentile(steps, probs)
        x = [i - 0.5, i + 0.5]
        colors = [c_light, c_light_highlight, c_mid, c_mid_highlight]
        for j, color in enumerate(colors):
            plt.fill_between(x, q[j], q[-1 - j], color=color, lw=0)
        plt.plot(x, [q[4], q[4]], color=c_dark, lw=2)
    plt.xticks(range(len(names)), names)
    decorate(ylabel="Gradient evaluations per iteration", ylim=[0, None])


plot_gradient_bands(["Nom", "Alt 1", "Alt 2", "Alt 3"])
```

The direct implementation needs many more gradient evaluations than the alternatives, and the number varies a lot from one iteration to the next.
According to Betancourt, that's because the trajectories that go farther into the tails need more steps to come back.
To see the alternatives, here's the same plot without the direct implementation.

```python
plot_gradient_bands(["Alt 1", "Alt 2", "Alt 3"])
```

The bands for the alternatives are flat lines, because nearly every iteration takes the same number of steps.
The following table shows the smallest and largest number of steps, some percentiles, the mean, and the share of all steps that come from the 10% of iterations with the most steps.

```python
def step_summary(idata):
    steps = np.sort(idata.sample_stats["n_steps"].values.ravel())
    top = steps[-len(steps) // 10 :]
    return dict(
        min=steps.min(),
        p10=np.percentile(steps, 10),
        p50=np.percentile(steps, 50),
        p90=np.percentile(steps, 90),
        p99=np.percentile(steps, 99),
        max=steps.max(),
        mean=steps.mean(),
        top_10pct_share=top.sum() / steps.sum(),
    )


pd.DataFrame({k: step_summary(v) for k, v in idatas.items()}).T.round(2)
```

For the direct implementation, the median is 191 steps per iteration, but the mean is about 400, because the distribution has a long tail: the 99th percentile is about 3,000, and the longest trajectory took about 119,000 steps.
The 10% of iterations with the most steps account for about half of all steps.
The first two alternatives take 15 steps in nearly every iteration, and the third takes 7.
That's consistent with the case study, where the alternatives needed fewer than 50 gradient evaluations per iteration and the direct implementation sometimes needed thousands.
In the case study, too, the third alternative took the fewest steps, but Betancourt found the second alternative more efficient overall, because the tangent is expensive to compute.
Here, the third alternative takes less time than the others, but it yields fewer effective samples of `I`, so it ends up a little behind.

## The half-Cauchy distribution

The half-Cauchy distribution is often used as a prior for scale parameters, and the same reparameterization works for it.
The direct implementation is a half-Cauchy variable, which is constrained to be positive.
The reparameterized version is the same as the second alternative, except that $x_a$ is half-normal, so $x$ is positive.

The following cell runs both and computes their diagnostics.
For the half-Cauchy, `tail_xi_hats` still splits the draws at the median, and the right tail is the one that matters.

```python
with pm.Model() as model_half_nom:
    pm.HalfCauchy("x", beta=1, shape=50)

idata_half_nom, times_half_nom = sample(model_half_nom)

with pm.Model() as model_half_alt:
    x_a = pm.HalfNormal("x_a", sigma=1, shape=50)
    x_b = pm.InverseGamma("x_b", alpha=0.5, beta=0.5, shape=50)
    pm.Deterministic("x", x_a * pm.math.sqrt(x_b))

idata_half_alt, times_half_alt = sample(model_half_alt)

half = pd.DataFrame({"Half nom": diagnose(idata_half_nom), "Half alt": diagnose(idata_half_alt)}).T
half.round(3)
```

Both implementations pass every diagnostic except tail $\hat{\xi}$, which is about 0.9 to 1.1 for both.

To check that the two implementations yield the same distribution, the following plot shows histograms of the 10th component from each, for values below 25.

```python
bins = np.arange(0, 25.01, 0.25)
for idata, color, edge, label in [
    (idata_half_nom, c_dark, c_dark_highlight, "Nominal"),
    (idata_half_alt, c_light, c_light_highlight, "Alternative"),
]:
    x10 = flatten(idata, "x")[:, 9]
    x10 = x10[x10 < 25]
    weights = np.full(len(x10), 1 / len(x10))
    plt.hist(x10, bins=bins, weights=weights, color=color, edgecolor=edge, alpha=0.5, label=label)

plt.yticks([])
decorate(xlabel="x[10]")
```

The histograms are almost indistinguishable, so the two implementations agree.

## Summary

The main results of the case study hold up with PyMC and nutpie.
The direct implementation of the Cauchy passes the usual diagnostics, but only by taking hundreds or thousands of steps per iteration, and it comes close to the thresholds for E-BFMI and ESS per iteration.
All three alternatives recover the distribution with short, consistent trajectories, and they yield roughly 100 times as many effective samples per second.

Two details are different.
With nutpie, the second alternative is not noticeably faster than the first, so I can't confirm that avoiding the division makes a difference.
And the third alternative, which takes the fewest steps, is a little less efficient than the others, because it yields fewer effective samples.

As Betancourt says in his conclusion, these alternatives might not matter much in practice: a Cauchy prior doesn't always lead to a posterior with heavy tails, because even a little data can tame them.
But when the posterior does have heavy tails, the alternatives are a simple way to avoid the cost of the direct implementation.

## Computing environment

The case study ran with RStan 2.18. This notebook ran with:

```python
import arviz, pymc, nutpie, platform

print(f"Python {platform.python_version()}, PyMC {pymc.__version__}, ArviZ {arviz.__version__}, nutpie {nutpie.__version__}")
```
