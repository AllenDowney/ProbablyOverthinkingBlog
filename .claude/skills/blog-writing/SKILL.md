---
name: blog-writing
description: Write or revise reader-facing prose in this repo, for blog posts (jb/*.md) and for the markdown cells of notebooks readers will open on GitHub or Colab (notebooks/*.md). Use when Allen asks to draft, outline, revise or review a post or a notebook's text, to write a notebook's introduction, summary or transitions, or to turn a notebook into an article.
---

# Writing for the blog

Posts in `jb/` go to the Probably Overthinking It blog and the Jupyter Book site. Notebooks in `notebooks/` are read on GitHub and run on Colab, often by someone who followed a link from a post. Both are written for readers outside this repo. The planning docs, the board and our conversations are not part of what they read.

## Audience

Decide who the piece is for before writing, and tell Allen in one line ("Written for: PyMC users who know what MCMC is").

- A post is for the blog's readers: curious and numerate, many of them data scientists, students or people who read *Probably Overthinking It*. Don't assume Bayesian statistics, PyMC or a particular field unless the post is explicitly technical. They come for an interesting question and a clear answer, and they will stop reading at the first paragraph they can't follow.
- A notebook is for someone who wants the details and may run the code. Assume Python, NumPy, pandas and Matplotlib. For a technical notebook, say at the start what the reader should already know (for the Cauchy notebook: PyMC and the basics of MCMC), and define everything beyond that at first use, such as tree depth, E-BFMI and tail $\hat{k}$.
- Neither reader has the repo. No links to `articles/`, `plan.md`, `PROJECT_BOARD.md` or other planning files, no task numbers, no file paths except the ones a reader uses (a data file the notebook downloads, the Colab link).

## What goes in, what stays in planning

Report the method I ended up with, not how I got there, and not how carefully I chose it. The planning doc records the alternatives considered, the order in which choices were made, checks that came out fine, and bugs in our own code. A reader needs none of that.

- A choice goes in when the reader needs it to read a result correctly, stated as part of the method: "I used the same settings as the case study: 1,000 tuning steps, …".
- Leave out statements about the process: "These were settled before running anything", "decided before looking at the results", "as planned". Choosing methods before seeing results is how we work; announcing it to readers sounds defensive and tells them nothing about the question.
- Something the reader can notice stays in, with an explanation: a result that differs from the source being replicated, a number that differs from an earlier post, a genuine limitation.
- When replicating someone's work, problems found in the original (such as the $\hat{k}$ bug and the gamma rate in Betancourt's contour plots) go in briefly and respectfully, where they affect what the reader sees.
- Include a result only if it answers a question the reader has. Analysis we happened to do is not a reason.

## Structure

- Posts: YAML front matter with `title` and `description`, an `#` title, then an italic one-sentence summary line (`*Summary: …*`) that gives the answer, then the story. See [jb/fertility_blog.md](../../../jb/fertility_blog.md) and [jb/abundance_blog.md](../../../jb/abundance_blog.md).
- Open with the question and why anyone would care, in plain terms, before any method.
- Each section, and each paragraph within it, opens with its purpose: what question this part answers, or why we're doing this step. "To see whether the reparameterizations are faster, I compared…" rather than a heading followed by a list of settings. After the purpose: what I did, the result, what it means.
- A section heading names the question or the topic in the reader's words, not ours ("Choices", "Diagnostics" are our labels; "How I ran the comparison" or "Do the fits pass the usual checks?" are the reader's).
- Results before explanations: state what happened, then why.
- Notebooks: the introduction says what the notebook does and for whom, then the Colab link. Code cells are introduced by a sentence that says what the next cell does and why; after a result, say what it shows. Write the summary last, after the results are settled.
- Plots in posts: MyST figure directive with a caption, image in `jb/figs/`. Use a plot when it says something a table can't.

## Voice and style

- First person singular for what Allen did and decided ("I collected", "I used"). Inclusive "we" or "let's" is fine when walking the reader through code.
- Define every term at first use, in the reader's language. Our shorthand ("Alt 2", "the nominal fit", "the polling method") is not the reader's until the text introduces it.
- Use enough words to be clear. Keep the signposting that shows where the argument is going; don't compress a step into a clause whose subject is unclear.
- People are the agents. A person compares, chooses, decides and concludes; a model estimates and a plot shows.
- Use the connective that states the relation (so, because, but, a colon) instead of "and" between clauses that aren't a list.
- No announcements of importance: cut "it's worth noting", "importantly", "to be clear".
- No bold for emphasis; italics only where a word really needs marking. Bold for a term at its definition is fine.
- One sentence per line in posts and notebook markdown (the repo's convention), no other hard wrapping.
- American spelling. Numbers in the text match the outputs; check each one against the notebook before handing over a draft.
- Credit and link the work being discussed. For a replication, state the source's license and what was reused.
- When a post says where to buy one of Allen's books, follow the affiliate-link rule in his global instructions. To find earlier posts to link, use the related-articles skill.
- Posts go to WordPress or Substack by copy and paste, so keep math to a minimum and make what remains paste as plain HTML: see the user-level blog-math skill. Notebooks can use any math.

## Process

1. Outline the argument before writing prose: for each section, the question it answers, what the reader must already know and where the piece told them, the method, the result, and what it means. Give the outline to Allen when the piece is new or the structure is changing.
2. Draft from the outline, checking each paragraph against the rules above.
3. Reader test before Allen sees the draft: run a fresh agent (general-purpose) with only the reader-facing text (the post, or the notebook's markdown cells with short summaries of the outputs) and the Audience section above for that piece. Ask it to play the reader and list, by line: every sentence it can't follow from that background and what came before; every term used before it's defined; every paragraph whose purpose isn't clear from its first sentence; every sentence where a thing does what a person does; anything that refers to our process or files rather than the subject. Fix what it finds, then hand the draft to Allen.

## Example

Before, in the Cauchy notebook:

```text
## Choices

These were settled before running anything, from what each option measures.

- Sampler: nutpie, which is dynamic HMC like Stan's sampler. The settings follow the case study: …
```

The heading is our label, the first sentence describes our process, and nothing says why the reader needs the list. After:

```text
## How I ran the comparison

To compare the four implementations fairly, I ran each of them with the same sampler and the same settings, following the case study as closely as PyMC allows.
```

followed by the settings, each with the reason the reader needs it (for example, why the run times can't be compared with Stan's directly, so the comparison is about rankings).
