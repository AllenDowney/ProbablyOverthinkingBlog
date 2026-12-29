---
title: When did the dodo go extinct?
description: >-
  The last recorded sighting of a dodo was in 1662, but the last sighting is
  probably not the last dodo. How much longer could they have survived? And
  what can the same method tell us about the last mammoths in Alaska?
---

# When did the dodo go extinct?

*Summary: The last recorded sighting of a dodo was in 1662. If people had been seeing dodos at a steady rate, they were probably gone within 20 years. But if sightings were becoming rarer, dodos might have survived for decades, possibly into the 1700s.*

The dodo was a flightless bird that lived on the island of Mauritius, in the Indian Ocean.
Dutch sailors reported seeing it in 1598, and within a century or so it was extinct.
But when, exactly?

The last recorded sighting was in 1662, but it would be a remarkable coincidence if someone happened to see -- and record the sighting of -- the very last dodo.
More likely, a few of them lived on for a while, and either no one saw them or no one reported it.
So the date of the last sighting is almost certainly too early.

The question is, by how much?
To find out, we'll use a sequence of Bayesian models, starting simple and working our way up.

## Ten sightings

Roberts and Solow (2003) [compiled ten recorded sightings](https://doi.org/10.1038/426245a), in these years:

> 1598, 1601, 1602, 1607, 1611, 1628, 1628, 1631, 1638, 1662

If we want to know how long dodos survived after 1662, the gaps between these sightings are a clue.
Suppose you have a friend who calls about once a week, and you haven't heard from them for a month.
You might start to worry.
But if they call once a year, a month of silence means nothing.

In the same way, if people reported a dodo every few years, and then the reports stopped, it wouldn't take many years of silence to convince us that the dodos were gone.
If reports were rare to begin with, we would have to wait longer to be sure.

To make this idea precise, we need a model of how sightings come about.
We'll start with a simple one, which I'll call the constant-rate model: as long as there were dodos, people reported them at random times, at the same average rate from beginning to end.

We don't know what that rate was, or when dodos disappeared, but we can use the sightings to estimate both.
Under this model, there was about one sighting every 8 years.
And at that rate, it's unlikely that dodos survived for long after 1662 without another one.

Here is the posterior distribution of the extinction date.
Details of the model and its implementation are in [this supporting notebook](https://github.com/AllenDowney/ProbablyOverthinkingBlog/blob/main/notebooks/extinction.ipynb).

```{figure} figs/extinction_dodo_constant.png
:name: extinction-dodo-constant
:width: 90%

Posterior distribution of the extinction date, according to the constant-rate model.
The tick marks at the bottom show the years with sightings.
```

The most likely dates are right after the last sighting, and later dates are less and less likely.
The posterior median is 1667, and the 90% credible interval is from 1662 to 1687.

So that's one answer: the last dodo probably died within 20 years of the last sighting.
But there's a problem with this model.

## What if sightings became rarer?

Species don't usually go from thriving to extinct overnight.
As the population shrinks, there are fewer animals to see, so we should expect sightings to become rarer.

And the dodo sightings look like that.
Seven of the ten are from the first half of the period, and the last one came 24 years after the one before it.

To allow for that possibility, I tested a second model, based on [a method developed by Wang and colleagues](https://doi.org/10.1017/pab.2015.37).
In this one, which I'll call the trend model, the rate of sightings can increase or decrease over time.
We don't have to decide in advance which it is, because we can estimate the trend along with everything else.

The following figure shows the posterior distributions from both models (details in the notebook).

```{figure} figs/extinction_dodo.png
:name: extinction-dodo
:width: 90%

When the dodo went extinct, according to the constant-rate model (blue) and the trend model (orange).
```

With the constant-rate model, almost all of the probability is in the first 30 years after the last sighting.
With the trend model, the distribution is much more spread out, with a long tail that extends past 1800.
The posterior median moves from 1667 to 1693, and the 90% credible interval is much wider, from 1665 to 1784.

The reason for the difference is that sightings probably did become rarer: according to the trend model, the chance is about 94%.
And if they did, a long silence is less surprising, so dodos could have survived longer without being seen.

## Which sightings do we believe?

So far we've taken the ten sightings at face value, but not everyone does.
[Mlíkovský (2004)](https://publikace.nm.cz/file/e028389e9b5231a75de23fc3515e6d05/15371/173-2004-Mlikovsky.pdf) argues that some reports of dodos were really about other birds, so they accept only sightings through 1628.
Their list also includes two sightings that Roberts and Solow leave out, from 1606 and 1617.

To see how much difference that makes, I ran the trend model again with Mlíkovský's list.

```{figure} figs/extinction_dodo_lists.png
:name: extinction-dodo-lists
:width: 90%

When the dodo went extinct, based on two lists of sightings, using the trend model.
The tick marks show the sightings in each list.
```

With Mlíkovský's list, the distribution starts in 1628 and drops off quickly, so most of the probability is before 1662, when the other distribution starts.
The posterior median is 1640, more than 50 years earlier than with the other list, and the 90% credible interval is from 1629 to 1693.

So the answer depends on the model, but it depends at least as much on which sightings we believe.
Statistics can help with the first problem, but the second is a job for historians.

## Can we trust the intervals?

If I say there's a 90% chance that the extinction was in a particular interval, you might wonder whether I'm right 90% of the time.
With the dodo, we can't check, because we don't know the right answer.

But we can invent a species where we do.
I simulated a species that lasted for 1,000 years, and generated 5, 10 or 20 sightings at random.
In some simulations the rate of sightings was constant.
In others it declined to zero by the time of the extinction, either moderately or steeply.
With a moderate decline, the rate is down to half of its initial value halfway through; with a steep decline, it's down to a quarter.
Then I gave the sightings to both models and checked whether the intervals they produced contained the true date.
I did that 400 times for each combination.

```{figure} figs/extinction_coverage.png
:name: extinction-coverage
:width: 100%

How often the 90% credible interval contains the true extinction date, in simulations where the rate of sightings is constant (left), declines moderately (center) or declines steeply (right).
The dashed line is at 90%.
```

When the rate is constant, the intervals from both models are right close to 90% of the time.
But when sightings become rarer, the constant-rate model fails badly, and having more data makes it worse.
With a steep decline and 20 sightings, its interval contains the true date only 8% of the time.

It might seem strange that more data makes things worse.
The reason is that with more data the intervals get narrower, but they are still in the wrong place.
If you use the wrong model, more data can make you more certain of the wrong answer.

The trend model does much better: its intervals contain the true date between 86% and 97% of the time.
The price is that they are wider.
Even when the rate is constant, they typically extend 2.6 to 4 times as far past the last sighting as the intervals from the constant-rate model, depending on the number of sightings.

One caution: the trend model has an advantage in this test, because the declines I simulated have exactly the shape it assumes.
With real data, it might not do as well.

## The last mammoths in Alaska

The same method works with animal remains.
Most woolly mammoths were gone by about 10,000 years ago, but a few populations survived on islands.
One of them was on St. Paul Island, in the Bering Sea, which was cut off from the mainland by rising seas about 14,000 years ago.

Graham and colleagues (2016) [compiled radiocarbon dates](https://doi.org/10.1073/pnas.1604903113) for 16 finds of mammoth remains from the island.
The oldest is from about 9,400 years ago, and the most recent is from about 5,530 years ago.
So when did the last one die?

```{figure} figs/extinction_mammoths.png
:name: extinction-mammoths
:width: 90%

When the mammoths of St. Paul Island went extinct, according to both models.
Dates are in years before 1950, shown as negative numbers.
The tick marks show the 16 finds.
```

The two distributions are nearly the same: both are highest right after the most recent find, and drop off over the next thousand years.
With the constant-rate model, the posterior median is about 5,350 years ago; with the trend model, it's about 5,390 years ago.

For the dodo, the choice of model made a big difference.
For the mammoths it doesn't, because there is no sign that the finds became rarer.
If anything, they became more common.
That doesn't mean there were more and more mammoths: older remains have had more time to be destroyed, so we should expect to find fewer of them.

Based on the finds alone, the mammoths could have survived for another thousand years: the 90% credible interval from the trend model extends to 4,340 years ago.
But in this case we have another source of evidence.
Graham and colleagues also found mammoth DNA in the sediment at the bottom of a lake on the island.
It appears in layers up to about 5,650 years ago, and not after that.
That's about 100 years before the most recent find, so the DNA record is not perfect: the dates are uncertain, and the last mammoths might have stopped visiting that lake.
But if mammoths had lived on the island for another thousand years, we would expect to see their DNA in some of the later layers, so the latest dates in the interval are not as likely as the finds alone suggest.

## What we know and what we don't

When we ask when a species went extinct, the date of the last sighting or the last fossil is a bad answer, because it is almost certainly too early.
We can do better by using the whole record, not just the end of it.

But the answer depends on assumptions.
If we assume that the rate of sightings was constant, we get an answer that is precise and, if the assumption is wrong, misleading.
If we allow for the possibility of a decline, we get an answer that is less precise and more trustworthy.

For the dodo, I believe the trend model, because it's more plausible that sightings became rarer.
So if you accept the list of ten sightings, there's about a 2 in 3 chance that dodos were still around 20 years after 1662, somewhere on Mauritius, with no one writing it down.

## More details

If you would like to see how the models work, [the details are in this notebook](https://github.com/AllenDowney/ProbablyOverthinkingBlog/blob/main/notebooks/extinction.ipynb), which you can [run on Colab](https://colab.research.google.com/github/AllenDowney/ProbablyOverthinkingBlog/blob/main/notebooks/extinction.ipynb).

And if you would like to learn how to solve problems like this, you might like [*Think Bayes*](https://greenteapress.com/wp/think-bayes/?from=blog-extinction), which you can read online for free or order from [Bookshop.org](https://bookshop.org/a/98697/9781492089469) or [Amazon](https://amzn.to/334eqGo) (affiliate links).
