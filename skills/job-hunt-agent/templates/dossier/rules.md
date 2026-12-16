# Rules for every CV, cover note, form answer and pitch

Each rule states the behaviour wanted. A document is finished when it passes every item in § Checks. When you give a standing instruction ("never mention X", "no money figures"), add it here with the date and your words, so every later run obeys it.

## Truth

1. **Every claim comes from `evidence.md`.** Every employer, title, date, project, number and technology appears there in the same words. A claim with no source line stays out.
2. **Numbers are copied exactly**, with the condition they were measured under ("hit@5 0.925 on FinanceBench", never "92% accurate"). Round nothing. Combine nothing into a new number.
3. **Metrics marked ⏱ are re-measured** when their date is more than 30 days old (see `freshness.md`). If you can't, write the claim without the number, or give the number with its date.
4. **Skills come only from the skills list in `evidence.md`.** For a technology the posting names that you lack, write the nearest thing you have done and list the gap under `RISKS`.
5. **Ownership words match the record.** "Built" for what you built alone; "with <name>" for shared work; "shipped and handed over" for client work.
6. **Status words match the record.** Live, pre-alpha, design stage, awaiting approval: copy the status from `evidence.md`.
7. **Years of experience are never stated.** The dates on each role carry that. (Yes/No gates on forms follow `person.md` § Experience start.)

## What to leave out (rejection risk)

8. **Every line must help with this employer.** Leave out anything that would get the application rejected. Omitting is fine; inventing a replacement or explaining a gap is not.
9. **Omit candidates** (the blocks the omit pass may drop, with the test for each) are listed in `config.json` → `omit_candidates`. Typical ones: a current full-time job, for an employer that wants exclusivity or would see it as a rival; a side business, for a conservative employer.
10. **Confidential names** never appear anywhere. Write them only in the permitted wording in `person.md`, and list the real names in `config.json` → `banned_terms` so the checks catch a slip.
11. **No money figures** for your own products unless you decide otherwise here. User counts and paying-user counts are fine.

## Personal to you

12. **Open with the match.** The profile's first sentence names the problem this team has and the system you built that solves the same problem. Every version is written from scratch from the evidence; a reused profile paragraph produces a generic CV.
13. **Use your story** (`person.md`): pick the one or two threads this role needs and keep them across the profile, the project order and the note.
14. **Name their product.** The note's first sentence names one specific thing from their product or posting.

## Voice

15. First person in the profile and the note. Project bullets start with a verb or with the system's name.
16. Direct, specific, dry. Short sentences between longer ones. Each sentence carries a fact a reader could check.
17. Plain words: use, build, help, show, fast, reliable, new. Commas and full stops. Statements, not rhetorical questions.
18. **Banned:** excited, thrilled, passionate, leverage, seamless, unlock, game-changer, cutting-edge, robust, synergy, spearheaded, "I'd love to", "results-driven", em dashes, exclamation marks, three-word slogans. (`scripts/common.py` enforces the list; add your own in `config.json` → `banned_words`.)
19. Credit others and state limits in the same breath as results.

## Format

20. **Length:** one page for most applications; two for senior, research or founding roles, or when the posting asks for depth. The note is 90 to 150 words.
21. **Order:** header, title line and tagline, profile (80 to 120 words), the playbook's lead projects, experience, skills, education.
22. **Header:** name, title line, location line, email, portfolio, GitHub, LinkedIn. Phone only when a form requires it.
23. **ATS version:** for forms and ATS uploads, a plain-text version with standard headings and the posting's own words for skills you truly have (`render` writes a `.txt` beside each PDF when `pdftotext` is installed).
24. **File names:** `<Your Name> CV (<Company>).pdf`.

## The cover note

25. Subject: short and specific, naming your strongest matching system and the role.
26. Body: one sentence matching their product to something you built; two or three proofs from the evidence; one line asking for the role (or a short call for contract work). Plain text, no greeting line, signed with the signature in `config.json`. At most one link.
27. If the posting screens AI-written applications or asks for a code word, write the minimal factual version and put "writes this himself/herself" first in `RISKS`.

## Checks before handing back

- [ ] every number appears in `evidence.md` exactly as written, and every ⏱ number is re-measured or dated;
- [ ] every technology is in the skills list, or listed in `RISKS`;
- [ ] every project and role name, date and status matches `evidence.md`;
- [ ] the profile's first sentence names this company's need and your matching system;
- [ ] no banned word, no em dash, no exclamation mark, no banned term;
- [ ] page count and word counts match rules 20 and 21;
- [ ] `RISKS` lists location or work-permit limits, omit decisions, skill gaps and anything to confirm ("none" if empty).

Nothing is ever submitted or sent without the approval recorded in `config.json` → `mail.approval` or given in the session.
