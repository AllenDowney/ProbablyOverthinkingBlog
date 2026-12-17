#!/usr/bin/env python3
"""Births after age a, given births by age a, from NSFG women aged 45-49.

For notebooks/cousins.md (plan choice 15). Reference women: NSFG female respondents
aged 45-49 in the 2015-2017, 2017-2019, 2022-2023 and 2024-2025 releases (born about
1966-1980), weighted by each release's final weight, with the releases given equal
total weight. Data come from pdt-nsfg (https://github.com/AllenDowney/pdt-nsfg) through
the PublicDataToolkit `load` function, pinned to one data release.

Births by age a: live births (OUTCOME = 1) with AGEPREG < a, plus half of those with
AGEPREG = a (the GSS records age in completed years, so on average half a year of
births at that age has happened by the interview). Completed births: PARITY from the
female file. pdt-nsfg has no count of babies per pregnancy, so babies beyond the number
of live-birth pregnancies (multiple births) go to the woman's last live-birth pregnancy.

Output: notebooks/cousins_nsfg_transitions.csv with columns age (30-44), kbin (births
by age a: 0, 1, 2, 3, 4 = 4+), more (births after age a), prob, n (women in the cell).

    python scripts/cousins_nsfg.py

Source: National Center for Health Statistics, National Survey of Family Growth,
public-use data files. Use is subject to the NCHS Data User Agreement
(https://www.cdc.gov/nchs/policy/data-user-agreement.html).
"""

from pathlib import Path

import pandas as pd
from pdt import load

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "notebooks" / "cousins_nsfg_transitions.csv"
DATASET = "AllenDowney/pdt-nsfg"
VERSION = "data-2026-12-08"
RELEASES = ["2015-2017", "2017-2019", "2022-2023", "2024-2025"]
AGES = range(30, 45)


def load_women():
    res = load(DATASET, ["AGER", "PARITY"], table="female", design=True,
               releases=RELEASES, version=VERSION)
    df = res.data
    df = df[df["AGER"].between(45, 49)].copy()
    assert df["PARITY"].notna().all() and df["design_weight"].notna().all()
    # give each release the same total weight
    df["w"] = df["design_weight"] / df.groupby("release")["design_weight"].transform("sum")
    df["id"] = df["release"] + "_" + df["CASEID"].astype(str)
    print(df.groupby("release").size().rename("women 45-49").to_string())
    return df


def load_births(women):
    res = load(DATASET, ["OUTCOME", "AGEPREG"], table="pregnancy",
               releases=RELEASES, version=VERSION)
    preg = res.data
    preg["id"] = preg["release"] + "_" + preg["CASEID"].astype(str)
    preg = preg[(preg["OUTCOME"] == 1) & preg["id"].isin(women["id"])].copy()
    assert preg["AGEPREG"].notna().all(), "live birth without AGEPREG"
    preg["babies"] = 1
    preg = preg.sort_values(["id", "AGEPREG"])
    counted = preg.groupby("id")["babies"].transform("sum")
    parity = preg["id"].map(women.set_index("id")["PARITY"])
    last = ~preg["id"].duplicated(keep="last")
    extra = (parity - counted).clip(lower=0)
    preg.loc[last, "babies"] += extra[last]
    print(f"{len(preg)} live-birth pregnancies; {int(extra[last].sum())} extra babies "
          f"(multiple births) assigned to last births")
    return preg


def transitions(women, preg):
    df = women.set_index("id")
    rows = []
    for a in AGES:
        lo = preg[preg["AGEPREG"] < a].groupby("id")["babies"].sum().reindex(df.index, fill_value=0)
        at = preg[preg["AGEPREG"] == a].groupby("id")["babies"].sum().reindex(df.index, fill_value=0)
        recs = [
            pd.DataFrame(dict(k=k.to_numpy(), more=(df["PARITY"] - k).to_numpy(),
                              w=df["w"].to_numpy() * 0.5))
            for k in (lo, lo + at)
        ]
        d = pd.concat(recs)
        assert (d["more"] >= 0).all(), "births by age a exceed PARITY"
        d["kbin"] = d["k"].clip(upper=4)
        for kb, g in d.groupby("kbin"):
            p = g.groupby("more")["w"].sum()
            for m, prob in (p / p.sum()).items():
                rows.append(dict(age=a, kbin=int(kb), more=int(m), prob=prob, n=len(g) / 2))
    return pd.DataFrame(rows)


def main():
    women = load_women()
    preg = load_births(women)
    trans = transitions(women, preg)
    trans.to_csv(OUT, index=False, float_format="%.6g")
    print(f"wrote {OUT}")
    print(trans[trans.age.isin([30, 35, 40, 44])]
          .pivot_table(index=["age", "kbin"], columns="more", values="prob").round(3).iloc[:, :6])
    print(trans.groupby(["age", "kbin"])["n"].first().unstack().loc[[30, 35, 40, 44]])


if __name__ == "__main__":
    main()
