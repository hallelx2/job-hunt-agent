<h1 align="center">job-hunt-agent</h1>

<p align="center"><b>A job hunt that runs in Claude Code.</b><br>
One file of facts about you. A new CV for every role, with every number checked.<br>
Applications go out only when you say so, in the reader's working hours.</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-1b2a4a?style=flat" alt="MIT license"></a>
  <a href="https://claude.com/claude-code"><img src="https://img.shields.io/badge/runs_in-Claude_Code-c99a2e?style=flat" alt="Runs in Claude Code"></a>
  <img src="https://img.shields.io/badge/python-3.11%2B-1b2a4a?style=flat" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/dependencies-none_beyond_stdlib-1b2a4a?style=flat" alt="No Python dependencies">
</p>

<p align="center">
  <a href="#try-it-on-one-job"><b>Try it on one job</b></a> &nbsp;·&nbsp;
  <a href="#install"><b>Install</b></a> &nbsp;·&nbsp;
  <a href="#commands"><b>Commands</b></a> &nbsp;·&nbsp;
  <a href="#how-it-works"><b>How it works</b></a> &nbsp;·&nbsp;
  <a href="skills/job-hunt-agent/references/lessons.md"><b>Lessons</b></a>
</p>

<p align="center"><img src="assets/funnel.svg" alt="One real hunt, 4 to 16 December 2026: 1,708 leads screened, 437 eligible with one real match, 433 tailored applications sent, 14 email replies" width="760"></p>

Most AI job tools do one of two things: rewrite a CV you already have, or fire the same application at a thousand forms. This one was built for, and run on, a real search. It treats a job hunt as a small operation: a researched lead list, a CV written for each reader, claims you can defend in an interview, and sending you control.

> **Fewer invented claims. More applications you'd stand behind. You approve every send.**

## Try it on one job

Paste one posting you were about to apply to. The templates hold a fictional candidate, so this runs before you have written a word about yourself.

```bash
git clone https://github.com/hallelx2/job-hunt-agent && cd job-hunt-agent
python3 skills/job-hunt-agent/scripts/init.py ~/job-hunt && cd ~/job-hunt
python3 ~/job-hunt-agent/skills/job-hunt-agent/scripts/one.py https://jobs.ashbyhq.com/<company>/<posting-id>
```

About a minute and USD 0.25 later you have `applications/<company-role>/`: a one-page PDF CV, the note, the email, and `pages.txt` saying which projects were cut to fit and why. Ashby, Greenhouse and Lever links work. Nothing is sent.

<p align="center"><img src="assets/cv-sample.png" alt="A tailored one-page CV for the fictional candidate, written for an AI Platform Engineer posting: profile written for the role, projects ranked for it, every number traceable to the evidence bank" width="560"><br>
<sub>The fictional candidate's CV for a live AI Platform Engineer posting. Every figure on it is in the candidate's evidence bank.</sub></p>

## What it will not do

- **Invent.** A number in the CV, note or subject that is not in your evidence bank fails the check, and the application does not render.
- **Send without you.** Drafts are free. The scheduler refuses to send until your approval is written down with its date, and it re-reads every Gmail draft before it goes: right address, the attached PDF byte-identical to the current CV.
- **Guess an email address.** Only addresses a company or person published, with the source recorded.
- **Solve a CAPTCHA, create an account, or type a password into the transcript.** Those are logged and handed to you.
- **Claim a work right you have not stated,** or write your years of experience in prose.
- **Apply twice to one company.**

## Install

**As a Claude Code plugin** (adds the slash commands):

```
/plugin marketplace add hallelx2/job-hunt-agent
/plugin install job-hunt@job-hunt-agent
```

**As a plain skill:**

```bash
git clone https://github.com/hallelx2/job-hunt-agent ~/job-hunt-agent
ln -s ~/job-hunt-agent/skills/job-hunt-agent ~/.claude/skills/job-hunt-agent
```

You need Claude Code, Python 3.11+ and [`tectonic`](https://tectonic-typesetting.github.io). Ghostscript and `pdftotext` are optional. For email you need the [`gws`](https://github.com/googleworkspace/cli) CLI signed into your Gmail. `python3 skills/job-hunt-agent/scripts/init.py --check` tells you what is missing.

## Commands

| Command | What it does |
|---|---|
| **`/job-hunt:try <url>`** | One posting in; a screened lead, a tailored CV, a note and an email out |
| **`/job-hunt:setup`** | Creates the workspace, reads your old CVs and profiles, interviews you for the rest |
| **`/job-hunt:sweep`** | Finds new roles: company job boards in bulk, remote feeds, HN Who is hiring |
| **`/job-hunt:apply`** | Tailors, checks and renders new leads, drafts emails, prepares forms |
| **`/job-hunt:send <batches> <your approval>`** | Records your approval and schedules sends in each recipient's morning |
| **`/job-hunt:report`** | New replies first, then sent, queued and held counts, and what waits on you |
| **`/job-hunt:rule <rule>`** | Turns a correction into a standing rule and re-applies it to every unsent application |
| **`/job-hunt:prep <company>`** | A study pack for an interview or assessment, built from your own projects, in your words |

Without the plugin, say the same things to Claude with the skill loaded: "sweep for new roles", "tailor the new leads", "report".

## How it works

```
 dossier/                                master.tex
 facts, dates, sources, voice, rules     the richest true CV, in marked blocks
        │                                       │
        ▼                                       ▼
 sweep ──► outreach/jobs-*.csv ──► tailor ──► guards ──► check ──► render ──► applications/<key>/
 ATS APIs,  one row per lead:       Claude     omit,      every     fewest       CV PDF, note,
 feeds,     eligibility quoted,     ranks and  voice      number    cuts to      email, cut list
 boards     one real match          writes                traced    fit the page
                                                                         │
                     email: mail.py draft ──► you approve ──► sendq.py (cron, recipient's hours)
                     forms: forms.py prep ──► you approve ──► the browser, CAPTCHAs left to you
                     replies, follow-ups, board.py ◄─────────────────────┘
```

**The dossier, not a CV, is the input.** Seven short files: who you are and what you will not do (`person.md`), every claim with a date and a source (`evidence.md`), one playbook per role family (`roles.md`), writing rules, messages you really sent, and which numbers go stale. A correction made once reaches every later application. [How to build it](skills/job-hunt-agent/references/dossier.md).

**The model ranks; code cuts.** Claude reads the posting and ranks every block of your master CV by relevance, picks which parts of a multi-part project to show, and writes the profile and note. A script then removes the least relevant blocks until the CV fits one page (two for senior and research roles), never cutting the projects you pin for that role family, and writes down what it cut. [Details](skills/job-hunt-agent/references/tailoring.md).

**Two guard passes before the check.** One asks what in this CV would get you rejected by this employer (a current job a rival would dislike, a stealth client) and leaves it out, inventing nothing in its place. The other rewrites the note against messages you actually sent, so it sounds like you.

**Sending is a scheduler, not a chat.** A cron job sends approved drafts in each recipient's morning, at most your daily cap, and stops itself if bounces spike. Follow-ups go once, five working days later, in the same thread. [Details](skills/job-hunt-agent/references/sending.md).

## Features

| | |
|---|---|
| **Bulk sourcing** | Public job APIs of Ashby, Greenhouse and Lever for any list of companies (one run read 18,420 postings from 1,841 companies), plus Remotive, RemoteOK, Himalayas, Jobicy, We Work Remotely and the HN hiring thread |
| **Eligibility you can trust** | Location words quoted from the posting; Europe or EMEA rows wait for a confirmed reading before anything is tailored |
| **Per-role CVs** | Ranked blocks, chosen items, pinned anchors, fit-to-page by binary search, ATS text beside every PDF |
| **Fact check** | Every digit traced to the evidence bank; banned words, em dashes, banned names, length limits |
| **Omit and voice guards** | Leaves out what hurts with this employer; rewrites in your voice from real samples |
| **Email channel** | Gmail drafts with the CV attached, batches, live-draft check, follow-ups, reply detection |
| **Scheduler** | Recipient time zones, job and pitch windows, daily cap, per-tick cap, bounce breaker, stop switch |
| **Forms** | Live Greenhouse and Ashby questions, every answer drafted from the dossier with its source, verdict apply / skip / owner |
| **Board** | One self-contained HTML page of every lead and application, filterable, with your manual statuses merged in |

<details>
<summary><b>Three tracks, not one</b></summary>

- **Track A, apply directly**: a live posting you can use from where you live.
- **Track B, outreach**: a strong fit with no usable route. Find the founder; a short pitch plus a LinkedIn note under 300 characters, drafted for you to send.
- **Track C, small businesses**: for freelancers. Businesses still doing repeatable work by hand, each pitch naming two verified specifics.

[Sourcing guide](skills/job-hunt-agent/references/sourcing.md)
</details>

## Make it yours

1. `/job-hunt:setup`, or follow [references/dossier.md](skills/job-hunt-agent/references/dossier.md) by hand: gather every old CV and profile, write the evidence bank, answer the interview questions, paste five real messages.
2. Turn your longest true CV into `master.tex` with block markers (`%% block: id | group: g | tags: A,B` … `%% end: id`).
3. Pick a niche and write one playbook per role family: [references/niche.md](skills/job-hunt-agent/references/niche.md).
4. Edit `config.json`: your eligibility regexes, pins, banned terms, mail limits.

## Cost

Measured on the reference run with Claude through Claude Code: about USD 0.15 per tailored application, USD 0.07 to 0.09 per batch for each guard pass, and about USD 0.02 per posting screened. Sending, scanning and rendering cost nothing beyond the machine.

## Privacy

Everything lives in your workspace folder, on your machine. Text goes from there to Claude and to the job sites and Gmail you point it at, nowhere else. There is no server, account or telemetry. The workspace holds your phone number, salary floor and every company you applied to: keep its repository private (`init.py` writes a `.gitignore` for the generated files).

## Run it unattended

The reference run used an always-on VM: Claude Code, a long-lived chat thread on [T3 Code](https://github.com/pingdotgg/t3code) driven from a phone, scheduled prompts for the daily sweep, reply reports and board sweeps, and cron for sending. [references/rig.md](skills/job-hunt-agent/references/rig.md) and [references/prompts.md](skills/job-hunt-agent/references/prompts.md) have the setup and the prompts.

## Project structure

```
.claude-plugin/          plugin and marketplace manifests
commands/                the /job-hunt:* slash commands
skills/job-hunt-agent/
  SKILL.md               the loop, with a completion check per step
  references/            rig, dossier, niche, sourcing, tailoring, sending, forms, after-the-reply, prompts, lessons
  scripts/               init, one, tailor, guards, scan_ats, feeds, mail, sendq, forms, board
  templates/             dossier, master.tex, config, lead sheet, company list (a fictional candidate)
tests/                   offline tests: blocks, cut order, fact check, eligibility, leads, scheduling, a real render
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Seventeen offline tests, no model calls and no network. One of them typesets a CV, so it needs `tectonic`.

## Contributing

New job boards, ATS readers, CV templates and better checks are the most useful contributions. See [CONTRIBUTING.md](CONTRIBUTING.md). If it helped you get hired, [tell the story](https://github.com/hallelx2/job-hunt-agent/issues/new?template=it-worked.yml): it helps the next person decide whether to trust it.

> [!NOTE]
> An independent project. It is not affiliated with, endorsed by or maintained by Anthropic; Claude Code is named only as the tool it runs in. Follow each job site's terms, and read every application before you approve it: you are the one applying.

## Licence

MIT. See [LICENSE](LICENSE).
