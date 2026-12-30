# ProbablyOverthinkingBlog Project Board

Numbered tasks for tracking work. Each task has a permanent number; add new tasks at the end. Update status as work progresses.

**Status values:** `Pending`, `In progress`, `DONE`, `Complete`

---

## Task 1: Import notebooks moved from `~/ProbablyOverthinkingIt/examples`

**Status:** DONE

**Context:** As part of [ProbablyOverthinkingIt Task 1](https://github.com/AllenDowney/ProbablyOverthinkingIt/blob/main/PROJECT_BOARD.md), 14 blog-style notebooks were moved out of the book repo's `examples/` directory into `notebooks/` here.

**Workflow:** The `.ipynb` and `.md` pairs are already in sync. Edit the `.md` file, then convert to `.ipynb`:

```bash
conda activate ProbablyOverthinkingBlog
python -m jupytext --to ipynb notebooks/<notebook>.md
```

Use the `.md` versions for inventory, review, and edits — not `--to md` from ipynb.

**Notebooks moved (14):**

| Notebook | Description |
|----------|-------------|
| `anes_2022_pilot` | ANES 2022 pilot survey exploration |
| `anes_2024_pilot` | ANES 2024 pilot survey exploration |
| `anes_gap` | Gender gap in political alignment using ANES (follow-on to FT tweet thread) |
| `anes_therm` | *Critique of Pure Reason*: fact-checking claims about antisemitism with ANES feeling thermometers |
| `bertrand` | Bertrand's Boxes probability paradox |
| `climate` | GSS responses on climate change over time |
| `co-emissions` | Scratch exploration of per-capita CO₂ emissions by country |
| `gallup0723` | *Backlash of Homophobia?* blog follow-up comparing GSS trends to a Gallup article |
| `golf_stats` | Gaussian vs lognormal fit to PGA Tour driving distance |
| `migration` | Population Growth and Migration (Our World in Data) |
| `old_democrats` | Are younger Democrats more conservative? (GSS replication of a tweet) |
| `olympics` | *So Many Bronze* (Hank Green Olympic medal puzzle) |
| `reliten` | Religion and homosexuality in GSS data |
| `tuesday` | *The Girl Born on Tuesday* probability puzzle |

**Notes:**

- Data and utility downloads from `AllenDowney/ProbablyOverthinkingIt` (`utils.py`, `smooth.py`, etc.) are fine for now.
- ANES notebooks cannot redistribute data; Colab links warn readers to download data themselves.

**Checklist:**

- [x] Confirm all 14 `.ipynb` files and data dependencies are present under `notebooks/`
- [x] Jupytext `.md` versions present and in sync with `.ipynb`
- [x] Fix broken Colab links (`anes_2022_pilot`, `anes_therm`)

**Related:** `notebooks/`, [ProbablyOverthinkingIt PROJECT_BOARD Task 1](https://github.com/AllenDowney/ProbablyOverthinkingIt/blob/main/PROJECT_BOARD.md)

---

## Task 2: Review imported notebooks for Jupyter Book publication

**Status:** In progress

**Context:** The 14 imported notebooks are in `notebooks/` but not yet integrated into the Jupyter Book site (`jb/`). Review each for publication readiness and add to the site in small batches.

**Already published (not part of this move):** `fertility` — `jb/fertility_blog.md` with analysis in `notebooks/fertility.ipynb`.

**Publication model:** Follow the `fertility` pattern where appropriate — a reader-facing article in `jb/` (`.md` with front matter) linked to the full notebook in `notebooks/`. Not every notebook needs a separate article. Add to `jb/_toc.yml` one batch at a time, not all at once. `jb/build.sh` copies notebooks from `notebooks/` into `jb/` before building — no need to copy them manually.

### Articles

| Notebook | Notes |
|----------|-------|
| `tuesday` | *The Girl Born on Tuesday*; probability puzzle · *in jb toc* |
| `bertrand` | Bertrand's Boxes paradox · *in jb toc* |
| `migration` | Population Growth and Migration (OWID) · *in jb toc* |

### Notebooks

| Notebook | Notes |
|----------|-------|
| `olympics` | *So Many Bronze*; Olympic medal simulation |
| `gallup0723` | *Backlash of Homophobia?*; defer — embedded base64 image bloats the file |
| `anes_gap` | Gender gap in political alignment (ANES); series incomplete ("next week") |
| `old_democrats` | GSS replication of a tweet about younger Democrats |

### Draft

| Notebook | Notes |
|----------|-------|
| `anes_therm` | *Critique of Pure Reason*; opening essay + incomplete analysis |
| `climate` | GSS climate responses; thin prose, mostly section headers and code |
| `reliten` | Religion and homosexuality; title + code pipeline, needs narrative pass |
| `golf_stats` | PGA driving distance; code exploration, minimal framing |
| `anes_2022_pilot` | ANES 2022 pilot survey exploration |
| `anes_2024_pilot` | ANES 2024 pilot survey exploration |
| `co-emissions` | Per-capita CO₂ emissions; scratch tables, no article text |


**Checklist:**

- [x] Classify each notebook: **article**, **notebook**, or **draft**
- [x] Add first publication batch to `jb/_toc.yml`, `jb/intro.md`, and verify `jb/build.sh`
- [ ] Create `notebooks/NOTEBOOK_RELATIONSHIPS.md` (blog posts, data deps, book-repo cross-links)

**Related:** Task 1, `notebooks/`, `jb/_toc.yml`, `jb/fertility_blog.md`

---

## Task 3: Essay response to NYT article on positive masculinity

**Status:** Pending

**Context:** Write an essay responding to a New York Times article on positive masculinity. Source material, notes, and the draft live under `articles/positive_masculinity/`.

**Workflow:**

- Collect the NYT article and related reference material in `articles/positive_masculinity/`
- Draft the response in `articles/positive_masculinity/draft.md`
- When ready for publication, adapt for Jupyter Book (see Task 2 publication model) or publish elsewhere as appropriate

**Checklist:**

- [x] Create `articles/positive_masculinity/` directory structure
- [x] Add empty draft file `articles/positive_masculinity/draft.md`
- [ ] Add NYT article and supporting documents to `articles/positive_masculinity/`
- [ ] Draft essay in `articles/positive_masculinity/draft.md`
- [ ] Review and finalize for publication

**Related:** `articles/positive_masculinity/`

---

## Task 4: Remove the local blog archive after it moves to a private repo

**Status:** Done 2026-10-16 (scripts decision open)

**Context:** The archive (`archive/`), inventory (`inventory/`, `classify/`), and Blogger takeout zip are untracked here, in a public repo; the takeout contains private data. Decision 2026-10-16: no public archive — they move to `~/AllenDowneyCom/blog_archive/` (private). Plan in [`~/ProbablyOverthinkingIt/blog_inventory_plan.md`](../ProbablyOverthinkingIt/blog_inventory_plan.md).

**Checklist:**
- [x] Move verified in `~/AllenDowneyCom/blog_archive/` (copies identical; then updated there: 393 posts). Deleted here by Allen 2026-10-16: `archive/`, `inventory/`, `classify/`, the takeout zip, and `config.yaml` (its application password is revoked)
- [x] Notice at the top of `README.md` (committed) and `plan.md` (not committed: `plan.md` also has older uncommitted progress notes from January): the archive lives in a private repo; Phase 4 dropped
- [ ] Decide whether the committed archive scripts stay here or go. The maintained versions are in `~/AllenDowneyCom/blog_archive/scripts/` (fixes: Blogger URLs and drafts, 25 posts per page); the copies here are now stale

**Related:** `~/AllenDowneyCom` Task 13; `PHASE3.5_PLAN.md`

---

## Task 5: Cousins are disappearing (data post)

**Status:** On hold (2026-12-18). Notebook, scripts and data committed and pushed; next step is Allen's review of the notebook, then the draft.

**Context:** Blog idea 025 (`~/AllenDowneyCom/blog_ideas/ideas/025-cousins-disappearing.md`), from a CBC article on the decline of cousins in Canada. First cousins depend on two generations of fertility, so they fall faster than family size. The twist, as in "Preston's Paradox" (2022): people report size-biased sibling counts, so the typical person has more aunts, uncles and cousins than mean family size suggests. Candidate data: GSS `SIBS` and `CHILDS` by birth cohort. Plan: [articles/cousins/plan.md](articles/cousins/plan.md).

**Checklist:**

- [x] Plan: model, candidate data, what the post could show, open questions (2026-12-13)
- [x] Read the study behind the CBC article (Alburez-Gutierrez, Williams & Caswell, PNAS 2023) and reread the Preston's Paradox post; summaries in the plan. CBC blocks automated fetches, so its numbers come from search snippets (2026-12-13)
- [x] Check the GSS variables (`SIBS` definition, `CHILDS` by age) and write the estimator choices into the notebook before computing. 2024 release top-codes `SIBS` at 6+, so the extract uses `SIBS_7222` (2026-12-13)
- [x] Notebook `notebooks/cousins.md`: size-bias gap by cohort, expected cousins by cohort, decomposition, distribution, checks (first pass, 2026-12-13)
- [x] Read the CBC article, the PNAS paper and Daw et al. from Allen's downloads; summaries corrected in the plan (2026-12-13)
- [x] Extend to cohorts born after 1995 (Allen, 2026-12-13): 2024 GSS with imputed SIBS; projected fertility for parents born 1975-94 from NSFG via pdt-nsfg; CPS checks via IPUMS (choices 13-20 in the plan)
- [ ] Allen reviews the notebook
- [ ] Draft `jb/cousins_blog.md`
- [ ] Allen reviews

**Related:** `jb/fertility_blog.md`; `~/AllenDowneyCom/blog_ideas/ideas/025-cousins-disappearing.md`

---

## Task 6: Replicate Betancourt's "Fitting the Cauchy" in PyMC

**Status:** DONE (post published 2026-12-21: [MCMC sampling from long-tailed distributions](https://www.allendowney.com/blog/2026/12/21/mcmc-sampling-from-long-tailed-distributions/); email to Betancourt sent)

**Context:** Replicate [Fitting The Cauchy Distribution](https://betanalpha.github.io/assets/case_studies/fitting_the_cauchy.html) (Betancourt, 2018) with PyMC and nutpie: the direct Cauchy and three reparameterizations, compared by diagnostics, quantile accuracy, ESS per second and gradient evaluations. Plan: [articles/cauchy/plan.md](articles/cauchy/plan.md).

**Checklist:**

- [x] Plan: what the case study does, PyMC translation, choices to settle, steps (2026-12-20)
- [x] Upgrade the repo env to Python 3.12 with PyMC, ArviZ and nutpie (2026-12-20)
- [x] Settle sampler, comparison and timing choices; write them into the notebook (2026-12-20)
- [x] Notebook `notebooks/sampling_the_cauchy.md`: all sections run; results in the plan (2026-12-20)
- [x] Prose revised with the blog-writing skill and a reader test; summary written (2026-12-20)
- [x] Allen reviews; decide article or notebook: a blog post, `jb/cauchy_blog.md`, with the notebook on the jb site (2026-12-21)
- [x] Post published on allendowney.com, 2026-12-21; notebook at https://allendowney.github.io/ProbablyOverthinkingBlog/sampling_the_cauchy.html
- [x] Sent Betancourt an email about the replication and the two possible bugs in his code, 2026-12-21 (`articles/cauchy/betancourt_email.txt`)

**Related:** `articles/cauchy/plan.md`

---

## Task 7: Blog post about the PyData Global 2026 talk, "Beyond Trend Lines"

**Status:** DONE (post published 2026-12-22: [Beyond Trend Lines: My PyData Global Talk](https://www.allendowney.com/blog/2026/12/22/beyond-trend-lines-my-pydata-global-talk/))

**Context:** A post summarizing the talk "Beyond Trend Lines: Bayesian Period–Cohort Models with PyMC" (PyData Global, 2026-12-10; [video](https://www.youtube.com/watch?v=vgaNKgPcYFI)), started from the AllenDowneyCom thread. The draft was revised against the YouTube transcript (`articles/beyond_trend_lines/transcript.txt`). Figures come from the talk's slides (`~/YouWouldChooseNow/talks/pymc_labs_2026_08/images/`). The models and notebooks are in `~/YouWouldChooseNow` (Task 3 on that board is the talk itself).

**Checklist:**

- [x] Transcript cleaned of YouTube page text and fixed for transcription errors (2026-12-21)
- [x] Draft revised against the transcript, with a reader test (2026-12-21)
- [x] Seven figures from the slides, with captions (2026-12-21)
- [x] Abstract from the conference site; link to the PyMC Labs customer retention post (2026-12-21)
- [x] Allen's revisions; post at `jb/beyond_trend_lines_blog.md`, deployed to https://allendowney.github.io/ProbablyOverthinkingBlog/beyond_trend_lines_blog.html (2026-12-21)
- [x] `make site`, `make serve` and `make deploy` added to the Makefile; `jb/build.sh` runs `make deploy` (2026-12-21)
- [x] Decomposition confirmed by Allen: 43 points from 1974 to 2024; 45% period, 55% cohort (2026-12-22)
- [x] Draft created on allendowney.com/blog from the Markdown, post 2055 (backup first; figures uploaded as media 2048–2054 with alt text; tags and SEO description set) (2026-12-22)
- [x] Allen revised the draft in the editor and published it, 2026-12-22

**Related:** `articles/beyond_trend_lines/transcript.txt`, `~/YouWouldChooseNow/talks/pydata_global_2026/`

---

## Task 8: When did a species go extinct? (data post)

**Status:** In progress. Post published 2026-12-30: [When did the dodo go extinct?](https://www.allendowney.com/blog/2026/12/30/when-did-the-dodo-go-extinct/). Still open: the social posts, and whether the notebook also becomes a *Think Bayes* example. The research on a new model is paused.

**Context:** Blog idea 008 (`~/AllenDowneyCom/blog_ideas/ideas/008-extinction-dates-fossils.md`), from Wang and Marshall's review of methods (*Biology Letters*, 2016). The last fossil of a species is almost never from its last year, so the extinction date is later than the youngest find, by an amount that depends on how often fossils were preserved and found. It is the German tank problem turned around, so it could also become an example in *Think Bayes*, next to the train problem in Chapter 5. Proposed data: dated mammoth remains from St. Paul Island, Alaska, where DNA in lake sediment gives an independent date; the dodo as a simpler second example. The notebook implements two models, with a constant find rate and with a trend. We also worked on a third model, now paused, for marine fossils over millions of years, where a species can leave no fossils in a region for long periods, because it moved, conditions were wrong, or rock is missing, and then return. The proposal, which was not sent to reviewers: [articles/extinction/plan.md](articles/extinction/plan.md); an earlier, longer version is in [articles/extinction/background.md](articles/extinction/background.md). Sources, choices, results and checks for the first two models: [articles/extinction/working_notes.md](articles/extinction/working_notes.md).

**Checklist, article:**

- [x] Read Wang and Marshall (2016); summary of the estimators and their assumptions in the working notes (2026-12-26)
- [x] Plan: candidate data, proposed model and choices, simulation design, steps (2026-12-26)
- [x] Allen reviews the choices in the working notes (2026-12-26)
- [x] SI Appendix of Graham et al. (2016), from Allen; 23 dates on 16 finds transcribed to `notebooks/extinction_st_paul.csv` (2026-12-26)
- [x] Read the Adaptive Beta paper (Wang et al., 2016), the closest existing model; section on what is new in the working notes (2026-12-26)
- [x] Shortened the notebook: two models, exact dates, mammoths as a second example, no data files; the long version is in `articles/extinction/long_notebook/` (2026-12-28)
- [x] Checked the terms for reusing the St. Paul dates (2026-12-30): nothing to change. The notebook has our own calibrated medians, with a citation. PNAS doesn't require permission for noncommercial use of a paper's tables with a full reference, but does for commercial use, such as a textbook for sale (rights page as archived in 2020; the current page blocks automated access). The dates are also in Neotoma under CC BY 4.0, which allows commercial use with attribution, so use that copy if this becomes a *Think Bayes* example: [St. Paul Island](https://doi.org/10.21233/37t7-fn18), [St. Paul Harbor](https://doi.org/10.21233/4ccf-1t84), [Northeast Point](https://doi.org/10.21233/tw1n-5t15) and Qagnax̂ Cave (site 22546)
- [x] Check the formulas against published results; details in the working notes, including the original Strauss & Sadler paper, from Allen (2026-12-26)
- [x] Notebook `notebooks/extinction.md`: posterior on a grid, classical estimates, dating error, trend in the finds, simulation of coverage, reader test; results in the working notes (2026-12-26)
- [x] Removed the comparison with classical methods from the notebook, at Allen's suggestion; the cut material is in `articles/extinction/classical_methods.md` (2026-12-27)
- [x] Run the notebook on Colab: no errors (2026-12-30)
- [x] Allen reviewed the notebook (2026-12-28)
- [ ] Decide whether it is also a *Think Bayes* example
- [x] Social drafts: `jb/social/extinction_blog.md` (left out of the built site), with a figure (2026-12-30)
- [ ] Allen edits the social drafts and posts them
- [x] Draft `jb/extinction_blog.md`, with a reader test; figures from `articles/extinction/make_post_figs.py` (2026-12-28)
- [x] Notebook and post committed and pushed, d6386cc (2026-12-29)
- [x] Draft created on allendowney.com/blog, post 2076 (backup first; figures uploaded as media 2071–2075 with alt text; tags and SEO description set) (2026-12-30)
- [x] Allen reviewed the draft and published it (2026-12-30): <https://www.allendowney.com/blog/2026/12/30/when-did-the-dodo-go-extinct/>

**Checklist, new model (paused 2026-12-28; the open items are for if we return to it):**

- [x] Proposed a new model, with a find rate that varies over time and extinction as an absorbing state; `articles/extinction/plan.md` rewritten for outside reviewers, and the earlier planning log moved to `articles/extinction/working_notes.md` (2026-12-27)
- [x] Read Thompson et al. (2013) and Kodikara et al. (2021), from Allen; related work in the proposal corrected, notes in the working notes (2026-12-27)
- [x] Read Surovell et al. (2009), on the loss of older remains, from Allen; added to the proposal and the working notes (2026-12-27)
- [x] Chose Alaska and Yukon as the focus, with dates from Guthrie (2006); literature report on periods without finds, and our checks, in `articles/extinction/alaska_yukon.md` (2026-12-27); superseded the same day by the narrower scope, kept as background
- [x] Independent review by a fresh agent; proposal revised to a simpler model with three states, on, off and extinct (2026-12-27)
- [x] Revised the proposal after an outside review from Allen: based on waiting times between finds, with a prior on the extinction date instead of a hazard, and a test that predicts the next gap (2026-12-27)
- [x] Read Alroy (2014), Marshall (1997) and Holland (1995), from Allen; Alroy already uses gaps within a record to interpret the last one, so the proposal's claim of novelty is now narrower (2026-12-27)
- [x] Read Marshall (1994) and Solow's comment on Alroy (2016), from Allen (2026-12-27)
- [x] Settled the priors and scenarios, and compared the on/off model with Alroy's run-based method on simulated records: better scores, but the gaps matter little with fewer than 20 finds; `articles/extinction/comparison.md` (2026-12-27)
- [x] Narrowed the scope to global extinction, with off periods caused by how fossils form, and rewrote `articles/extinction/plan.md` with three questions for reviewers (2026-12-27); the target is now regional extinction, see below
- [x] Read Marshall and Ward (1996) and Holland (2003), from Allen; proposal revised, with a narrower case for the model (2026-12-27)
- [x] Changed the target from global to regional extinction, with movement as one cause of off periods; checked which prior limits matter; revised the proposal after an outside review (2026-12-28)
- [ ] Get the remaining papers, none of them needed before the review: [articles/extinction/papers_to_get.md](articles/extinction/papers_to_get.md)
- [ ] Allen reviews the proposal and sends it to outside reviewers; Marshall, Holland and Alroy are the first choices
- [ ] Search papers citing the closest methods before claiming anything is new
- [ ] If the reviews are favorable, test how much the individual gaps add, and compare with a Weibull model; list in the working notes
- [ ] Decide whether to continue, based on the reviews; if so, choose between the Bay of Biscay ammonites (positions only in figures) and Seymour Island (data available)

**Related:** `~/ThinkBayes2/notebooks/chap05.ipynb`, `~/ThinkBayes2/examples/tank.ipynb`

---
