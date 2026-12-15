# Building the dossier

The dossier replaces "here is my CV, rewrite it for this job". A CV is a finished document: every tailored copy inherits its choices and its mistakes. The dossier holds facts with dates and sources, a voice, and rules, and the agent assembles a new CV from it for each role. The time goes in once, here; after that, each application costs one model call.

## 1. Collect everything

Gather every version of the owner's story into `dossier/_sources/` (delete it when the dossier is done):

- every CV and cover letter they have, oldest included (old ones list work the new ones dropped);
- LinkedIn profile, portfolio, GitHub profile and pinned repos, personal site, articles, talks, papers;
- product dashboards and admin tools that hold live numbers (users, paying users, uptime);
- messages they sent and were happy with: cold emails, LinkedIn notes, proposals, word for word.

## 2. Write the evidence bank

For every project, job and result, one row per checkable claim in `evidence.md`: the claim in plain words, role tags, the date it was true, and where it can be checked. Rules that make it work:

- **One system, one row set.** A product with an API, mobile apps and an agent server gets rows for each part, so a mobile CV can lead with the apps and an agent-tooling CV with the server. A product described once, generically, produces generic CVs.
- **Numbers carry their condition.** "hit@5 0.925 on FinanceBench", never "92% accurate". The check script compares digits literally, so the bank's wording is the wording every CV uses.
- **Measure what you can now.** Count commits, tests, lines, merged PRs, users from the live source and date it. Mark numbers that move with ⏱ and say how to re-measure them in `freshness.md`.
- **Disagreements are findings.** When two sources disagree (a title on LinkedIn, a date on an old CV, a stack the master no longer lists), put the claim under "Unconfirmed" with the question and ask the owner. Record the answer and which source wins in `freshness.md`.
- **The skills list is closed.** Only technologies the owner has shipped with go in the skills section; the check flags any skill outside it.

## 3. Interview the owner

Ask what no file says, one short batch at a time, and write each answer into `person.md` with the date and their words:

- current job, whether it allows outside work, who it competes with;
- anything confidential (a client, an employer in stealth) and the one wording allowed for it;
- work rights, sponsorship, relocation, time zones they will work, salary floor, equity-only yes or no;
- when they started engineering (for "years of experience" dropdowns; prose never states years);
- what must never appear (revenue of their own product, a past employer, a project they are not proud of);
- the roles they want, and the roles they will take for income.

The reference hunt added most of these mid-hunt, after a draft got one wrong. Asking up front saves a re-tailoring pass over hundreds of applications.

## 4. Voice samples

Paste five to ten messages the owner wrote or approved without edits, with recipient and date, then distil what they share (how they open, what evidence they use, how they close) in four or five lines at the top. Generated text is never a sample. The voice pass rewrites drafts against these, and owners notice immediately when a note "doesn't sound like me".

## 5. Rules and the master CV

Copy `templates/dossier/rules.md` and edit it to the owner: their banned words, their omit rules, their page lengths. Then build `master.tex` from the evidence: the richest true CV possible, two to three pages, with every optional section and project wrapped as a block (`%% block: id | group: g | tags: A,B` … `%% end: id`) and every alternative bullet of a multi-part product marked `% @item: id`. The pipeline only reorders and cuts: whatever is in the master is the ceiling for every CV.

Check the master compiles alone (`tectonic master.tex`) and `tailor.py blocks` lists what you expect. Done when an agent could write a CV for any of the owner's role families without asking a question.

## Keeping it alive

Every correction the owner makes to a generated document is a dossier edit. "I've been engineering since 2021", "no money figures for my products", "I can't relocate to Korea right now" each went into `person.md` or `rules.md` the moment they were said, and the next run's checks enforced them across every unsent application.
