# Forms, portals and boards that need a login

## ATS forms (Greenhouse, Ashby)

```
python3 scripts/forms.py prep <keys>     # fetch the live form, draft every answer -> out/forms/<key>.json
python3 scripts/forms.py show <key>      # answers in form order
```

`prep` reads the form's real questions from the ATS API (required flags, choice options, file fields), then drafts each answer from the dossier: contact fields from `person.md`, work-right and sponsorship answers exactly as the owner stated them, "decline to answer" for demographic questions, years gates from the experience-start rule, free text in the owner's voice reusing the tailored note. Its verdict is `apply`, `skip` (the form screens the owner out) or `owner` (a salary figure, a reference, a video or an own-words essay only the owner can give).

Then, in the browser: open the form, fill it from the JSON, upload the tailored PDF, check every field against `show`, submit, and confirm the confirmation page or email. Log the outcome:

```
python3 scripts/forms.py done <key> confirmed "confirmation page seen"
python3 scripts/forms.py done <key> captcha "hCaptcha on submit"        # the owner finishes it
python3 scripts/forms.py done <key> owner "asks for salary in EUR"
```

Done for a form when it is logged with one of those statuses. Submitting forms needs the owner's approval like sending email; the reference owner gave it per company at first ("can you fill for X while I approve"), then as standing approval.

Forms that refuse automation (Google Forms with hidden validation, portals that reject scripted posts) are handed to the owner with the link and the answers ready to paste.

## Wellfound and other signed-in boards

Wellfound's own data (Dec 2026) gave the playbook the reference hunt ran every two hours:

1. **A note written for that company** doubled the interview rate. 600 to 900 characters: what the company builds, in its own terms; two proofs with numbers from the matching playbook; one line on availability and location.
2. **Speed.** Day-one applications matched more often than day-three ones. Sweep newest first, roles posted in the last seven days.
3. **A follow-up to the founder** naming one specific overlap, at most 300 characters. Drafted into a file; the owner sends it.
4. **A profile that keeps changing.** Update it weekly with new numbers; updates after rejections raised the match rate.

Filters: remote, "hide jobs that don't accept applications from <city>", cash compensation (skip equity-only), not already applied. Cap: 6 per run and 20 a day on Wellfound; volume stays on email and forms. Log each application to `outreach/form-applied.jsonl` with `source: wellfound`. Read the board's messages on every reply check; a reply is reported first.

The same shape works for YC Work at a Startup, Otta and LinkedIn Easy Apply: search, filter to eligible and new, a note per company, apply, log, draft the founder follow-up.

## Credentials

The owner signs in. When a stored password must be typed by the agent, read it into a variable and type it without echoing it; never put it in a prompt, a log or a commit. Account creation, password resets and anything with a CAPTCHA are the owner's.

## Expert networks and talent platforms

These need a profile per platform and often an assessment. Prepare the full profile text from the dossier (headline, summary, skills from the closed list, project bullets, rate if the owner set one) and list it for the owner; they sign up and take the test. Check each platform's payout methods for the owner's country in its own FAQ before recommending it, and write "unchecked" when the page doesn't say.
