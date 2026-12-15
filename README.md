# job-hunt-agent

A Claude Code skill and a set of scripts for running a job hunt the way a small team would: one source of truth about you, a CV written for every role, every claim checked, applications sent in the recipient's working hours, replies caught the same day.

It is the rig one engineer used for two weeks in December 2026, with their personal details taken out. In that run it produced 1,570 screened leads, sent 333 applications (192 emails, 123 follow-ups, 113 confirmed form and board submissions) and got 8 email replies, with 5 bounces.

## How it works

```
dossier/  (facts, dates, sources, voice, rules)          master.tex  (the richest true CV, in marked blocks)
     │                                                         │
     ▼                                                         ▼
sourcing ──► outreach/jobs-*.csv ──► tailor ──► guards ──► check ──► render ──► applications/<key>/
(ATS APIs,     (one row per lead,     (Claude      (omit,    (numbers   (fit to     CV PDF, note, email
 feeds,         eligibility quoted,    ranks and    voice)    traced to  one page)
 boards)        one real match)        writes)                evidence)
                                                                                      │
                                     email: mail.py draft ──► your approval ──► sendq.py (cron)
                                     forms: forms.py prep ──► browser, your approval
                                     replies, follow-ups, board.py ◄──────────────────┘
```

- **The dossier, not a CV, is the input.** Every fact has a date and a source. The agent writes each CV from it, so a correction made once reaches every later application.
- **The model ranks, code cuts.** Claude ranks your projects for each posting and writes the profile and note. A script then removes the least relevant blocks until the CV fits the page, never cutting the projects you pin, and records what it cut.
- **Every number is checked.** A figure that is not in your evidence bank fails the application.
- **Nothing leaves without you.** Drafts are free. Sends need your recorded approval, and the scheduler re-checks every draft against Gmail before it goes.

## Quick start

Requirements: Claude Code, Python 3.11+, `tectonic`, Ghostscript; the `gws` CLI for email.

```
git clone https://github.com/hallelx2/job-hunt-agent ~/job-hunt-agent
ln -s ~/job-hunt-agent ~/.claude/skills/job-hunt-agent

mkdir ~/job-hunt && cd ~/job-hunt
cp -r ~/job-hunt-agent/templates/dossier . && cp ~/job-hunt-agent/templates/master.tex .
cp ~/job-hunt-agent/templates/config.example.json config.json
mkdir -p outreach applications out
```

Then open Claude Code in `~/job-hunt` and say: "Load the job-hunt-agent skill and help me build my dossier." The skill walks through the rest: dossier, niche, sourcing, tailoring, applying, reporting.

To see the pipeline work before filling in your own facts, the templates ship with a fictional candidate:

```
cp ~/job-hunt-agent/templates/outreach/jobs-template.csv outreach/jobs-sample.csv
python3 ~/job-hunt-agent/scripts/tailor.py all     # about USD 0.20 and a minute
open applications/*/                                # the CV, the note, what was cut
```

## What is in here

| Path | What it is |
|---|---|
| `SKILL.md` | the loop the agent follows, with a completion check per step |
| `references/` | how to do each step: rig, dossier, niche, sourcing, tailoring, sending, forms, after the reply, prompts, lessons |
| `scripts/tailor.py` | leads, tailoring with Claude, fact check, render with fit-to-page |
| `scripts/guards.py` | the omit pass (what would get you rejected) and the voice pass |
| `scripts/scan_ats.py` | bulk scan of Ashby, Greenhouse and Lever boards, eligibility filter |
| `scripts/feeds.py` | Remotive, RemoteOK, Himalayas, Jobicy, We Work Remotely, HN Who is hiring, plus Claude screening |
| `scripts/mail.py` | Gmail drafts, batches, live-draft check, send, follow-ups, replies |
| `scripts/sendq.py` | the cron scheduler: approval gate, recipient time zones, caps, bounce breaker |
| `scripts/forms.py` | Greenhouse and Ashby form questions, drafted answers, submission log |
| `scripts/board.py` | one HTML board of every application and its status |
| `templates/` | dossier files, master CV, config, lead sheet, company list |

## What it will not do

Guess email addresses, solve CAPTCHAs, send LinkedIn messages without you, state a work right you have not stated, or put a number in your CV that you cannot back. Those limits are what kept the reference run's bounce rate under 2% and its applications credible.

## Licence

MIT. See `LICENSE`.
