---
title: Estimating abundance is hard
description: >-
  If you visit a set of sites several times and record only whether you
  detected a species, can you estimate how many animals there are? The
  Royle-Nichols model, as a hierarchical model in PyMC.
---

# Estimating abundance is hard

*Summary: If you visit a set of sites several times and record only whether you detected a species, you can estimate how many individuals there are -- if you are willing to make some assumptions. Here's how it works, with an implementation in PyMC.*

I've added a new example to the online version of *Think Bayes*: [Estimating Abundance from Detections](https://allendowney.github.io/ThinkBayes2/abundance.html).
This article explains the method and shows one way to implement it in PyMC.

This example is part of [*Think Bayes*, second edition](https://greenteapress.com/wp/think-bayes/?from=blog-abundance), which you can read online for free or order from [Bookshop.org](https://bookshop.org/a/98697/9781492089469) or [Amazon](https://amzn.to/334eqGo) (affiliate links).

## Background

I started working on this in 2023, when I was working on the Zamba project at DrivenData.
Zamba uses machine learning to identify species in videos from camera traps -- for example, [takahē in New Zealand](https://blog.drivendata.org/blog/zamba-find-takahe).
Once you can tell which species appear in a video, a natural next question is how many animals there are.
Detections alone don't answer that question: a camera that records a species ten times might have seen one animal ten times or ten animals once.

I'm coming back to it now for two reasons.
First, the samplers in PyMC are better now -- including [nutpie](https://github.com/pymc-devs/nutpie), a fast implementation of the NUTS sampler.
Second, with AI tools, I was able to develop and test several versions of the model quickly: a grid algorithm, a hierarchical model, and four ways of writing a marginalized model.

## The model

Suppose we visit each of $R$ sites $T$ times, and on each visit we record whether we detected the species.
For each site, the data is $y$, the number of visits with a detection.

The model I'll use is from Royle and Nichols, ["Estimating abundance from repeated presence–absence data or point counts"](https://doi.org/10.1890/0012-9658(2003)084[0777:EAFRPA]2.0.CO;2) (*Ecology*, 2003).
It makes three assumptions:

* The number of individuals at each site, $N$, follows a Poisson distribution with mean $\lambda$, the same for all sites, and the sites are independent.

* The number of individuals at each site doesn't change over the course of the survey.

* On each visit, each individual is detected with probability $r$, independently of the others and of other visits.

We detect the species on a visit if we detect at least one individual, so the probability of a detection is

$$p = 1 - (1 - r)^N$$

The more birds there are, the more likely we are to detect at least one.
Given $N$, the number of detections follows a binomial distribution with parameters $T$ and $p$.

As an example, suppose the mean number of birds per site is 0.5, and each bird is detected with probability 0.2 on each visit.
Here's the distribution of the number of detections in 11 visits.

```{figure} figs/abundance_detections.png
:name: abundance-detections
:width: 80%

Distribution of the number of detections in 11 visits, with $\lambda = 0.5$ and $r = 0.2$.
```

More than half of the sites have no detections -- some because they have no birds and some because we missed the birds that were there.
Separating those two kinds of zeros is the central problem.

## Why visit more than once?

With a single visit, the probability of no detection at a site turns out to be $e^{-\lambda r}$, so the data depend on $\lambda$ and $r$ only through their product.
That means we can't distinguish between a large number of birds that are hard to detect and a small number of birds that are easy to detect.

But with repeated visits, we can.
If there are many birds that are hard to detect, we expect more sites with detections on some visits and not others.
If there are a few birds that are easy to detect, we expect more sites with detections on most visits or none.
So the shape of the distribution of detections carries information about $\lambda$ and $r$ separately.

To see the difference, I simulated 50 sites with $\lambda = 0.55$ and $r = 0.18$, visited each one once and eleven times, and computed the posterior distribution of the parameters.

```{figure} figs/abundance_ridge.png
:name: abundance-ridge
:width: 100%

Posterior distributions of $\lambda$ and $r$ from simulated data, with one visit (left) and eleven visits (right).
The dotted line shows where $\lambda r$ equals its true value.
```

With one visit, the posterior distribution follows curves where $\lambda r$ is constant: the data rule out combinations where the product is too big, but along each curve they can't tell the difference.
With eleven visits, the posterior is concentrated near the true values.
Repeated visits make it possible to estimate abundance.

## The catbird data

As an example, I'll use the data from Royle and Nichols, who analyzed detections of gray catbirds along one route of the North American Breeding Bird Survey in New Hampshire in 1991.
The sites are 50 stops along the route, each surveyed 11 times by the same observer.
Here's the number of sites where catbirds were detected on 0 to 11 visits.

```python
num_visits = 11
freqs = np.array([31, 5, 5, 5, 2, 0, 1, 1, 0, 0, 0, 0])
```

Catbirds were detected at 19 of the 50 sites, never more than 7 times.

## A hierarchical model in PyMC

With PyMC, we can write the model almost exactly as I described it, with an unknown number of birds at each site.

```python
import pymc as pm

ys = np.repeat(np.arange(len(freqs)), freqs)

with pm.Model() as model:
    r = pm.Uniform('r', 0, 0.5)
    lam = pm.Uniform('lam', 0, 3)
    n = pm.Poisson('n', mu=lam, shape=len(ys))
    p = 1 - (1 - r) ** n
    y = pm.Binomial('y', n=num_visits, p=p, observed=ys)
    total = pm.Deterministic('total', n.sum())
```

`ys` contains the number of detections at each of the 50 sites, and `n` is the unknown number of birds at each site.
`total` adds them up, so we get the posterior distribution of the total number of birds at the 50 sites.

```{figure} figs/abundance_model_graph.svg
:name: abundance-model-graph
:width: 60%

The structure of the model, drawn by `pm.model_to_graphviz`.
```

The model has 50 discrete variables, one for each site.
PyMC can't sample discrete variables with NUTS, so it uses a Metropolis sampler for them, which is not very efficient.
But it works.

```python
with model:
    idata = pm.sample(2000, tune=2000, random_seed=17)
```

On my laptop, sampling takes about 6 seconds.
The posterior mean of $\lambda$ is 0.59 birds per site, with an 89% credible interval from 0.39 to 0.84.
The posterior mean of $r$ is 0.18, with an 89% credible interval from 0.12 to 0.23.
These results are consistent with the maximum likelihood estimates in the Royle and Nichols paper, $\hat\lambda = 0.546$ and $\hat r = 0.179$.

Because the model includes the number of birds at each site, we also get their posterior distributions directly.
For example, here's the posterior distribution of $n$ for a site with 4 detections.

```{figure} figs/abundance_n4.png
:name: abundance-n4
:width: 80%

Posterior distribution of the number of birds at a site with 4 detections.
The dots are from the PyMC samples; the line is from a grid algorithm in the notebook.
```

At a site with 4 detections, there is probably one bird or two, rarely more.

Catbirds were detected at 19 sites, so under the assumptions of the model, there are at least 19 birds at these sites.
The posterior mean of the total is 28.5, with an 89% credible interval from 22 to 38.

## More in the notebook

The [complete notebook](https://allendowney.github.io/ThinkBayes2/abundance.html) also shows:

* A grid algorithm that replicates the maximum likelihood estimates in the paper and computes the posterior distribution of the parameters.

* A marginalized version of the model in PyMC, which sums over the number of birds at each site, so the only parameters left are continuous.
It yields about 100 times as many effective samples per second as the hierarchical model.

* A demonstration of the failure mode when the assumptions of the model are wrong.

That last point is important.
In this model, the only reason some sites are easier to detect than others is that they have more birds.
If detection varies from site to site for other reasons -- like vegetation, noise, or the behavior of the birds -- the model will read that variation as abundance.
In the notebook, I simulate a world where every site has exactly one bird, but the probability of detecting it varies, and the model estimates about 2.5 birds per site.

You can [read the notebook online](https://allendowney.github.io/ThinkBayes2/abundance.html) or [run it on Colab](https://colab.research.google.com/github/AllenDowney/ThinkBayes2/blob/master/examples/abundance.ipynb).
