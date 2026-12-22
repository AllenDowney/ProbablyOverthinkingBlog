---
title: "Beyond Trend Lines: My PyData Global Talk"
description: >-
  A talk at PyData Global 2026 about Bayesian period–cohort models in PyMC: how to tell whether a change in public opinion comes from people changing their minds or from generational replacement.
---

# Beyond Trend Lines: My PyData Global Talk

On December 10 I gave a talk at PyData Global 2026, "Beyond Trend Lines: Bayesian Period–Cohort Models with PyMC."

Here's the [abstract from the conference site](https://pretalx.com/pydata-global-2026/talk/8EPHAH/):

> Many datasets measure changing populations with repeated cross-sectional samples.
> When we see a trend in data like that, the cause could be generational replacement, people changing their minds, or both.
> Bayesian period–cohort models let us estimate these effects separately—and quantify uncertainty in the results.
>
> This talk presents a practical process for developing Bayesian models in PyMC, starting with logistic regression and including first- and second-order random walks, period–cohort models, and overdispersion.
> At each step we ask what the model assumes and how those assumptions shape predictions.
> As an example, we'll explore data from the General Social Survey (GSS) tracking public opinion in the United States.
>
> Attendees will leave with reusable PyMC patterns for Bayesian time-series and period–cohort models that they can adapt to their own data.
> Code and Colab notebooks will be public.
> Attendees should know Python and basic statistics; no prior Bayesian experience is required.

The video is up now:

https://www.youtube.com/watch?v=vgaNKgPcYFI

The [slides are here](https://docs.google.com/presentation/d/e/2PACX-1vT_Kikw4e0dRhpSzWEs1vEC1lcfRiQacl71PKc5b6ZZaGxi9Z2GnHlzUf6wnFz4zmqyNW22_N1jiMQO/pub).
Here's a summary for people who would rather read than watch.

## Would you choose now?

In his 2016 commencement address at Howard University, Barack Obama said:

> If you had to choose one moment in history in which you could be born, and you didn't know ahead of time who you were going to be — what nationality, what gender, what race, whether you'd be rich or poor, gay or straight, what faith you'd be born into — you wouldn't choose 100 years ago. You wouldn't choose the fifties, or the sixties, or the seventies. You'd choose right now.

This speech is the origin of the title of my book-in-progress, *You Would Choose Now: Measuring America's Progress Toward Fairness and Tolerance*.

When attitudes in a population change, there are two ways it can happen: people change their minds, or older generations are replaced by younger ones.
Generational replacement is slow and steady; changing minds can be fast, and it can reverse.
A trend line can't tell you which process is driving a change -- the talk is about models that can.

## The data

The running example is a question from the General Social Survey (GSS), a representative sample of adults in the US, run every year or two since 1973 with new respondents each time.
Survey respondents were asked: "What about sexual relations between two adults of the same sex — do you think it is always wrong, almost always wrong, wrong only sometimes, or not wrong at all?"
From 1973 to 2024, about 44,700 respondents answered it.

The quantity I track is the percentage who chose any of the "wrong" answers.
Through the 1970s and 1980s it was above 80% and mostly unchanged for almost two decades.

```{figure} figs/beyond_trend_lines_gss_trend.png
:name: btl-gss-trend
:width: 80%

Percentage of GSS respondents who said sexual relations between two adults of the same sex are wrong, to any degree, by survey year. Error bars show 95% confidence intervals.
```

It started to drop steeply in the 1990s -- by 2022 it was below 40%.
In 2024 it went up; one of the things the models in the talk can do is help decide how seriously to take a departure from the trend like that one.

## A ladder of time-series models

To get to the period–cohort model, the first half of the talk builds up a time-series model one step at a time, in PyMC.
Each model estimates the log odds of a "wrong" response in each year, and converts log odds to probabilities with the inverse logit function.

- Logistic regression assumes the log odds follow a straight line in time, so it has two parameters, an intercept and a slope. The results are easy to interpret: the slope is a rate of change, and a prediction extends the average trend into the future. But the model is based on strong assumptions, so it doesn't always fit the data well.
- A random walk goes to the opposite extreme. Each year's value is the previous year's plus a random step, with the size of the steps estimated from the data. It makes almost no assumptions, so it connects the dots. But it's not much use for prediction -- it's mostly descriptive.
- A second-order random walk (RW2) adds the random steps to the slope instead of the level, so the trend can bend, but smoothly. It's nonparametric, so it can follow whatever happened, but it assumes that a trend continues until there is evidence that it has changed. Its predictions extend the most recent trend. It's not widely used, but I think it's a good balance of description and modeling.

The last step deals with a pattern I see in many survey series: they jump around from year to year more than seems plausible if they reflect fundamental beliefs, which probably change slowly.
My conjecture is that the answer people give also depends on what's on their minds and in the news at the time.

So the final model uses the RW2 for the slowly changing belief and adds a year-level noise term, which isn't smoothed at all, to soak up short-term variation.
I call this term overdispersion, because it allows the variation from year to year to be more dispersed than random sampling alone would produce.

The RW2 and the noise term compete to explain variation over time.
The allocation helps answer a useful question: when the last point departs from the trend, should we expect the next one to return to the trend, or is this the start of a reversal?
The answer depends on how volatile the series has been in the past.
If there's been little volatility, we should take a new jump seriously; if there's been a lot, maybe not.

For the GSS question, past volatility is low, so even with overdispersion the model treats the 2024 uptick as a likely change in the trend, not noise.
The predicted trend follows it, only a little less steeply than without overdispersion.

For contrast, I showed a question with high volatility: confidence in the US Supreme Court, which was historically high and has dropped since about 2020.

```{figure} figs/beyond_trend_lines_court_rw2.png
:name: btl-court-rw2
:width: 80%

Percentage of GSS respondents with a great deal of confidence or only some confidence in the US Supreme Court, with the latent trend from the RW2 model. The shaded area on the right is the forecast.
```

Without overdispersion, the RW2 has to bend to follow every jump, so it follows the recent drop closely.
Its forecast levels off after the drop, but the predictive interval is so wide that almost anything could happen.

With overdispersion, the noise term absorbs the year-to-year jumps the series has shown in the past, so the smooth trend doesn't have to bend as sharply.
The trend bends gradually, so the forecast continues the decline, with a much narrower interval.

```{figure} figs/beyond_trend_lines_court_overdispersion.png
:name: btl-court-overdispersion
:width: 80%

The same data, with the latent trend from the RW2 model with overdispersion.
```

## Age, period and cohort

In general, opinions in a population can change over time for three reasons:

- Age effects come from stages of life, so they happen to everyone at about the same age, like losing your baby teeth.
- Period effects come from events and changes in the world, which affect everyone at the same time.
- Cohort effects are generational differences between people who were born at different times, so they had different upbringings and experiences.

For acceptance of homosexuality, it's easy to imagine a cohort effect: people born in different decades had different chances of knowing someone who was gay and out.

It's also easy to imagine a period effect: over 50 years, gay people became more visible, both in the people we know and in the media.

It's harder to imagine an age effect — it's unlikely you change your opinion about things like this on your 30th birthday.

So for this model, I assume the age effect is negligible.

## Why a model, not just a plot

Plotting the data by cohort shows why we need a model: the raw view is too noisy to read.
A cohort is a group of people born in the same year.
In the GSS, the cohorts run from 1900 to the early 2000s, and each is visible for only part of the time: people born in 1900 aged out of the survey in 1989, and people born in 2000 joined it when they turned 18 in 2018.

If we plot the percentage who say "wrong" over time, with one line for each birth year, we get about 100 lines, and it's a mess.
Also, at the beginning and end of each line the samples are small, so the data are noisy.

```{figure} figs/beyond_trend_lines_cohorts_raw.png
:name: btl-cohorts-raw
:width: 80%

Percentage saying wrong, by survey year, with one line for each birth year. Lighter colors are earlier cohorts.
```

Grouping people by decade of birth is better.
Each cohort is more tolerant than the one before, and within each cohort the lines go down roughly in parallel between 1990 and 2020.

But grouping throws away detail, and the lines are still noisy where the samples are small — which is often where we care most, because we want to know what's happening now, and with kids these days.

Smoothing the lines with something like LOWESS makes the trends clearer, but it's not statistically principled, and it smooths each line on its own, without taking into account what the cohorts have in common.

## The period–cohort model

The period–cohort model reuses the pieces of the time-series model.
It has an effect for each cohort and an effect for each survey year, each modeled as a smooth RW2 curve.
The two effects add on the log-odds scale, along with the same year-level noise term.
In PyMC, it's about ten lines of code.

The fitted curves for the cohorts are smooth, and they are parallel — they can't cross, because of the structure of the model.
That's an assumption, imposed on the data.

What we get for that price is an interpretable model: reading down from one cohort to the next shows the cohort effect, and reading across shows the period effect acting on all cohorts in parallel.

```{figure} figs/beyond_trend_lines_cohorts_model.png
:name: btl-cohorts-model
:width: 80%

The same data, as fitted by the period–cohort model: one curve for each birth year, labeled by decade.
```

There's one more problem to fix: we saw the earliest cohorts only when they were old, and the latest cohorts only while they are young.

To correct for that, I standardize: I estimate the period effect as if every year's survey had the same mix of birth cohorts, and the cohort effect as if every cohort had been surveyed in the same mix of years.

The cohort effect is close to a straight line, declining from people born in 1900 to people born in the early 2000s: each generation has been more accepting than the last, going all the way back.

```{figure} figs/beyond_trend_lines_cohort_effect.png
:name: btl-cohort-effect
:width: 80%

The standardized cohort effect: the percentage saying wrong by birth year, as if every cohort had been surveyed in the same mix of years. The shaded area shows the uncertainty of the estimate.
```

The period effect declines between 1990 and 2020, as in the time series, but it shows something the time series didn't: during the 1980s, opinions moved in the other direction.
In the time series, generational replacement offset that change, so the overall trend looked flat.

So the change since 1990 is not just generational replacement, with older people dying and younger people joining the survey.
People also changed their minds.

The time-series model shows the total change, including the changing mix of generations, while the period effect holds that mix constant.
So the gap between them is the part due to generational replacement, and that makes it possible to divide the total change between the two causes.
From 1974 to 2024, the total change was about 43 percentage points.
The model estimates that about 45% of it was due to the period effect — changing minds — and 55% to generational replacement.

```{figure} figs/beyond_trend_lines_period_vs_trend.png
:name: btl-period-vs-trend
:width: 80%

The time-series model (blue), which includes the changing mix of generations, and the standardized period effect (purple), which holds the mix constant. The gap between them is the part of the change due to generational replacement.
```

Other questions show other patterns.
At the end of the talk I showed three briefly: one where all cohorts are about the same but change a lot over time (all period effect), one where cohorts differ but each line is mostly flat (all cohort effect), and one where the effects go in opposite directions, with each cohort's line going up while the cohort effect goes down.

## The price of the model

The model is statistically principled, and it makes reasonable inferences at the edges of the data, where we often care most.
It generates useful visualizations, and it separates period and cohort effects.

The price is a set of assumptions: the age effect is negligible, cohort effects don't change over time, period effects are the same for every cohort, and the two add on the log-odds scale.

So it's a tradeoff, but I think this balance of description and modeling is a good fit for the project.

## Patterns to reuse

The talk is about one survey question, but the techniques are general:

- RW2 as a prior for a smooth trend that can bend.
- Overdispersion as a gauge of how much to believe a jump.
- Additive latent effects on the log-odds scale.
- Standardization to split a trend into its parts.

The same methods apply outside of surveys, for example to [customer retention](https://www.pymc-labs.com/blog-posts/cohort-revenue-retention#data-requirements-and-structure), as described on the PyMC Labs blog.

The notebooks, which run on Colab, are [here](https://allendowney.github.io/YouWouldChooseNow), including technical appendices for the time-series model and the period–cohort model, with the PyMC implementations.

## The book

These models are part of the analysis for *You Would Choose Now*, with a complete draft planned for May 2027.
You can [read the chapters as I write them on Leanpub](https://www.allendowney.com/ywcn?from=blog-beyond-trend-lines), and I post updates and excerpts on [Substack](https://allendowney.substack.com).
