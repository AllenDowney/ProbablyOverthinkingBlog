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

# When did a species go extinct?

The last fossil we find of a species is probably not from its last year on Earth.
Assuming the species died out some time after its most recent fossil, can we estimate how long after?

We'll start with a famous example, the dodo, and a simple model where sightings happen at a constant rate.
Then we'll extend the model so sightings can become rarer or more common over time, use simulations to see when we can trust the results, and apply both models to the woolly mammoths of St. Paul Island.

[Click here to run this notebook on Colab](https://colab.research.google.com/github/AllenDowney/ProbablyOverthinkingBlog/blob/main/notebooks/extinction.ipynb)

I'll start by importing libraries and defining a helper function to label figures.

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
    ax.spines[["top", "right"]].set_visible(False)
    handles, labels = ax.get_legend_handles_labels()
    if handles:
        ax.legend(handles, labels, frameon=False)
    plt.tight_layout()


BLUE, ORANGE, GREEN, GRAY = "#2a78d6", "#eb6834", "#1baf7a", "#777777"
```

## When did the dodo go extinct?

The dodo lived on the island of Mauritius, where people reported seeing it on several known dates.
Roberts and Solow (2003) [used ten recorded sightings](https://doi.org/10.1038/426245a) to estimate when it disappeared.
Here are the years of the sightings.

```python
dodo = np.array([1598, 1601, 1602, 1607, 1611, 1628, 1628, 1631, 1638, 1662])
```

To estimate when the dodo disappeared, we need a model of how the sightings came about.
To start with the simplest one, suppose there was a period when dodos could be seen, which started at $S$ and ended with the extinction at $E$.
During that period, suppose people reported sightings at random times, but at a constant average rate, $\rho$, in sightings per year.
In other words, sightings are a Poisson process, so the times between them follow an exponential distribution.

We don't know $S$, $E$ or $\rho$, so we'll estimate all three.

### The prior

For $S$ and $E$, the prior depends on the length of the period, $L = E - S$.
Suppose we have no idea whether the period lasted hundreds of years or thousands.
A uniform prior might seem like a neutral choice, but it favors long periods: the range from 1,000 to 10,000 years is ten times as wide as the range from 100 to 1,000, so it would get ten times the probability.
Instead, we'll use a **log-uniform** distribution, which means that the logarithm of $L$ is uniformly distributed.
Its density is proportional to $1/L$; in general, it gives equal probability to any two ranges with the same ratio of highest to lowest.

To represent this distribution, we'll use a grid of values for $S$ and $E$.
$S$ has to be before the first sighting, and $E$ has to be after the last one.
If either of them were far from the sightings, there would be a long time with dodos but no sightings, which is unlikely, so we expect the most likely values to be close.
So the grid has more points close to the first and last sightings, and fewer farther away.
It ends in 2026 because we know there are no dodos now.

```python
starts = dodo.min() - np.geomspace(0.05, 1000, 300)[::-1]
ends = dodo.max() + np.geomspace(0.05, 2026 - dodo.max(), 400)
```

The following function makes the joint prior distribution, which contains a probability for each pair of $S$ and $E$.
The grid points are not equally spaced, so we multiply each density by the widths of the intervals it represents.

```python
def cell_widths(grid):
    """Width of the interval each grid point represents."""
    mids = (grid[1:] + grid[:-1]) / 2
    return np.diff(np.concatenate([grid[:1], mids, grid[-1:]]))


def make_prior(starts, ends):
    """Joint prior distribution of start and end, with density 1/L."""
    S, E = np.meshgrid(starts, ends, indexing="ij")
    L = E - S
    density = np.where(L > 0, 1 / L, 0)
    prior = density * np.outer(cell_widths(starts), cell_widths(ends))
    return prior / prior.sum()
```

Here's the prior distribution for the dodo.

```python
prior = make_prior(starts, ends)
prior.shape
```

The result is an array with one row for each value of $S$ and one column for each value of $E$.

For the rate, we also don't know the scale, so we'll use a log-uniform distribution again, from one sighting per 1,000 years to one per year.
On a grid where each value is the previous one multiplied by the same factor, a log-uniform distribution gives every value the same probability.

```python
rates = np.geomspace(0.001, 1, 51)
rate_prior = np.ones(len(rates)) / len(rates)
```

We'll assume that the rate is independent of $S$ and $E$, so the joint prior of all three parameters is the product.

```python
prior3 = prior[:, :, None] * rate_prior
prior3.shape
```

Now let's think about the likelihood of the data.

### The likelihood

If sightings happen at rate $\rho$, the probability density of waiting a time $x$ for the next one is $\rho e^{-\rho x}$.
And the probability of waiting a time $x$ with no sightings is $e^{-\rho x}$.
So we can compute the likelihood of the data by following the sequence of events:

* First, there is the wait from $S$ to the first sighting.

* Then there is the wait from each sighting to the next.

* Finally, there is the time from the last sighting to $E$, when dodos were still alive but no one reported seeing one.

```python
S, E, rate = np.meshgrid(starts, ends, rates, indexing="ij", sparse=True)

# from the start to the first sighting
likelihood = rate * np.exp(-rate * (dodo[0] - S))

# from each sighting to the next
for wait in np.diff(dodo):
    likelihood = likelihood * rate * np.exp(-rate * wait)

# from the last sighting to the extinction, with no sightings
likelihood = likelihood * np.exp(-rate * (E - dodo[-1]))
```

The last factor is what makes it possible to estimate $E$.
The longer dodos survived after 1662, the less likely it is that no one reported one.
How much less likely depends on the rate: if sightings were frequent, a long silence is strong evidence that the dodos were gone.

### The update

Now we can do the update in the usual way, multiplying the prior by the likelihood and normalizing the result.

```python
posterior3 = prior3 * likelihood
posterior3 /= posterior3.sum()
```

The result is the joint posterior distribution of $S$, $E$ and $\rho$.
What we want to know is $E$, so we add up the probabilities over all values of $S$ and $\rho$, which gives us the marginal posterior distribution of $E$.

```python
dodo_constant = posterior3.sum(axis=(0, 2))
```

To see what it looks like, we'll plot it.
Because the grid points are not equally spaced, the following function divides each probability by the width of the interval it represents, which gives us a probability density.

```python
def plot_density(grid, probs, **options):
    plt.plot(grid, probs / cell_widths(grid), lw=2, **options)


plot_density(ends, dodo_constant, color=BLUE)
plt.plot(dodo, np.full(len(dodo), -0.006), "|", color="black", ms=10)
decorate(
    xlabel="Year (tick marks are sightings)",
    ylabel="Posterior density",
    title="When did the dodo go extinct, if the rate was constant?",
    xlim=[1590, 1720],
)
```

The most likely dates are right after the last sighting, and the density drops quickly after that.
Less than 2% of the probability is after 1700.

To summarize this distribution, we compute the median and a 90% credible interval, which runs from the 5th percentile to the 95th.
The following function computes quantiles of a distribution represented by a grid of values and their probabilities.

```python
def quantile(grid, probs, q):
    """Quantiles of a distribution on a grid, with interpolation."""
    density = probs / cell_widths(grid)
    steps = (density[1:] + density[:-1]) / 2 * np.diff(grid)
    cdf = np.concatenate([[0], np.cumsum(steps)])
    return np.interp(q, cdf / cdf[-1], grid)
```

We'll use it many times, so here's a function that displays the median and credible interval in a standard format.

```python
def summarize(grid, probs, digits=0):
    """Display the median and 90% credible interval of a distribution."""
    # adding 0 converts -0.0 to 0.0
    low, median, high = quantile(grid, probs, [0.05, 0.5, 0.95]).round(digits) + 0
    places = max(digits, 0)
    print(f"median {median:.{places}f}, 90% CI {low:.{places}f} to {high:.{places}f}")


summarize(ends, dodo_constant)
```

The posterior median is 1667, and the 90% credible interval is from 1662 to 1687.
So if the rate of sightings was constant until the end, the dodo probably disappeared within a few years of the last sighting.

To see why the estimate is so close to the last sighting, we can look at the marginal posterior distribution of the rate.

```python
summarize(rates, posterior3.sum(axis=(0, 1)), digits=2)
```

The posterior median is about 0.12 sightings per year, or one every 8 years, and the 90% interval is from 0.06 to 0.21.
At that rate, it would be unusual for dodos to survive for several decades without another sighting.

### A shorter version

To demonstrate the logic, we did that update the long way, but we can simplify it.

In the likelihood, there is one factor for each waiting time.
If there are $n$ sightings, there are $n$ waits that end with a sighting, which we'll call $x_1$ through $x_n$, and one more, $x_{n+1}$, which ends with the extinction.
So the likelihood is

$$\left(\rho e^{-\rho x_1}\right) \left(\rho e^{-\rho x_2}\right) \cdots \left(\rho e^{-\rho x_n}\right) \left(e^{-\rho x_{n+1}}\right)$$

We can simplify this product in two steps:

* Each wait that ends with a sighting contributes a factor of $\rho$, so together they contribute $\rho^n$.

* When we multiply the exponentials, the exponents add up to $-\rho (x_1 + x_2 + \cdots + x_{n+1})$.
Together, the waits cover the whole period from $S$ to $E$, so their sum is $L$.

So the likelihood is

$$\rho^n e^{-\rho L}$$

It depends on the number of sightings and the length of the period, but not on when the sightings happened within it.

The next step is to eliminate $\rho$.
In the previous version, we did the update with all three parameters, and then added up the posterior probabilities over all values of $\rho$.
Now we'll do it in the other order: add up over the values of $\rho$ first, and then do the update with only $S$ and $E$.
That works because the prior of $\rho$ doesn't depend on $S$ or $E$.

So, for each value of $L$, we multiply the likelihood by the prior of $\rho$ and add up the products.
With a continuous range of values, the sum is an integral.
The density of the log-uniform prior is proportional to $1/\rho$, so the integral is

$$\int_0^\infty \frac{1}{\rho}~\rho^n e^{-\rho L}~d\rho = \int_0^\infty \rho^{n-1} e^{-\rho L}~d\rho$$

To see how the result depends on $L$, we can define $y = \rho L$, which is the expected number of sightings.
Substituting $\rho = y / L$ and $d\rho = dy / L$, we get

$$\frac{1}{L^n} \int_0^\infty y^{n-1} e^{-y}~dy$$

The integral that's left doesn't depend on $L$, so it's a constant, and we can ignore it because we normalize the posterior distribution.
So the likelihood, with $\rho$ eliminated, is proportional to $1/L^n$.

This derivation includes all positive values of $\rho$, but the grid we used runs from 0.001 to 1.
The difference is negligible in this example, because values outside that range are very unlikely, given the data.

There is another way to think about this result: if we know that there were $n$ sightings, and the rate was constant, each of them was equally likely to happen at any time between $S$ and $E$.
So the probability density of each one is $1/L$, which means that the likelihood of all of them is $1/L^n$.

To confirm that the shorter version works, here is the update with only two parameters.

```python
S, E = np.meshgrid(starts, ends, indexing="ij")
L = E - S
n = len(dodo)
likelihood = 1 / L**n

posterior = prior * likelihood
posterior /= posterior.sum()
summarize(ends, posterior.sum(axis=0))
```

The posterior distribution of $E$ is the same, so from here on we can leave out the rate.
This shortcut depends on the prior: if we had chosen a different distribution for $\rho$, the result would not be exactly $1/L^n$.

## What if sightings became rarer?

So far, we have assumed that the rate of sightings was constant until the end, but there are good reasons to doubt it.
If a population shrinks before it disappears, there are fewer animals to see, or to leave fossils.
The dodo sightings look like that: seven of the ten are from the first half of the period, and the last one came 24 years after the one before it.

To allow for a trend, we can let the rate change over time.
If $r(t)$ is the rate at time $t$, we can write it as the product of two parts:

$$r(t) = R~f(t)$$

where $R$ is the expected number of finds between $S$ and $E$, and $f(t)$ describes how they are distributed over time.
(From here on, I'll use "finds" for sightings, fossils and other remains.)
If there are $n$ finds, at times $t_1, t_2, \ldots, t_n$, the likelihood is the product of two factors:

* The probability of getting $n$ finds, which follows a Poisson distribution with mean $R$, and

* The probability density of finding them at those particular times.

Given the number of finds, we can treat their times as independent draws from a distribution with density $f(t)$.
So the density of the first time is $f(t_1)$, the density of the second is $f(t_2)$, and so on, and the density of all $n$ times is the product: $f(t_1)~f(t_2) \cdots f(t_n)$.

As long as our prior for $R$ doesn't depend on the other parameters, the first factor doesn't tell us anything about them, so we can leave it out.
All we need is the second factor.

For $f(t)$, we'll use a model called Adaptive Beta, from [Wang et al. (2016)](https://doi.org/10.1017/pab.2015.37), which has one additional parameter, $\lambda$.
When $\lambda$ is negative, finds become rarer as we approach the end:

$$f(t) = \frac{1 - \lambda}{L} \left( \frac{E - t}{L} \right)^{-\lambda}$$

When $\lambda$ is positive, finds become more common:

$$f(t) = \frac{1 + \lambda}{L} \left( \frac{t - S}{L} \right)^{\lambda}$$

When $\lambda$ is 0, both of them reduce to $1/L$, which is the model with a constant rate.

The following function computes $f(t)$ for given values of $S$, $E$ and $\lambda$, using the first formula if $\lambda$ is negative or 0, and the second if it is positive.

```python
def find_density(t, S, E, lam):
    """Probability density of a find at time t."""
    L = E - S
    if lam <= 0:
        return (1 - lam) / L * ((E - t) / L) ** -lam
    else:
        return (1 + lam) / L * ((t - S) / L) ** lam
```

To show what $\lambda$ means, the following figure plots this density for three values, with time scaled so the range goes from 0 to 1.

```python
xs = np.linspace(0, 1, 201)
for lam, color in [(-2, ORANGE), (0, GRAY), (2, BLUE)]:
    ys = find_density(xs, 0, 1, lam)
    plt.plot(xs, ys, color=color, lw=2, label=f"$\\lambda$ = {lam}")
decorate(xlabel="Time, from start (0) to extinction (1)", ylabel="Density of finds")
```

When $\lambda$ is $-2$, most finds are from the early part of the range, and there are hardly any near the end.
When it is 2, the pattern is reversed.

We don't know $\lambda$, so we'll estimate it along with $S$ and $E$.
For its prior, I'll use a normal distribution with mean 0 and standard deviation 2, so it doesn't favor either direction.
The following function makes the joint prior distribution of all three parameters by multiplying the prior for $S$ and $E$ by the prior for $\lambda$.

```python
from scipy.stats import norm


def make_trend_prior(starts, ends, lams):
    """Joint prior distribution of start, end and trend."""
    trend_prior = norm.pdf(lams, 0, 2) * cell_widths(lams)
    trend_prior /= trend_prior.sum()
    return make_prior(starts, ends)[:, :, None] * trend_prior
```

We'll consider values of $\lambda$ from $-6$ to 6, which is three standard deviations in each direction.

```python
lams = np.linspace(-6, 6, 49)
prior = make_trend_prior(starts, ends, lams)
```

The next function computes the likelihood of the data for each combination of $S$, $E$ and $\lambda$, which is the product of the densities of the finds.
With more parameters and more data, likelihoods can be too small to represent as floating-point numbers, so it adds up the logarithms of the densities instead.

```python
def trend_loglike(ts, starts, ends, lams):
    """Log likelihood of start, end and trend."""
    S, E = np.meshgrid(starts, ends, indexing="ij")
    loglike = np.zeros((len(starts), len(ends), len(lams)))
    for k, lam in enumerate(lams):
        for t in ts:
            loglike[:, :, k] += np.log(find_density(t, S, E, lam))
    return loglike
```

The following function takes a prior distribution and the dates of the finds, and returns the posterior distribution.
The update is the same as before, except that we have to convert from log likelihoods to likelihoods.
Dividing them all by the largest one keeps them from being too small.
It doesn't change the result, because we normalize the posterior distribution anyway.

```python
def update(prior, ts, starts, ends, lams):
    """Posterior distribution of start, end and trend, given the dates of the finds."""
    loglike = trend_loglike(ts, starts, ends, lams)
    likelihood = np.exp(loglike - loglike.max())
    posterior = prior * likelihood
    return posterior / posterior.sum()
```

Now we can update the prior with the dodo sightings and compute the marginal posterior distribution of $E$.

```python
posterior = update(prior, dodo, starts, ends, lams)
dodo_trend = posterior.sum(axis=(0, 2))
```

The following figure shows this distribution along with the one from the model with a constant rate.

```python
plot_density(ends, dodo_constant, color=BLUE, label="Constant rate")
plot_density(ends, dodo_trend, color=ORANGE, label="Rate with a trend")
plt.plot(dodo, np.full(len(dodo), -0.004), "|", color="black", ms=10)
decorate(
    xlabel="Year (tick marks are sightings)",
    ylabel="Posterior density",
    title="When did the dodo go extinct?",
    xlim=[1590, 1850],
    ylim=[-0.008, 0.08],
)
```

If the rate is constant, almost all of the probability is in the first 30 years after the last sighting.
If the rate can change, the distribution has a long tail, which extends past 1800.

Here are the median and 90% credible interval for the model with a trend.

```python
summarize(ends, dodo_trend)
```

The posterior median moves from 1667 to 1693, and the interval is much wider, from 1665 to 1784.
To see why, we can look at the posterior distribution of $\lambda$.

```python
summarize(lams, posterior.sum(axis=(0, 1)), digits=1)
```

The posterior median is -1.6, and almost all of the 90% interval, from -4.0 to 0, is negative, so it's likely that sightings became rarer.
If they did, dodos could have survived for a long time after 1662 without being seen, which is why the estimate is later and less certain.

The results from both models depend on which sightings we believe.
[Mlíkovský (2004)](https://publikace.nm.cz/file/e028389e9b5231a75de23fc3515e6d05/15371/173-2004-Mlikovsky.pdf) argues that people often confused dodos with other birds, so they accept only sightings through 1628.
Their list also includes sightings from 1606 and 1617 that Roberts and Solow leave out.
To see how much difference that makes, I ran the model with a trend again, using their list.

```python
accepted = np.array([1598, 1601, 1602, 1606, 1607, 1611, 1617, 1628, 1628])
starts2 = accepted.min() - np.geomspace(0.05, 1000, 300)[::-1]
ends2 = accepted.max() + np.geomspace(0.05, 2026 - accepted.max(), 400)
prior2 = make_trend_prior(starts2, ends2, lams)
posterior2 = update(prior2, accepted, starts2, ends2, lams)
dodo_accepted = posterior2.sum(axis=(0, 2))
```

The following figure shows the posterior distribution of the extinction date with each list.
The tick marks show the sightings in each list, in matching colors.

```python
plot_density(ends, dodo_trend, color=ORANGE, label="Roberts and Solow's list")
plot_density(ends2, dodo_accepted, color=GREEN, label="Mlíkovský's list")
plt.plot(dodo, np.full(len(dodo), -0.004), "|", color=ORANGE, ms=10)
plt.plot(accepted, np.full(len(accepted), -0.009), "|", color=GREEN, ms=10)
decorate(
    xlabel="Year (tick marks are sightings)",
    ylabel="Posterior density",
    title="Which dodo sightings do we believe?",
    xlim=[1590, 1850],
    ylim=[-0.013, 0.105],
)
```

With Mlíkovský's list, about 80% of the probability is before 1662, the date of the last sighting in the other list.
Here are the median and 90% credible interval.

```python
summarize(ends2, dodo_accepted)
```

The posterior median is 1640, more than 50 years earlier, with a 90% interval from 1629 to 1693.
So deciding which sightings are reliable has a substantial effect on the results.

## Can we trust the intervals?

If a 90% credible interval means what it says, the true date should be in it about 90% of the time.
With real data, we can't check, because we don't know the true date, but we can simulate records where we do.

In each simulation, a species lasts 1,000 years, and we generate 5, 10 or 20 finds, with values of $\lambda$ that make the rate constant (0), or declining moderately ($-1$) or steeply ($-2$).
The following function generates one record.
It chooses random numbers between 0 and 1, and raises them to a power so their distribution has the shape we want (this version works only for constant or declining rates).

```python
def simulate_record(rng, n, lam, length=1000):
    """Dates of n finds from a species that disappears at time 0."""
    return -length * rng.random(n) ** (1 / (1 - lam))
```

The next function takes a posterior distribution and computes a 90% credible interval for the extinction date.
It returns two results: whether the interval contains the true date, which is 0, and how far the late end of the interval is from the last find.

```python
def check_interval(ts, ends, posterior):
    """Whether the 90% interval contains the true date, and how far it extends past the last find."""
    low, high = quantile(ends, posterior.sum(axis=(0, 2)), [0.05, 0.95])
    return low <= 0 <= high, high - ts.max()
```

The next cell runs 400 simulations for each combination of trend and number of finds.
For each record, it computes the posterior distribution with both models, and checks the interval from each one.
It uses the same functions we used with the dodo sightings, but with fewer grid points, so it's fast enough to run many times.
The grid extends in both directions to 50 times the span of the finds, with more points close to them.
To make the model with a constant rate, we use a grid where the only value of $\lambda$ is 0.
It takes about a minute.

```python
sim_lams = np.arange(-6, 6.5, 0.5)

rng = np.random.default_rng(17)
rows = []
for lam in [0, -1, -2]:
    for n in [5, 10, 20]:
        for _ in range(400):
            ts = simulate_record(rng, n, lam)
            steps = np.ptp(ts) * np.geomspace(0.0005, 50, 40)
            starts, ends = ts.min() - steps[::-1], ts.max() + steps

            prior = make_prior(starts, ends)[:, :, None]
            posterior = update(prior, ts, starts, ends, [0])
            rows.append(("Constant rate", lam, n, *check_interval(ts, ends, posterior)))

            prior = make_trend_prior(starts, ends, sim_lams)
            posterior = update(prior, ts, starts, ends, sim_lams)
            rows.append(("Rate with a trend", lam, n, *check_interval(ts, ends, posterior)))

sims = pd.DataFrame(rows, columns=["model", "trend", "finds", "correct", "margin"])
```

The following table shows how often the interval contains the true date, as a percentage.

```python
coverage = sims.pivot_table(
    index=["trend", "finds"], columns="model", values="correct", sort=False
) * 100
coverage.round().astype(int)
```

Even if a model works as it should, these percentages won't all be 90%, for two reasons.

* The model with a trend starts with a prior distribution of $\lambda$.
  If we chose a different $\lambda$ from that distribution for each simulation, the intervals should contain the true date about 90% of the time, averaged over all of them.
  But in each row of the table, $\lambda$ is the same in every simulation, so the percentage can be above 90% for some values of $\lambda$ and below it for others.

* With only 400 simulations in each row, the percentages could be off by a few points, just by chance.

But if the percentage is much lower than 90%, we can't trust the interval.

To make the pattern easier to see, the following figure shows the same results.
The dashed line is at 90%.

```python
titles = {0: "Constant rate", -1: "Moderate decline", -2: "Steep decline"}
colors = {"Constant rate": BLUE, "Rate with a trend": ORANGE}

fig, axes = plt.subplots(1, 3, figsize=(9, 3.5), sharey=True)
for ax, (lam, title) in zip(axes, titles.items()):
    ax.axhline(90, color=GRAY, lw=1, ls="--")
    for model, color in colors.items():
        ax.plot(coverage.loc[lam, model], "o-", color=color, lw=2, label=model)
    ax.set(title=title, xlabel="Number of finds", xticks=[5, 10, 20], ylim=[0, 103])
    ax.spines[["top", "right"]].set_visible(False)

axes[0].set_ylabel("Interval contains true date (%)")
axes[0].legend(title="Model", frameon=False, loc="lower left")
plt.tight_layout()
```

When the rate is constant, both models work.
When the rate decreases, the model with a constant rate fails badly, and it gets worse with more data: with a steep decline and 20 finds, the interval contains the true date only 8% of the time.
More finds make the interval narrower, but they don't move it to the right place.
The model with a trend is right between 86% and 97% of the time in every case.

The price of a more reliable interval is width.
The following table shows how far the late end of the interval is from the last find, in years, for the typical simulation.

```python
margin = sims.pivot_table(
    index=["trend", "finds"], columns="model", values="margin", aggfunc="median", sort=False
)
margin.round(-1).astype(int)
```

When the rate is constant, the model with a trend puts the late end 2.6 to 4.0 times as far from the last find as the model with a constant rate does.

This test is generous to the model with a trend, because the simulated declines have exactly the shape it assumes.
If finds became rarer in some other way, it might not do as well.

## The mammoths of St. Paul Island

Now let's apply both models to a different kind of data: the remains of animals, rather than sightings of live ones.
St. Paul Island, in the Bering Sea, was once part of the land bridge between Asia and North America.
Rising seas cut it off about 14,000 years ago, isolating a population of woolly mammoths that survived for thousands of years after mammoths disappeared from the mainland.

Graham et al. (2016) [compiled radiocarbon dates](https://doi.org/10.1073/pnas.1604903113) for 16 finds of mammoth remains on the island.
Radiocarbon ages are not the same as calendar dates, because the amount of radioactive carbon in the atmosphere has changed over time, so I converted them using a standard calibration curve ([Reimer et al., 2020](https://doi.org/10.1017/RDC.2020.41)).
The following array contains the median estimate for each find, rounded to the nearest 10 years.
The dates are in years before 1950, which is the convention for radiocarbon dates, written as negative numbers so time runs forward.

```python
mammoths = np.array(
    [-9400, -9170, -8870, -8560, -8400, -7970, -7370, -7100,
     -6780, -6510, -6500, -6240, -5960, -5830, -5800, -5530]
)
```

These dates are uncertain by about 50 years, on average, but we'll take them as exact.
I also tried a version of the model that includes the uncertainty of the dates, which is more complicated and not shown here, but it makes little difference: with a trend, it moves the late end of the interval by about 100 years.

The grid allows extinction dates up to 1787, when people first reached the island, which is -163 on this scale.

```python
starts = mammoths.min() - np.geomspace(0.05, 10000, 300)[::-1]
ends = mammoths.max() + np.geomspace(0.05, -163 - mammoths.max(), 400)
```

Now we can do the update with both models.

```python
prior = make_prior(starts, ends)[:, :, None]
posterior = update(prior, mammoths, starts, ends, [0])
mammoth_constant = posterior.sum(axis=(0, 2))

prior = make_trend_prior(starts, ends, lams)
posterior = update(prior, mammoths, starts, ends, lams)
mammoth_trend = posterior.sum(axis=(0, 2))
```

The following figure shows the posterior distributions of the extinction date.

```python
plot_density(ends, mammoth_constant, color=BLUE, label="Constant rate")
plot_density(ends, mammoth_trend, color=ORANGE, label="Rate with a trend")
plt.plot(mammoths, np.full(len(mammoths), -0.0002), "|", color="black", ms=10)
decorate(
    xlabel="Years relative to 1950 (tick marks are finds)",
    ylabel="Posterior density",
    title="When did the St. Paul mammoths go extinct?",
    xlim=[-9600, -3500],
    ylim=[-0.0004, 0.0062],
)
```

The distribution from the model with a trend has a longer tail, as it did in the previous example.

Here are the median and 90% credible interval for the model with a constant rate and then the model with a trend.
With `digits=-1`, the results are rounded to the nearest 10 years, like the dates.

```python
summarize(ends, mammoth_constant, digits=-1)
summarize(ends, mammoth_trend, digits=-1)
```

For this example, allowing for a trend makes little difference.
The median moves from 5,350 to 5,390 years ago, which is a small change for finds that span almost 4,000 years.
Also, it moves *earlier*.
To see why, let's look at the posterior distribution of $\lambda$.

```python
summarize(lams, posterior.sum(axis=(0, 1)), digits=1)
```

For the dodo, almost all of the interval was negative, so it's likely that sightings became rarer.
For the mammoths, most of it is positive, so there is no sign that finds became rarer before the end.
That doesn't mean the population was growing: older remains have had more time to be destroyed, so we would expect to find fewer of them.

For the mammoths, there is also separate evidence about when they disappeared.
In a sediment core from a lake on the island, Graham et al. found mammoth DNA until about 5,650 years ago, plus or minus 80 years, and none after that.

The two kinds of evidence are close, but they don't quite agree, because the most recent find is about 100 years later than the last DNA.
A difference that small is not surprising, given the uncertainty of both dates, and mammoths might have lived on other parts of the island after they stopped visiting the lake.

The lake is most useful for the other end of the interval.
Based on the finds alone, mammoths could have survived for another thousand years without leaving a find.
But if they had, we would expect some of their DNA in the later layers of the lake, so the late end of the interval is much less plausible than it looks here.

## What the models leave out

Both models are simple, so there are at least three ways they could mislead us.

* They assume that the rate of finds is constant, or that it changes steadily in one direction.
But finds can stop for a while and start again.
For example, the Dutch settlement on Mauritius was [interrupted from 1658 to 1664](https://doi.org/10.3390/quat3010004), so for part of the time around the last sighting of a dodo, there were few people there to see one.
If a silence means that no one was looking, it is weaker evidence of extinction.

* They assume that the finds are independent.
If two bones are from the same animal, or two sightings are from the same voyage, we have less information than it seems.

* They assume that every find is real.
As we saw with the dodo, doubts about a few sightings can change the answer by decades.

## Summary

* The last find is a poor estimate of when a species disappeared.
If the rate of finds is constant until the end, we can estimate how much later the extinction was from the number of finds and the time they span.
The result is a posterior distribution, which contains a probability for every possible date.

* If finds become rarer before the end, intervals based on a constant rate are often wrong, and more data makes them worse.
A model that estimates the trend is more reliable, but its intervals are much wider.

* The dodo probably disappeared a few years after the last sighting if sightings happened at a constant rate, or a few decades after if they became rarer.
But the answer depends just as much on which sightings we believe.

* The mammoths of St. Paul Island probably disappeared about 5,400 years ago, according to both models.
Based on the finds alone, it could have been more than 1,000 years later, but the DNA from the lake makes that less plausible.

## Prior work

Strauss and Sadler (1989) [presented a Bayesian version](https://doi.org/10.1007/BF00897326) of the model with a constant rate, with a different prior.

The model with a trend is the Adaptive Beta method of [Wang, Everson, Zhou, Park and Chudzicki (2016)](https://doi.org/10.1017/pab.2015.37).

If you would like to know about other ways to solve this problem, Wang and Marshall (2016) [review them](https://doi.org/10.1098/rsbl.2015.0989).

Copyright 2026 Allen Downey

Text license: [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)

Code license: [MIT](https://opensource.org/licenses/MIT)
