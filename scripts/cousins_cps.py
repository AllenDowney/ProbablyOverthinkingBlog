#!/usr/bin/env python3
"""Aggregate tables from the CPS June fertility supplement, for notebooks/cousins.md.

IPUMS terms don't allow redistributing the microdata, so the notebook reads these
aggregates instead. To rebuild them you need an IPUMS account and API key (see the
`ipums` skill):

    python ~/.claude/skills/ipums/ipums_extract.py submit data/raw/cousins/ipums/cps_fertility_spec.json \
        --collection cps --out data/raw/cousins/ipums
    python ~/.claude/skills/ipums/ipums_extract.py wait <N> --collection cps \
        --out data/raw/cousins/ipums --name cps_fertility
    python scripts/cousins_cps.py

Outputs (in notebooks/):

- cousins_cps_childless.csv: for women aged 45-50 in the 2012-2024 supplements, the
  distribution of births after age a (`more`) among women with no births before age a,
  for a = 30, ..., 44, weighted by FRSUPPWT. A check on the NSFG transitions
  (scripts/cousins_nsfg.py) for the childless row, with a more recent reference group.
  FRAGE1 (age at first birth) is recorded in whole years; a first birth at age a counts
  as half before a (the same rule as the NSFG table).
- cousins_cps_cohorts.csv: mean (X) and variance (V) of children ever born by 5-year
  birth cohort, women aged 40-50, all June supplements 1976-2024.

Notes: FREVER is top-coded at 10 before 1990 and at 5 from 2018. The age at every birth
(FRAGE1-FRAGE4) is recorded only in 1980, 1990 and 1995; from 2012 only FRAGE1.

Data: IPUMS CPS, June Fertility Supplement, via the IPUMS API (extract spec in
data/raw/cousins/ipums/cps_fertility_spec.json).
"""

from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parent.parent
RAW = REPO / "data" / "raw" / "cousins" / "ipums" / "cps_fertility.csv.gz"
OUT = REPO / "notebooks"
AGES = range(30, 45)
NIU = 999


def load():
    df = pd.read_csv(RAW)
    df = df[(df["SEX"] == 2) & (df["FREVER"] != NIU)].copy()
    df["cohort"] = df["YEAR"] - df["AGE"]
    return df


def childless_transitions(ref):
    rows = []
    first = ref["FRAGE1"].to_numpy()  # months, whole years; 999 = no births
    n = ref["FREVER"].to_numpy()
    w = ref["FRSUPPWT"].to_numpy()
    for a in AGES:
        # weight of each woman's record that counts as childless at age a
        share = np.where((n == 0) | (first > 12 * a), 1.0, np.where(first == 12 * a, 0.5, 0.0))
        d = pd.DataFrame(dict(more=n, w=w * share))
        d = d[d["w"] > 0]
        p = d.groupby("more")["w"].sum()
        for m, prob in (p / p.sum()).items():
            rows.append(dict(age=a, kbin=0, more=m, prob=prob, n=len(d)))
    return pd.DataFrame(rows)


def cohorts(df):
    d = df[df["AGE"].between(40, 50)].copy()
    d["bin"] = d["cohort"] // 5 * 5

    def stats(g):
        w, x = g["FRSUPPWT"], g["FREVER"]
        X = np.average(x, weights=w)
        V = np.average((x - X) ** 2, weights=w)
        return pd.Series(dict(X=X, V=V, n=len(g)))

    return d.groupby("bin").apply(stats)


def main():
    df = load()
    ref = df[df["YEAR"].between(2012, 2024) & df["AGE"].between(45, 50)]
    print(f"{len(ref)} women 45-50 in 2012-2024")
    trans = childless_transitions(ref)
    trans.to_csv(OUT / "cousins_cps_childless.csv", index=False, float_format="%.6g")
    print(trans[trans.age.isin([30, 35, 40, 44])].pivot_table(index="age", columns="more", values="prob").round(3))

    coh = cohorts(df)
    coh.to_csv(OUT / "cousins_cps_cohorts.csv", float_format="%.6g")
    print(coh.round(3))


if __name__ == "__main__":
    main()
