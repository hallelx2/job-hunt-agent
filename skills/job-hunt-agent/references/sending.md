# Sending: email, the scheduler, follow-ups and replies

Email is the fastest route wherever a company publishes an address: it reaches a person, carries the tailored PDF, and replies arrive in a thread the scripts can read.

## The batch cycle

```
python3 scripts/mail.py draft <keys>          # Gmail drafts, CV attached, one per address
python3 scripts/mail.py batch N <keys>        # at most 25 keys per batch
python3 scripts/mail.py show N                # show the owner: company, address, subject, first line
python3 scripts/mail.py check N               # read the live drafts back from Gmail
```

Show the owner each batch until they grant standing approval. Then either send by hand on their "send batch N" (`mail.py send N`, which re-checks first), or record the approval and let the scheduler send:

```
# config.json → mail.approval: "2026-12-05, owner: 'okay, start applying' (batches 2-10 and each new batch that passes the checks)"
python3 scripts/sendq.py clear <keys>         # only cleared drafts are ever sent
python3 scripts/sendq.py tz                   # recipient time zones (Claude reads company and location)
python3 scripts/sendq.py plan                 # when each one goes, in both time zones
```

Done for a batch when every key is cleared, has a time zone and appears in `plan` within the next few days.

## What the scheduler enforces

`sendq.py tick` (cron, every five minutes) sends a draft only when:

- an approval is recorded and `out/sendq/STOP` does not exist;
- its current subject, body and address hash match what `clear` passed (any later edit needs a new `clear`);
- the recipient's domain has a mail server;
- the live Gmail draft passes `mail.py check`: right recipient, attached PDF byte-identical to the local CV, body identical to `email.json`, no banned term in the body or the CV source. A stale PDF or body is re-uploaded once and re-checked; anything else is held for six hours and reported;
- it is inside the recipient's window: job applications 08:00 to 11:00 their time, Monday to Saturday; small-business pitches 09:00 to 11:00, Monday to Thursday;
- the owner's daily cap is not reached (follow-ups count), at most three per tick, 20 seconds apart.

The **bounce breaker** reads delivery failures every 30 minutes, marks the email bounced (never followed up), and writes STOP when bounces pass the day limit or 15% of the last 40 sends. A burst of bounces is how a Gmail account gets flagged; stopping costs a day, a flagged account costs the hunt.

## Volume

The reference hunt started at 25 a day, then raised the cap to 100 on the owner's request ("We should be sending more in a day"). Over 10 days that sent 192 first emails and 123 follow-ups with 5 bounces. Raise the cap only with: published addresses only, one email per company, plain-text bodies written per company, sends spread over each recipient's morning, and the breaker on. A mail merge, a guessed address or a tracking pixel is what turns volume into spam.

## Follow-ups

`mail.py followups` (the scheduler runs it daily) drafts one short follow-up in the same thread five working days after a send with no reply. It goes through the same queue. One follow-up per company, ever.

## Replies

The scheduler runs `mail.py replies` at two local times and appends new ones to `outreach/replies-new.md`. Report each to the owner straight away with the sender and a snippet, and push a notification. Draft the answer in the owner's voice; the owner sends it (a reply in an existing conversation speaks for them in a way a first application does not). Mark statuses the scripts cannot see (a phone call, a LinkedIn reply, a rejection on a portal) in `outreach/status-overrides.json` so `board.py` shows them.

## LinkedIn

LinkedIn caps messages to people outside your network (the reference hunt hit the cap early). Use it for Track B connection notes of 300 characters or fewer, spread over days, drafted for the owner to send or sent under a written standing permission that names its limits. Email first wherever an address is published.
