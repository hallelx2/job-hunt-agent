# Lessons from the reference hunt

Two weeks, December 2026, one owner, one devbox: 1,570 lead rows, 333 applications out (192 emails plus 123 follow-ups, 113 confirmed form and board submissions), 8 email replies, 5 bounces. Each lesson below cost a re-run over hundreds of applications when it was learned late. Each is now built into a script or a template.

## Facts and wording

- **A product is several systems.** Describing a product once, generically, made every CV look the same. Rows per part (API, apps, agent server) and a "parts by role" line in each playbook fixed it. → `evidence.md`, `roles.md`, `% @item:` in the master.
- **Anchor projects fall off.** The fit-to-page cut left the owner's strongest engineering project on only 80 of 330 CVs because it ranked mid-table for most postings. → `config.json` pins.
- **Numbers only from the bank.** A model will round, combine or invent figures that read well. The check compares digits literally with the evidence bank. → `tailor.py check`.
- **Money figures about your own product hurt.** Revenue invites "why do you want a job". User counts are fine. → `banned_terms` and the owner's rule.
- **Years in prose invite arithmetic.** Dropdown gates answer from a start year; prose never states years. → `rules.md`.
- **Never imply a work right.** Sponsorship and authorisation answers come from `person.md` only. → `forms.py` prompt.
- **Stale claims outlive their source.** An old "200+ audited" figure stayed in drafts after the bank changed. Re-measure moving numbers and put superseded wordings in `banned_terms`. → `freshness.md`.
- **Two copies of the rules drift.** The pipeline once carried its own inline rules next to `rules.md`; they disagreed within a week. One source, read at run time. → `common.dossier_bundle()`.

## What to leave out

- **The current job can count against you.** For a company that wants exclusivity, or sees the employer as a rival, the current job lost the application. Omitting it was fine; inventing a replacement or explaining the gap was not. → `guards.py omit`.
- **Confidential work gets one wording.** A stealth client's name appeared in drafts until a single approved line replaced it everywhere and the name became a banned term. → `omit_candidates`, `banned_terms`.
- **Some role types are traps.** Full-time roles at payment companies in the owner's own country conflicted with the current job. Write the refusal down once. → `person.md`, `skip_companies`.

## Voice

- **Generated text sounds generated.** Notes were rewritten against messages the owner had really sent, and the samples file is the ground truth. The owner put it plainly about a study guide: "The way you said it are not the way I sound and speak and so my brain can't pick it up easily." → `guards.py voice`.
- **The close matters most.** The owner's notes end on a humble line and a soft ask for a short call; a confident close read as presumptuous.

## Sending

- **The PDF in Gmail is not always the PDF on disk.** After a re-render, drafts still carried the old CV. Every send now compares the attachment's hash with the local file and re-uploads a stale one. → `mail.py check`, `sendq.gate`.
- **Approval is a quote with a date.** "Okay, start applying" was recorded word for word, with its scope (which batches, until stop). → `mail.approval`.
- **Recipients read email at work.** Sends in each recipient's morning got answered; small businesses ignore weekends. → `sendq.py` windows.
- **Volume needs a breaker.** The cap went from 25 to 100 a day only after bounces stopped the queue automatically. → `mail.breaker`.
- **LinkedIn caps strangers.** Messages to non-connections hit LinkedIn's cap early in the hunt. Email first; LinkedIn notes are short, spread out and drafted.
- **One company, one application.** Two roles at one company read as spray. → `one_application_per_company`.

## Forms and boards

- **CAPTCHAs are the owner's.** Six forms ended in a CAPTCHA; they were logged and handed over, never solved.
- **Board listings and forms can disagree.** Read the company's own form and careers policy before trusting a board's location tag; the form wins.
- **Passwords never touch the transcript.** The browser session signed in with the stored credential read into a variable and passed straight to the page.
- **Some questions are the owner's.** Ten forms asked for something only the owner could give (a salary figure, an own-words answer); they were logged `owner` with the answers drafted.

## Running it

- **Scheduled prompts must be self-contained.** Runs after a compaction remembered nothing; prompts that named their files and restated the rules behaved. → `prompts.md`.
- **Cron sends, the agent prepares.** Sending from the chat stopped whenever a session ended. The scheduler kept going.
- **Replies first, always.** A reply answered the same day is worth more than ten new applications; reports put them on the first line, with an urgent notification.
