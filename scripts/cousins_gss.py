#!/usr/bin/env python3
"""The GSS extract for notebooks/cousins.md: siblings, children and weights by respondent.

Data come from pdt-gss (https://github.com/AllenDowney/pdt-gss), the 1972-2024 cumulative
file, Release 3a, through the PublicDataToolkit `load` function. pdt-gss doesn't publish
its data, so this reads a local clone at a pinned commit (PDT_GSS_COMMIT), built from
NORC's Stata file:

    git clone https://github.com/AllenDowney/pdt-gss ~/pdt-gss
    cd ~/pdt-gss && git checkout c8b806a3e22d5fe1e42461efc594ad4e954c98fd
    # put gss7224_r3a.dta.gz in ~/pdt-gss/data/raw (see its sources.yaml), then
    make data

The script refuses a clone at another commit or with uncommitted changes.

Siblings: starting with Release 3a's 2024 cumulative file, SIBS is top-coded at "6 or
more" for every year, and the uncapped answers are kept in SIBS_7222 (1972-2022). The
extract's `sibs` is SIBS_7222 through 2022 and the top-coded SIBS for 2024, flagged in
`sibs_topcoded`. Every missing value (don't know, no answer, not asked) is null.

Output: notebooks/gss_cousins.csv.gz with columns year, id, sibs, sibs_topcoded, childs,
age, sex, race, cohort, wtssps.

    python scripts/cousins_gss.py [path to pdt-gss clone, default ~/pdt-gss]

Source: Davern, Michael; Bautista, Rene; Freese, Jeremy; Herd, Pamela; and Morgan,
Stephen L.; General Social Survey 1972-2024. [Machine-readable data file]. Principal
Investigator, Michael Davern; Co-Principal Investigators, Rene Bautista, Jeremy Freese,
Pamela Herd, and Stephen L. Morgan. NORC ed. Chicago, 2026. 1 datafile (Release 3a) and
1 codebook (2024 Release 3a). Terms: https://gss.norc.org/terms-and-conditions.html
"""

import subprocess
import sys
from pathlib import Path

from pdt import load

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "notebooks" / "gss_cousins.csv.gz"
PDT_GSS_COMMIT = "c8b806a3e22d5fe1e42461efc594ad4e954c98fd"  # 2026-12-09
RELEASE = "7224r3a"
VARIABLES = ["sibs_7222", "sibs", "childs", "age", "sex", "race", "cohort", "wtssps"]
COLUMNS = ["year", "id", "sibs", "sibs_topcoded", "childs", "age", "sex", "race",
           "cohort", "wtssps"]


def check_commit(clone):
    def git(*args):
        return subprocess.run(["git", "-C", str(clone), *args], capture_output=True,
                              text=True, check=True).stdout.strip()

    head = git("rev-parse", "HEAD")
    if head != PDT_GSS_COMMIT:
        sys.exit(f"{clone} is at {head}, not the pinned {PDT_GSS_COMMIT}: "
                 f"git -C {clone} checkout {PDT_GSS_COMMIT}, then make data")
    if git("status", "--porcelain", "--untracked-files=no"):
        sys.exit(f"{clone} has uncommitted changes to tracked files")


def main(clone):
    check_commit(clone)
    res = load(str(clone), VARIABLES, releases=RELEASE)
    print(res.report, file=sys.stderr)
    df = res.data.rename(columns=str.lower)

    is2024 = df["year"] == 2024
    assert df.loc[~is2024, "sibs"].le(6).all()
    assert df.loc[is2024, "sibs_7222"].isna().all(), "SIBS_7222 asked in 2024?"
    df["sibs_topcoded"] = (is2024 & (df["sibs"] == 6)).fillna(False).astype(int)
    df["sibs"] = df["sibs_7222"].where(~is2024, df["sibs"])

    df = df[COLUMNS].sort_values(["year", "id"])
    df.to_csv(OUT, index=False)
    print(f"{len(df)} respondents, {df['year'].min()}-{df['year'].max()}: wrote {OUT}")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else Path.home() / "pdt-gss").expanduser())
