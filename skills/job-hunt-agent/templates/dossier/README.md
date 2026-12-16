# Career dossier

This folder is the only source an agent uses to write a CV, a cover note, a form answer or a pitch for you. It holds facts, not finished documents. The agent selects facts, orders them for the role and writes them in your voice. Build it once (see `references/dossier.md` in the skill), then keep it current: every correction you make to a generated CV belongs here, or the next 200 CVs repeat the mistake.

| File | What it holds | Read it |
|---|---|---|
| [rules.md](rules.md) | The rules every output obeys: truth, omissions, voice, format, the checks before handing back | Always, first |
| [person.md](person.md) | Identity, contact lines, current position, standing instructions, your story, how you sound | Always |
| [voice-samples.md](voice-samples.md) | Real messages you approved and sent, word for word | Before any note, email or pitch |
| [evidence.md](evidence.md) | Every claim you can make, as dated proof points with sources and role tags | Always; select from it |
| [roles.md](roles.md) | One playbook per role family: title, angle, lead order, what to cut, honest limits | The playbook for the target role |
| [freshness.md](freshness.md) | Facts that go stale, how to re-measure them, contradictions in older material | Before using any metric marked ⏱ |

`../master.tex` is the typeset master CV: the same evidence, laid out with block markers so the pipeline can reorder and cut. When the two disagree, the one with the later measurement date wins and the other is fixed in the same change.

## Procedure for one tailored application

1. **Read the posting.** Write down the role family, the stack they name, the problem they are hiring to solve, their location and time-zone rules, and anything that screens applicants (a code word, a ban on AI-written applications, a required question). Done when you can say in one sentence what this team needs that it does not have.
2. **Research the company.** Read their site, product, engineering blog or GitHub. Find one specific thing about their product that matches something you built. Done when you have that match and its URL.
3. **Pick the playbook** in `roles.md`. For a role that spans two families, take the lead order from the family the posting stresses in its first paragraph.
4. **Select evidence** tagged for that family. Rank by how directly each answers step 1. Keep 10 to 16 for one page, 18 to 28 for two. Re-measure any ⏱ number older than 30 days, or drop the number and keep the claim.
5. **Write** the CV and the note to `rules.md`.
6. **Check** every line against `rules.md` § Checks. Anything that needs your confirmation goes in a `RISKS` block in the reply, not in the document.

In bulk, `scripts/tailor.py` runs steps 3 to 6 for a batch of leads in one model call each; steps 1 and 2 happen when the lead row is written (`lead_with`, `posting_excerpt`, `what_they_do`).
