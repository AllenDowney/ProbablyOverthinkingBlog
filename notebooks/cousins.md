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

# Cousins are disappearing

How many first cousins does a person born in the United States have, how has that changed by birth cohort, and how much does the inspection paradox (size bias) matter?

The main data are from the General Social Survey (GSS), 1972–2024: `SIBS` (number of brothers and sisters) and `CHILDS` (number of children ever born) from the same respondents.
For parents who haven't finished having children, the projection uses the National Survey of Family Growth (NSFG), and the checks use the Current Population Survey (CPS) June fertility supplements.

Plan, background, and the reasons for each choice below: [articles/cousins/plan.md](../articles/cousins/plan.md).

[Click here to run this notebook on Colab](https://colab.research.google.com/github/AllenDowney/ProbablyOverthinkingBlog/blob/main/notebooks/cousins.ipynb)

```python
from os.path import basename, exists


def download(url):
    filename = basename(url)
    if not exists(filename):
        from urllib.request import urlretrieve

        local, _ = urlretrieve(url, filename)
        print("Downloaded " + str(local))
    return filename
```

```python
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import norm
```

```python
from pathlib import Path

FIG_DIR = Path("../jb/figs")
FIG_DIR.mkdir(parents=True, exist_ok=True)


def decorate(**options):
    """Set labels and other properties of the current axes."""
    ax = plt.gca()
    ax.set(**options)
    handles, labels = ax.get_legend_handles_labels()
    if handles:
        ax.legend(handles, labels)
    plt.tight_layout()


def savefig(name):
    plt.savefig(FIG_DIR / f"cousins_{name}.png", dpi=150)
```

## Estimator choices

These were decided before computing any estimate (see the plan for the reasons).
Alternatives appear only in the section "Checks", labeled as such.

1. **Quantity:** expected number of first cousins *ever born*, living or dead, for a person born in year c.
2. **Completed fertility:** women aged 45 and older at interview, for parent cohorts in 5-year bins from 1895–99 through 1970–74.
3. **Whose reports:** women's `CHILDS` and `SIBS` stand in for both parents and for aunts and uncles (the "androgynous approximation", as in the PNAS kinship projections).
4. **Siblings:** `SIBS` as reported, untrimmed. It includes deceased, step-, and adopted siblings, and probably half-siblings.
5. **Weights:** `WTSSPS` throughout.
6. **`CHILDS` top code:** "8 or more" is treated as 8.
7. **Linking cohorts:** parents' birth year = c − a, with a ~ Normal(28, 6) truncated to 15–50, for both parents. Focal cohorts are reported only where at least 90% of that weight falls on usable parent cohorts.
8. **Expected cousins:** for a parent from cohort p, the expected number of nieces and nephews (the focal person's cousins on that side) is
   E(p) = Σ wᵢ chᵢ sᵢ m_p(sᵢ) / Σ wᵢ chᵢ
   over women i in cohort p, where m_p(s) is the mean number of children of women in cohort p with s siblings. Expected cousins = 2 × Σ_p K(p | c) E(p).
9. **Decomposition:** (A) every family the same size, (B) Poisson families, (B′) observed variance, (C) siblings as reported, (C′) parents chosen by their children, (D) the primary estimator.
10. **Size-bias gap:** X = mean number of children, V = variance, C = X + V/X, compared with the Poisson baseline X + 1, and checked against reported `SIBS` + 1.
11. **Distribution:** simulation from the cohort distributions, as described in the plan.
12. **Uncertainty:** bootstrap respondents, 101 resamples, 90% intervals (too narrow, because they ignore the clustered design).

Extension to people born after 1995 (choices 13–20 in the plan):

13. **2024 GSS:** included, with its top-coded `SIBS` ("6 or more") imputed from the uncapped answers of earlier respondents in the same birth cohort.
14. **Parent cohorts 1975–79 through 1990–94:** women aged 30 and older; those under 45 get projected completed fertility.
15. **Projection:** a woman aged a with k children by then has further births drawn from NSFG women aged 45–49 (born about 1966–1980) who had k births by age a.
16. **Checks on the projection:** a backtest on cohorts 1955–74, no further births (a lower bound), and the CPS for women childless at age a.
17. **Focal cohorts** through 2015; those that rely mainly on parents born 1985 or later are drawn as projections.
18. **CPS checks** on mean family size and its variance by cohort.
19. **Bootstrap** redoes both imputations in each resample.
20. **Data:** the NSFG and CPS enter as small aggregate tables, made by `scripts/cousins_nsfg.py` and `scripts/cousins_cps.py`.

```python
WEIGHT = "wtssps"
MIN_AGE_WOMEN = 45
LAST_COMPLETE_BIN = 1970  # bins through 1970-74 use women 45+ only
MIN_AGE_PROJECTED = 30
PARENT_BINS = np.arange(1895, 1995, 5)  # bin starts: 1895-99, ..., 1990-94
PROJECTED_FROM = 1985  # parent bins that are mostly projected
GAP_MEAN, GAP_SD, GAP_MIN, GAP_MAX = 28, 6, 15, 50
MIN_COVERAGE = 0.9
SIB_EDGES = [0, 1, 2, 3, 4, 5, 6, 7, 8, 10, np.inf]  # bins 0, 1, ..., 7, 8-9, 10+
N_BOOT = 101
SEED = 17
```

## Data

The GSS extract comes from the 1972–2024 cumulative file, Release 3a.
That release top-codes `SIBS` at "6 or more" for every year and keeps the uncapped answers in `SIBS_7222` (1972–2022), so the extract's `sibs` is `SIBS_7222` through 2022 and the top-coded value for 2024 (flagged in `sibs_topcoded`).
The appendix shows how the extract was made.

```python
BASE = "https://github.com/AllenDowney/ProbablyOverthinkingBlog/raw/main/notebooks/"
gss_raw = pd.read_csv(download(BASE + "gss_cousins.csv.gz"))
gss_raw.shape
```

```python
gss_raw.describe().T
```

The NSFG and CPS tables:

- `cousins_nsfg_transitions.csv`: for NSFG women aged 45–49, the distribution of births after age a, given the number of births by age a (0, 1, 2, 3, 4+), for a = 30–44.
- `cousins_cps_childless.csv`: the same for women childless at age a, from CPS women aged 45–50 in 2012–2024 (a check).
- `cousins_cps_cohorts.csv`: mean and variance of children ever born by 5-year birth cohort, CPS women aged 40–50, 1976–2024.

```python
nsfg_trans = pd.read_csv(download(BASE + "cousins_nsfg_transitions.csv"))
cps_childless = pd.read_csv(download(BASE + "cousins_cps_childless.csv"))
cps_cohorts = pd.read_csv(download(BASE + "cousins_cps_cohorts.csv"), index_col=0)
nsfg_trans.head()
```

### Imputing top-coded `SIBS` in 2024

For a 2024 respondent who answered "6 or more", draw a value from the uncapped answers (6 or more) of 1972–2022 respondents in the same 5-year birth cohort, weighted (10-year cohorts for people born 1995 or later).
Where a group has fewer than 30 such respondents (people born 2000–2006), the pool adds the ten years on either side, so they draw from people born 1990 and later; respondents with no birth year draw from all of them.

```python
def weighted_mean(values, weights):
    return np.sum(values * weights) / np.sum(weights)


def sibs_pool_key(cohort):
    cohort = np.asarray(cohort)
    return np.where(cohort >= 1995, cohort // 10 * 10, cohort // 5 * 5)


def impute_sibs(gss, rng):
    gss = gss.copy()
    donors = gss[(gss["year"] <= 2022) & (gss["sibs"] >= 6)].dropna(subset=["cohort"])
    donor_key = sibs_pool_key(donors["cohort"])
    top = gss.index[gss["sibs_topcoded"] == 1]
    key = sibs_pool_key(gss.loc[top, "cohort"].fillna(-1))
    for k in np.unique(key):
        idx = top[key == k]
        pool = donors[donor_key == k]
        if len(pool) < 30 and k >= 0:
            # too few donors: add the ten years on either side of the group
            width = 10 if k >= 1995 else 5
            pool = donors[donors["cohort"].between(k - 10, k + width + 9)]
        if len(pool) < 30:
            # no birth year (k = -1): draw from all donors
            pool = donors
        p = (pool[WEIGHT] / pool[WEIGHT].sum()).to_numpy()
        gss.loc[idx, "sibs"] = rng.choice(pool["sibs"].to_numpy(), size=len(idx), p=p)
    return gss


rng = np.random.default_rng(SEED)
gss = impute_sibs(gss_raw, rng)
gss.loc[gss["sibs_topcoded"] == 1, "sibs"].describe()
```

### `CHILDS` by age

To confirm that women's fertility is complete by 45, here is mean `CHILDS` by age group, within birth decades.

```python
def childs_by_age(df):
    df = df.dropna(subset=["childs", "age", "cohort"])
    df = df[df["cohort"].between(1930, 1989)]
    df = df.assign(age5=(df["age"] // 5) * 5, decade=(df["cohort"] // 10) * 10)
    return df.groupby(["age5", "decade"]).apply(
        lambda g: weighted_mean(g["childs"], g[WEIGHT])
    ).unstack()


for sex, name in [(2, "Women"), (1, "Men")]:
    table = childs_by_age(gss[gss["sex"] == sex]).loc[25:75]
    print(name)
    display(table.round(2))
```

Women's means level off by 40–45; men's keep rising until about 50 and are lower at every age.

### Projected fertility

For women aged 30–44 in parent cohorts 1975–94, draw further births from the NSFG table, given age and number of children so far.

```python
def make_table(trans):
    table = {}
    for (a, kb), g in trans.groupby(["age", "kbin"]):
        table[int(a), int(kb)] = (g["more"].to_numpy(), (g["prob"] / g["prob"].sum()).to_numpy())
    return table


NSFG_TABLE = make_table(nsfg_trans)


def project(df, rng, table=NSFG_TABLE):
    """Projected completed births for women aged 30-44."""
    ch = df["childs"].to_numpy().copy()
    ages = df["age"].to_numpy().astype(int)
    kbins = np.minimum(df["childs"].to_numpy(), 4).astype(int)
    for a, k in set(zip(ages, kbins)):
        idx = np.flatnonzero((ages == a) & (kbins == k))
        more, p = table[a, k]
        ch[idx] += rng.choice(more, size=len(idx), p=p)
    return ch
```

### Parent cohorts

```python
def sib_bin(sibs):
    return pd.cut(sibs, SIB_EDGES, right=False, labels=False)


def make_women(gss, rng, projection="nsfg", min_age=MIN_AGE_WOMEN, sex=2, bins=PARENT_BINS):
    """Respondents with completed (or projected) fertility and valid SIBS and CHILDS.

    projection: "nsfg" to project women 30-44 in cohorts after 1974; "none" to
    count only the births they have had so far.
    """
    df = gss[gss["sex"] == sex].dropna(subset=["sibs", "childs", "cohort", "age", WEIGHT]).copy()
    df["bin"] = (df["cohort"] // 5 * 5).astype(int)
    df = df[df["bin"].isin(bins)]
    old = df["bin"] <= LAST_COMPLETE_BIN
    keep = (old & (df["age"] >= min_age)) | (~old & (df["age"] >= MIN_AGE_PROJECTED))
    df = df[keep].copy()
    df["projected"] = ~old & (df["age"] < 45)
    df["ch"] = df["childs"]
    if projection == "nsfg":
        proj = df["projected"].to_numpy()
        df.loc[proj, "ch"] = project(df[proj], rng)
    df["sbin"] = sib_bin(df["sibs"])
    return df


women = make_women(gss, rng)
counts = women.groupby("bin").agg(n=("ch", "size"), projected=("projected", "sum"))
counts.T
```

## Statistics by parent cohort

For each 5-year cohort of women:

- `X`: mean number of children (mean family size as reported by mothers),
- `V`: variance of the number of children,
- `C`: X + V/X, mean family size as seen by their children,
- `S`: mean number of siblings they report,
- `E`: expected number of nieces and nephews of a parent drawn from this cohort (choice 8).

Cohorts from 1975–79 on include projected fertility.

```python
def cohort_stats(group, weight=WEIGHT):
    w = group[weight].to_numpy()
    ch = group["ch"].to_numpy()
    s = group["sibs"].to_numpy()

    X = weighted_mean(ch, w)
    V = weighted_mean((ch - X) ** 2, w)
    S = weighted_mean(s, w)

    # mean children of women with the same number of siblings
    m = group.groupby("sbin").apply(lambda g: weighted_mean(g["ch"], g[weight]))
    m_i = m.loc[group["sbin"]].to_numpy()
    E = np.sum(w * ch * s * m_i) / np.sum(w * ch)

    return pd.Series(dict(X=X, V=V, C=X + V / X, S=S, E=E, n=len(group)))


def all_cohort_stats(women, weight=WEIGHT):
    return women.groupby("bin").apply(cohort_stats, weight=weight)


stats = all_cohort_stats(women)
stats.round(2)
```

## Linking cohorts

A person born in year c has parents born in year c − a, with a drawn from a truncated normal distribution (choice 7).
The following function averages a statistic over parent cohorts with those weights, and returns NaN where less than 90% of the weight falls on cohorts we have.

```python
def gap_weights(fixed_gap=None):
    """Distribution of parents' age at the focal person's birth."""
    if fixed_gap is not None:
        return pd.Series([1.0], index=[fixed_gap])
    ages = np.arange(GAP_MIN, GAP_MAX + 1)
    ps = norm.pdf(ages, GAP_MEAN, GAP_SD)
    return pd.Series(ps / ps.sum(), index=ages)


def link(stat, focal_years, direction=-1, fixed_gap=None):
    """Average a statistic indexed by 5-year bin over linked cohorts.

    stat: Series indexed by bin start year
    focal_years: array of birth years
    direction: -1 to look back to parents, +1 to look forward to children

    returns: Series indexed by focal year
    """
    gaps = gap_weights(fixed_gap)
    res = {}
    for c in focal_years:
        years = c + direction * gaps.index.to_numpy()
        bins = years // 5 * 5
        values = stat.reindex(bins).to_numpy()
        ok = ~np.isnan(values)
        coverage = gaps.to_numpy()[ok].sum()
        if coverage < MIN_COVERAGE:
            res[c] = np.nan
        else:
            res[c] = np.sum(gaps.to_numpy()[ok] * values[ok]) / coverage
    return pd.Series(res)


focal_years = np.arange(1900, 2016)

# share of each focal cohort's parents from cohorts that are mostly projected
mostly_projected = pd.Series((PARENT_BINS >= PROJECTED_FROM).astype(float), index=PARENT_BINS)
projected_share = link(mostly_projected, focal_years)
```

## The size-bias gap

For mothers born in each cohort, X is the mean number of children they report; C is the mean family size their children would report, if every child counted all of their mother's children (including themselves).
Under a Poisson distribution, C = X + 1, so the gap V/X measures how much more variable families are than Poisson.

As a check, the dotted line shows reported `SIBS` + 1 from respondents of both sexes, linked to their mothers' cohort with the same gap distribution.
It differs from C because it includes step- and adopted siblings, men's children by other partners, mothers who died before 45 or didn't live in the US, and reporting error.
The triangles are the CPS (women 40–50), a check on X and C.
Open markers are cohorts with projected fertility.

```python
# mean reported siblings by 5-year cohort, both sexes, all ages
valid = gss.dropna(subset=["sibs", "cohort"])
sibs_by_bin = valid.groupby(valid["cohort"] // 5 * 5).apply(
    lambda g: weighted_mean(g["sibs"], g[WEIGHT])
)

# for mothers in bin b, average reported SIBS+1 of children born b + a
reported_C = link(sibs_by_bin, PARENT_BINS + 2, direction=+1) + 1
reported_C.index = PARENT_BINS
```

```python
x = stats.index + 2.5
proj = stats.index > LAST_COMPLETE_BIN
cps_x = cps_cohorts.index + 2.5
cps_C = cps_cohorts["X"] + cps_cohorts["V"] / cps_cohorts["X"]

for col, marker, color, label in [
    ("X", "o", "C0", "Mean family size, reported by mothers (X)"),
    ("C", "s", "C1", "Mean family size, seen by their children (C)"),
]:
    plt.plot(x, stats[col], "-", color=color)
    plt.plot(x[~proj], stats[col][~proj], marker, color=color, label=label)
    plt.plot(x[proj], stats[col][proj], marker, color=color, mfc="none")
plt.plot(x, stats["X"] + 1, "--", color="gray", label="Poisson baseline (X + 1)")
plt.plot(x, reported_C, ":", color="C2", label="Reported by children (SIBS + 1)")
plt.plot(cps_x, cps_cohorts["X"], "^", color="C0", alpha=0.5, label="CPS (X and C)")
plt.plot(cps_x, cps_C, "^", color="C1", alpha=0.5)
decorate(xlabel="Mother's birth cohort", ylabel="Number of children", ylim=[0, None])
savefig("size_bias_gap")
```

```python
gap = pd.DataFrame(
    dict(
        X=stats["X"],
        C=stats["C"],
        gap=stats["V"] / stats["X"],
        reported_C=reported_C,
        cps_X=cps_cohorts["X"],
        cps_gap=cps_cohorts["V"] / cps_cohorts["X"],
    )
)
gap["excess"] = gap["reported_C"] - gap["C"]
gap.round(2)
```

`gap` is V/X = C − X, how much bigger families look to children than to mothers; Poisson families give 1.
`excess` is how many more siblings the children report than their mothers' families imply.
`cps_X` and `cps_gap` are the same quantities from the CPS; from 2018 the CPS top-codes births at 5, which lowers its variance a little for cohorts born after about 1968.

## Expected cousins by birth cohort

```python
cousins = 2 * link(stats["E"], focal_years)
cousins.dropna().iloc[[0, -1]]
```

```python
def bootstrap_cousins(gss_raw, n_boot=N_BOOT, seed=SEED):
    """Resample respondents and redo both imputations."""
    rng = np.random.default_rng(seed)
    curves = []
    for _ in range(n_boot):
        sample = gss_raw.iloc[rng.integers(len(gss_raw), size=len(gss_raw))]
        sample = impute_sibs(sample.reset_index(drop=True), rng)
        st = all_cohort_stats(make_women(sample, rng))
        curves.append(2 * link(st["E"], focal_years))
    return pd.DataFrame(curves)


boot = bootstrap_cousins(gss_raw)
low, high = boot.quantile(0.05), boot.quantile(0.95)
```

Focal cohorts with more than half of their parents from cohorts born 1985 or later (mostly projected fertility) are drawn with a dashed line.

```python
def plot_split(series, share, **options):
    """Solid where share <= 0.5, dashed where it's above, overlapping by one point."""
    s = series.dropna()
    solid = s[share.reindex(s.index) <= 0.5]
    dashed = s[s.index >= solid.index[-1]]
    plt.plot(solid.index, solid, **options)
    options.pop("label", None)
    plt.plot(dashed.index, dashed, ls="--", **options)


plt.fill_between(low.index, low, high, alpha=0.3, color="C0", lw=0)
plot_split(cousins, projected_share, color="C0", label="Expected first cousins")
decorate(xlabel="Birth cohort", ylabel="First cousins (ever born)", ylim=[0, None])
savefig("expected_cousins")
```

```python
cousins_table = pd.DataFrame(
    dict(estimate=cousins, low=low, high=high, projected_share=projected_share)
).loc[1935:2015:5]
cousins_table.round(2)
```

### Why cousins fall faster than family size

The curve is flat from the first cohort we can estimate through the early 1960s, so instead of a peak, this compares the 1960 cohort, near the end of the Baby Boom, with 1995 and with 2010 (a projection).
Aunts and uncles are the mean number of siblings reported by the parents' cohort (S); children per aunt or uncle is the parents' cohort mean (X).

```python
parents = pd.DataFrame(
    dict(
        aunts_uncles_per_side=link(stats["S"], focal_years),
        children_per_aunt=link(stats["X"], focal_years),
        cousins=cousins,
    )
)
comparison = parents.loc[[1960, 1995, 2010]].T
comparison["change 1960-1995"] = comparison[1995] / comparison[1960] - 1
comparison["change 1960-2010"] = comparison[2010] / comparison[1960] - 1
comparison.round(2)
```

## Decomposition

Each step adds one feature (choice 9), with X_p the mean number of children in the parents' cohort, and X_g, C_g the mean family size in the grandmothers' cohort as reported by the grandmothers and as seen by their children:

- (A) every family the same size: 2 (X_g − 1) X_p,
- (B) Poisson families, no correlations: 2 X_g X_p,
- (B′) size bias with the grandmothers' observed variance, no correlations: 2 (C_g − 1) X_p,
- (C) siblings as the parents report them, no correlations: 2 S_p X_p,
- (C′) parents chosen in proportion to their number of children: 2 S*_p X_p, where S*_p is mean SIBS weighted by children,
- (D) the primary estimator, which also lets aunts' and uncles' fertility depend on the size of their family.

B → B′ is the size bias beyond Poisson. B′ → C is the difference between the siblings people report and the siblings implied by their mothers' families: half-siblings through fathers, step- and adopted siblings, mothers missing from the CHILDS data (died before 45, lived abroad), and reporting error. C → C′ → D are the Preston correlations.

These are steps in an explanation, not alternative estimates.
B′ and C′ were added after the first run, when the size-bias table showed that reported siblings exceed the implied siblings by about one in recent cohorts.

```python
def S_star(group, weight=WEIGHT):
    w = group[weight] * group["ch"]
    return weighted_mean(group["sibs"], w)


stats["S_star"] = women.groupby("bin").apply(S_star)

# grandmothers of people born in bin p
X_g_by_bin = link(stats["X"], PARENT_BINS + 2)
X_g_by_bin.index = PARENT_BINS
C_g_by_bin = link(stats["C"], PARENT_BINS + 2)
C_g_by_bin.index = PARENT_BINS

decomp_by_bin = pd.DataFrame(
    {
        "A": 2 * (X_g_by_bin - 1) * stats["X"],
        "B": 2 * X_g_by_bin * stats["X"],
        "B'": 2 * (C_g_by_bin - 1) * stats["X"],
        "C": 2 * stats["S"] * stats["X"],
        "C'": 2 * stats["S_star"] * stats["X"],
        "D": 2 * stats["E"],
    }
)
decomp = pd.DataFrame({col: link(decomp_by_bin[col], focal_years) for col in decomp_by_bin})
```

```python
labels = {
    "A": "(A) Every family the same size",
    "B": "(B) Poisson families",
    "B'": "(B') Observed size bias, maternal siblings",
    "C": "(C) Siblings as reported",
    "D": "(D) With correlations (primary)",
}
styles = {"A": ":", "B": "--", "B'": "-.", "C": (0, (3, 1, 1, 1, 1, 1)), "D": "-"}
for col, label in labels.items():
    plt.plot(decomp.index, decomp[col], ls=styles[col], label=label)
plt.axvspan(projected_share[projected_share > 0.5].index.min(), decomp.dropna(how="all").index.max(),
            color="gray", alpha=0.1, lw=0)
decorate(xlabel="Birth cohort", ylabel="First cousins (ever born)", ylim=[0, None])
savefig("decomposition")
```

The shaded region is focal cohorts that rely mainly on projected fertility.

```python
decomp.loc[1935:2015:5].round(1)
```

The same table as differences between successive steps:

```python
steps = decomp.diff(axis=1).iloc[:, 1:]
steps.columns = [
    "B-A: Poisson randomness",
    "B'-B: variance beyond Poisson",
    "C-B': reported minus implied siblings",
    "C'-C: parents chosen by children",
    "D-C': aunts' fertility by family size",
]
steps.loc[1970:2015:5].round(1).T
```

## Distribution of the number of cousins

Simulation (choice 11): for each focal person and each parent, draw a parent cohort, draw a woman from it with probability proportional to weight × children, take her number of siblings, and for each sibling draw a number of children from women in the same cohort with the same number of siblings.

```python
def prepare_sampler(women):
    """Arrays for drawing parents and aunts/uncles by cohort and sibling bin."""
    parents, aunts = {}, {}
    for b, group in women.groupby("bin"):
        p = (group[WEIGHT] * group["ch"]).to_numpy()
        parents[b] = (group["sibs"].astype(int).to_numpy(), group["sbin"].to_numpy(), p / p.sum())
        for sb, g in group.groupby("sbin"):
            w = g[WEIGHT].to_numpy()
            aunts[b, sb] = (g["ch"].to_numpy(), w / w.sum())
    return parents, aunts


def simulate_cousins(c, parents, aunts, n=20000, seed=None):
    rng = np.random.default_rng(seed)
    gaps = gap_weights()
    bins = (c - gaps.index.to_numpy()) // 5 * 5
    ok = np.isin(bins, list(parents))
    if gaps.to_numpy()[ok].sum() < MIN_COVERAGE:
        return None
    bin_ps = pd.Series(gaps.to_numpy()[ok], index=bins[ok]).groupby(level=0).sum()
    bin_ps /= bin_ps.sum()

    total = np.zeros(n, dtype=int)
    for _ in range(2):  # two parents
        drawn_bins = rng.choice(bin_ps.index, size=n, p=bin_ps.values)
        for b in np.unique(drawn_bins):
            idx = np.flatnonzero(drawn_bins == b)
            sibs, sbins, ps = parents[b]
            pick = rng.choice(len(ps), size=len(idx), p=ps)
            k, sb = sibs[pick], sbins[pick]
            for s_bin in np.unique(sb):
                sel = idx[sb == s_bin]
                ks = k[sb == s_bin]
                ch, ws = aunts[b, s_bin]
                draws = rng.choice(ch, size=ks.sum(), p=ws)
                owner = np.repeat(np.arange(len(sel)), ks)
                total[sel] += np.bincount(owner, weights=draws, minlength=len(sel)).astype(int)
    return total


parents_s, aunts_s = prepare_sampler(women)
```

```python
rows = {}
for c in range(1935, 2016, 5):
    sim = simulate_cousins(c, parents_s, aunts_s, seed=c)
    if sim is None:
        continue
    rows[c] = dict(
        mean=sim.mean(),
        analytic=cousins[c],
        median=np.median(sim),
        none=np.mean(sim == 0),
        fewer_than_5=np.mean(sim < 5),
        twenty_plus=np.mean(sim >= 20),
        projected_share=projected_share[c],
    )
dist = pd.DataFrame(rows).T
dist.round(3)
```

The simulated means should match the analytic estimates (`analytic`), up to simulation error.

```python
share = dist["projected_share"]
for col, marker, label in [
    ("none", "o", "No first cousins"),
    ("fewer_than_5", "s", "Fewer than 5"),
    ("twenty_plus", "^", "20 or more"),
]:
    plot_split(dist[col] * 100, share, marker=marker, label=label)
decorate(xlabel="Birth cohort", ylabel="Percent of people", ylim=[0, None])
savefig("distribution")
```

## Checks

Alternatives to the choices above, run only as labeled checks.
None of them replaces the primary estimate.

```python
def cousins_from(gss, weight=WEIGHT, fixed_gap=None, seed=SEED, **options):
    rng = np.random.default_rng(seed)
    w = make_women(gss, rng, **options)
    st = all_cohort_stats(w, weight=weight)
    return 2 * link(st["E"], focal_years, fixed_gap=fixed_gap)


complete_bins = PARENT_BINS[PARENT_BINS <= LAST_COMPLETE_BIN]
first_pass = gss_raw[gss_raw["year"] <= 2022]

checks = pd.DataFrame(
    {
        "primary": cousins,
        "first pass (1972-2022, parents born by 1974)": cousins_from(first_pass, bins=complete_bins),
        "unweighted": cousins_from(gss.assign(unweighted=1.0), weight="unweighted"),
        "men 50+ (parents born by 1974)": cousins_from(gss, min_age=50, sex=1, bins=complete_bins),
        "SIBS capped at 15": cousins_from(gss.assign(sibs=gss["sibs"].clip(upper=15))),
        "fixed gap 25": cousins_from(gss, fixed_gap=25),
        "fixed gap 31": cousins_from(gss, fixed_gap=31),
        "no births after interview": cousins_from(gss, projection="none"),
    }
)
checks.loc[1935:2015:5].round(1)
```

Note that "men 50+" uses men's reports of their own and their siblings' families, which are known to undercount children.
"No births after interview" is a lower bound for cohorts that rely on projected fertility.

### Backtest of the projection

Apply the projection to GSS women aged 30–44 in cohorts 1955–74, whose completed fertility we know from women 45+ in the same cohorts.
The NSFG reference women (born 1966–80) overlap the last two of these cohorts, so 1955–64 is the cleaner test.

```python
def backtest(gss, rng, bins=(1955, 1960, 1965, 1970)):
    df = gss[(gss["sex"] == 2) & gss["age"].between(MIN_AGE_PROJECTED, 44)]
    df = df.dropna(subset=["sibs", "childs", "cohort", "age", WEIGHT]).copy()
    df["bin"] = (df["cohort"] // 5 * 5).astype(int)
    df = df[df["bin"].isin(bins)]
    df["ch"] = project(df, rng)
    df["sbin"] = sib_bin(df["sibs"])
    projected = all_cohort_stats(df)
    actual = stats.loc[list(bins)]
    cols = ["X", "V", "E", "n"]
    return pd.concat({"projected from 30-44": projected[cols], "actual 45+": actual[cols]}, axis=1)


backtest(gss, np.random.default_rng(SEED)).round(2)
```

### Check: births after age a for women childless at a, NSFG vs CPS

The CPS gives a more recent reference group (women 45–50 in 2012–2024, born about 1962–79) for this one row of the table.

```python
def mean_more(trans, kbin=0):
    t = trans[trans["kbin"] == kbin]
    return t.groupby("age").apply(lambda g: np.sum(g["more"] * g["prob"]) / np.sum(g["prob"]))


def share_none(trans, kbin=0):
    t = trans[(trans["kbin"] == kbin) & (trans["more"] == 0)]
    return t.set_index("age")["prob"]


childless_check = pd.DataFrame(
    {
        "NSFG mean more": mean_more(nsfg_trans),
        "CPS mean more": mean_more(cps_childless),
        "NSFG share none": share_none(nsfg_trans),
        "CPS share none": share_none(cps_childless),
    }
)
childless_check.loc[[30, 32, 35, 38, 40, 42, 44]].round(3)
```

## Appendix: making the data files

`gss_cousins.csv.gz` comes from [`scripts/cousins_gss.py`](../scripts/cousins_gss.py), which loads the GSS through [pdt-gss](https://github.com/AllenDowney/pdt-gss).
pdt-gss doesn't publish the data, so the script reads a local clone built from NORC's Stata file; the script's docstring gives the steps.

`cousins_nsfg_transitions.csv` comes from [`scripts/cousins_nsfg.py`](../scripts/cousins_nsfg.py), which loads the NSFG through [pdt-nsfg](https://github.com/AllenDowney/pdt-nsfg).
`cousins_cps_childless.csv` and `cousins_cps_cohorts.csv` come from [`scripts/cousins_cps.py`](../scripts/cousins_cps.py), from an IPUMS CPS extract; IPUMS terms don't allow redistributing the microdata, so only these aggregates are in the repository.

Sources: GSS, NORC at the University of Chicago. National Center for Health Statistics, National Survey of Family Growth, public-use data files (NCHS Data User Agreement). IPUMS CPS, University of Minnesota, www.ipums.org.
