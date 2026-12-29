---
title: The Cauchy distribution is expensive to sample
description: >-
  A replication of Michael Betancourt's case study on sampling from the Cauchy
  distribution with MCMC, using PyMC and nutpie: the direct implementation
  works, but three reparameterizations are about 100 times more efficient.
---

# The Cauchy distribution is expensive to sample

*Summary: Sampling from a Cauchy distribution with MCMC works if you write it directly, but it's slow. Writing the same distribution a different way makes it about 100 times more efficient. I replicated a 2018 case study by Michael Betancourt with PyMC and nutpie; the main results hold up.*

In 2018, Michael Betancourt wrote a case study called [Fitting The Cauchy Distribution](https://betanalpha.github.io/assets/case_studies/fitting_the_cauchy.html), which shows why the Cauchy distribution is hard to sample with Markov chain Monte Carlo (MCMC) and how to make it easier.

Betancourt used Stan.
I wanted to know whether his results hold with PyMC and [nutpie](https://github.com/pymc-devs/nutpie), a newer, fast implementation of the algorithm Stan uses, so I replicated the case study in a Jupyter notebook.
This article summarizes what I found.

You can [read the notebook online](https://allendowney.github.io/ProbablyOverthinkingBlog/sampling_the_cauchy.html) or [run it on Colab](https://colab.research.google.com/github/AllenDowney/ProbablyOverthinkingBlog/blob/main/notebooks/sampling_the_cauchy.ipynb).

## Why the Cauchy distribution?

The Cauchy distribution looks a lot like a normal distribution, but its tails are so heavy that its mean and variance are undefined.
The following figure compares the quantile functions of the standard Cauchy and standard normal distributions.

```{figure} figs/cauchy_quantiles.png
:name: cauchy-quantiles
:width: 80%

Quantile functions of the standard Cauchy and standard normal distributions.
```

Near the middle, the two curves are similar, but near the ends the Cauchy curve is much steeper: it climbs far above the normal curve near 1 and drops far below it near 0.
To contain 95% of the probability, an interval centered on 0 has to be about 6.5 times wider for the Cauchy than for the normal; to contain 99%, it has to be about 25 times wider.

You might not sample from a Cauchy distribution on purpose, but heavy tails like these show up in real models.
For example, a Cauchy or half-Cauchy distribution is often used as a prior for a parameter like a scale, and if the data don't say much about that parameter, the posterior distribution inherits the heavy tails of the prior.

To study the effect of heavy tails in isolation, the case study uses no data at all: the goal is to sample from a standard Cauchy distribution, where we know the right answer and can check the results.

## Why heavy tails are expensive

Stan and PyMC use Hamiltonian Monte Carlo (HMC), which explores a distribution by simulating trajectories, a sequence of small steps that each require computing the gradient of the log density.
The No-U-Turn Sampler (NUTS), the version of HMC that both use, chooses the length of each trajectory as it goes: it keeps doubling the trajectory until it starts to turn back on itself, up to a maximum number of doublings.

When a trajectory goes far into the tails of a Cauchy distribution, it has to be very long before it turns back.
Out in the tails, the density is nearly flat, so there is little to pull the trajectory back toward the middle.
NUTS can handle that, as long as the maximum number of doublings is high enough, but some iterations take thousands of steps or more.

## Four ways to write a Cauchy distribution

The case study compares four ways to write a model with 50 independent standard Cauchy variables.

The most straightforward implementation looks like this:

```python
with pm.Model() as model_nom:
    x = pm.Cauchy("x", 0, 1, shape=50)
```

The other three implementations write the Cauchy variables as a function of other variables that are easier to sample.

The first alternative divides a standard normal variable by the square root of a gamma variable with shape and rate 1/2.
That's the construction of Student's t distribution with one degree of freedom, which is the Cauchy distribution.

```python
with pm.Model() as model_1:
    x_a = pm.Normal("x_a", 0, 1, shape=50)
    x_b = pm.Gamma("x_b", alpha=0.5, beta=0.5, shape=50)
    x = pm.Deterministic("x", x_a / pm.math.sqrt(x_b))
```

The second alternative multiplies a standard normal variable by the square root of an inverse gamma variable.
This is equivalent to the first alternative, but Betancourt argues that a multiplication is cheaper to compute than a division.

```python
with pm.Model() as model_2:
    x_a = pm.Normal("x_a", 0, 1, shape=50)
    x_b = pm.InverseGamma("x_b", alpha=0.5, beta=0.5, shape=50)
    x = pm.Deterministic("x", x_a * pm.math.sqrt(x_b))
```

The third alternative applies the inverse CDF of the Cauchy distribution, $\tan(\pi(u - 1/2))$, to a uniform variable, `u`.

```python
with pm.Model() as model_3:
    u = pm.Uniform("u", 0, 1, shape=50)
    x = pm.Deterministic("x", pm.math.tan(np.pi * (u - 0.5)))
```

The alternatives have more parameters, or more computation per step, but they are easier to sample.
PyMC samples positive parameters like `x_b` on a log scale, and uniform parameters like `u` on a logit scale, and on those scales the distributions of the parameters have light tails, so the trajectories can be short.

So the question is whether the improved sampling makes up for the additional variables and arithmetic.

## Results

To compare the four implementations, I ran them with nutpie, using 4 chains with 1,000 tuning (warm-up) iterations and 10,000 draws each.
As in the case study, I allowed up to 20 doublings for the direct implementation, far more than the default, 10.
For each run, I checked: does it pass the standard diagnostics, does it recover the right distribution, and how much does it cost?

All four implementations pass the standard diagnostics for HMC: none of the trajectories breaks down numerically, and the chains agree with each other.

But for the direct implementation, two diagnostics are close to their warning thresholds: one that measures how well the sampler moves between the tails and the middle, and the number of effective samples per iteration.
So the sampler works, but it's struggling.

All four also recover the distribution.
To check, I estimated the 5th, 50th and 95th percentiles of each of the 50 variables and compared them with the true values.
Here are the results from the direct implementation and from the second alternative.

```{figure} figs/cauchy_percentiles_direct.png
:name: cauchy-percentiles-direct
:width: 80%

Estimated percentiles of 50 Cauchy variables, from the direct implementation. The vertical lines show the true values.
```

```{figure} figs/cauchy_percentiles_alt2.png
:name: cauchy-percentiles-alt2
:width: 80%

Estimated percentiles of 50 Cauchy variables, from the second alternative.
```

Both are centered on the true values, but the estimates from the direct implementation are more spread out, and one estimate of the 5th percentile is near $-9$, compared to the true value, $-6.3$.

The big difference is the cost.
The following figure shows the distribution of the number of steps per iteration for each implementation.
Each step requires one evaluation of the gradient, so the number of steps is a good measure of the work each iteration does.

```{figure} figs/cauchy_gradient_bands.png
:name: cauchy-gradient-bands
:width: 80%

Distribution of gradient evaluations per iteration. The bands show the 10th to 90th percentiles, in steps of 10; the line shows the median.
```

For the direct implementation, the median is 191 steps per iteration, and the number varies a lot: the longest trajectory took about 119,000 steps, and the 10% of iterations with the most steps account for about half of the total.
The first two alternatives take 15 steps in nearly every iteration, and the third takes 7.

As a result, the alternatives are much more efficient.
To compare them, I divided the effective sample size (ESS), which is the number of independent draws that would be as precise as the MCMC draws, by the time it took to generate the sample.
The direct implementation yields about 330 effective samples per second; the alternatives yield 27,000 to 35,000 -- about 100 times more.

That factor of 100 is bigger than the difference in the median number of steps, for two reasons.
First, because of the long trajectories, the direct implementation takes about 400 steps per iteration on average, compared with 15 for the first two alternatives.
Second, each of its draws is worth less: from the same number of draws, it yields about a quarter as many effective samples.

## What's different

Most of the results here are consistent with the results of the original case study, with two small differences:

* In the original, the second alternative was almost twice as fast as the first, which supports the argument that multiplication is cheaper than division.
With nutpie, we don't see a difference: when I ran each of them several times, the results overlapped.
So with nutpie, there's no reason to prefer one over the other.

* And in the case study, the third alternative took the fewest steps but was less efficient than the second, because the tangent is expensive to compute.
With nutpie, it also takes the fewest steps, and it's a little less efficient than the others, but for a different reason: from the same number of draws, it yields fewer effective samples.

## Does it matter?

As Betancourt says in his conclusion, these alternatives might not matter much in practice.
A Cauchy prior doesn't always lead to a posterior with heavy tails, because even a little data can rule out the extreme values.
But when the posterior does have heavy tails, the direct implementation can be slow, and a different way of writing the same model can make it about 100 times faster.

How would you know?
If your model has a Cauchy or half-Cauchy prior and the sampler reports that some iterations reached the maximum tree depth, or the number of steps per iteration varies a lot, heavy tails are a likely suspect.
In that case, writing the prior as in the second alternative is a simple fix.
The notebook shows how to do it for a half-Cauchy prior.

## More in the notebook

The [notebook](https://allendowney.github.io/ProbablyOverthinkingBlog/sampling_the_cauchy.html) also includes:

* Definitions of the diagnostics, including a diagnostic for heavy tails that Betancourt developed for the case study.
  Since then, he has updated the code and the recommended practices; the notebook uses the current version of this diagnostic, from his [mcmc_diagnostics](https://github.com/betanalpha/mcmc_diagnostics) repository, without a step that drops some values before fitting.

* Plots of the geometry of each alternative, which show why they are easier to sample.

* The same comparison for the half-Cauchy distribution.

* Two small problems in the original code, which don't change the conclusions of the case study.

You can [read the notebook online](https://allendowney.github.io/ProbablyOverthinkingBlog/sampling_the_cauchy.html) or [run it on Colab](https://colab.research.google.com/github/AllenDowney/ProbablyOverthinkingBlog/blob/main/notebooks/sampling_the_cauchy.ipynb).
