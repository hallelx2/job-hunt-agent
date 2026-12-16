# Tailoring: from a lead row to a CV, a note and an email

```
python3 scripts/tailor.py tailor --jobs 4 [--keys batch.keys]   # one Claude call per 8 leads
python3 scripts/guards.py omit  --keys batch.keys                # what would get this application rejected
python3 scripts/guards.py voice --keys batch.keys                # does the note sound like the owner
python3 scripts/tailor.py check --keys batch.keys                # fix every issue it prints
python3 scripts/tailor.py render --jobs 4 --keys batch.keys      # PDF at the page limit, note.md, email.json
```

Work in batches of about 25 keys (one key per line in a file). Done for a batch when `check` prints `0 leads with issues` and every `pages.txt` is at or under target.

## What the model decides, and what code decides

`tailor` sends the whole dossier, the master CV's block catalogue and a batch of leads to `claude -p` with a JSON schema and every tool switched off. The model can only answer. For each lead it returns: engagement type, a title from the configured list, a tagline, a profile written from scratch, a **rank** of every block by relevance to this posting, the blocks it must **keep**, which **items** of multi-part blocks to show, the email subject and note, a LinkedIn note for Track B, and the **risks** the owner must confirm.

Code does everything that must be exact: escaping for LaTeX, ordering blocks inside each group by the rank, choosing items, dropping omitted blocks, counting pages, and checking facts. Prompts are suggestions; the checks are walls.

## Fitting the page: leaving projects out

The owner's master CV is longer than any one CV should be. `render` builds a removal list for each application:

1. blocks the model did not rank, last in the document first;
2. ranked blocks, least relevant first;
3. pinned blocks (the model's `keep` plus `config.json` → `pins` for this role family), last of all.

Pages fall as removals grow, so `render` binary-searches for the fewest removals that meet the target: one page, or two when the role matches `two_pages_if` (senior, staff, lead, research, founding) or the note is a cold pitch. If one page is unreachable even fully cut, it allows two rather than cut pinned work; if a pinned block had to go, the reason is added to `RISKS`. `pages.txt` records the pages and exactly what was cut, so the owner can see why a project is missing.

The result: each CV carries the most content that fits, ordered for that reader, and every word in it already existed in the master. Nothing is generated to fill space.

## The fact check

`tailor.py check` fails an application when:

- a number in the tagline, profile, note, subject or LinkedIn note is not in `evidence.md`, the master CV or the lead row itself;
- a banned word, an em dash, an exclamation mark or a banned term appears;
- the profile or note is outside its word range, the note has more than one link, or the LinkedIn note is over 300 characters;
- a Track B lead has no LinkedIn note;
- an omitted block's names still appear;
- a contract-type application lacks the configured contract line.

Fix by editing `out/tailor/<key>.json` (or re-running `tailor` for that key after deleting its JSON), then re-check. Never edit the rendered PDF.

## Reading the output

Each `applications/<key>/` holds `<Name> CV (<Company>).pdf` and `.tex`, a `.txt` for ATS paste fields, `note.md` (route, email source, pages, cuts, `CHECK FIRST` risks, subject, note, signature, LinkedIn note) and `email.json` (what `mail.py` drafts). Read every `CHECK FIRST` line before a batch is approved: work-permit wording, a stack gap, an equity-heavy offer, "writes this himself" for postings that ban AI-written applications.

Cost in the reference hunt: about USD 0.15 to 0.20 per lead for tailoring, a few cents more for the guard passes, at batches of eight.
