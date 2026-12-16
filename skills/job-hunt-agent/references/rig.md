# The rig

A job hunt runs for weeks, sends in other people's working hours and checks replies twice a day, so it lives on a machine that stays on. The reference hunt ran on a small cloud VM (the **devbox**) with Claude Code, T3 Code as the chat front end the owner drove from a phone, a real browser for forms and board logins, and the `gws` CLI for Gmail and Drive. A laptop works too; the cron jobs simply stop when it sleeps.

## Install

| Tool | Why | Check |
|---|---|---|
| Claude Code | every model call goes through `claude -p` with a JSON schema and no tools | `claude --version` |
| Python 3.11+ | the scripts (standard library only) | `python3 --version` |
| `tectonic` | typesets the CVs; fetches LaTeX packages on first run | `tectonic --version` |
| Ghostscript (`gs`) | counts PDF pages for the fit (a byte-count fallback exists) | `gs --version` |
| `pdftotext` (poppler) | optional: a plain-text CV beside each PDF for ATS paste fields | `pdftotext -v` |
| `gws` | Gmail drafts, sends, threads; Drive if you mirror there | `gws gmail users getProfile --params '{"userId":"me"}'` |
| `dig` | mail-server check before a send (falls back to a socket lookup) | `dig +short MX gmail.com` |

`gws` needs scopes `gmail.modify` (drafts, send, read threads) and, for a Drive mirror, `drive`. On a VM with no browser, run its login on a machine with one and copy the token, or use a tunnel for the OAuth callback. Call it by full path in cron (`mail.gws_bin`); cron's PATH does not include `~/.local/bin`.

## Workspace

```
mkdir -p ~/job-hunt && cd ~/job-hunt
cp -r <kit>/templates/dossier . && cp <kit>/templates/master.tex . && cp <kit>/templates/config.example.json config.json
mkdir -p outreach applications out
git init      # the workspace is the record of the hunt: commit after every batch
```

Add `out/`, `applications/**/*.pdf` and anything holding a credential to `.gitignore` if the repo is pushed anywhere. Keep the repo private: it holds the owner's phone, salary floor and every company they applied to.

## Driving it: one long thread plus scheduled tasks

The reference hunt ran one T3 Code thread, "Find AI-Native Developer Roles", for two weeks (about 300 owner and scheduled prompts, 1,500 agent turns). Three things made that work:

1. **One thread holds the hunt.** The owner's short phone messages ("we should be sending more", "I can't relocate", "send it out") land in a thread that already knows the pipeline. Compact it when it grows; the workspace files, not the chat, are the memory.
2. **Scheduled tasks re-enter the thread with a full brief.** Each scheduled prompt restates the standing rules and names every file to read first, so a run that starts after a compaction still behaves (`references/prompts.md` has the four the hunt ran: the daily sweep, the morning and evening reply reports, the board sweep every two hours).
3. **Cron does the sending, not the agent.** `sendq.py tick` every five minutes is deterministic and survives sessions ending. The agent prepares and clears; the scheduler sends.

Any agent front end with a persistent thread and a scheduler works the same way (Claude Code with `/loop` or `/schedule`, a cloud routine, a tmux session plus cron). What matters is the split: judgement in the thread, sending in cron, state in files.

## Cron

```
*/5 * * * * cd $HOME/job-hunt && PATH=$HOME/.local/bin:/usr/bin:/bin python3 <kit>/scripts/sendq.py tick >> out/sendq/cron.log 2>&1
```

Stop everything with `python3 <kit>/scripts/sendq.py stop`; the owner can do that from a phone through the thread.

## The browser

Forms, Wellfound, YC Work at a Startup, LinkedIn and portals need a real signed-in browser. Use the agent's browser tool (Claude in Chrome, T3 Code's browser, or Playwright on real Chrome with its sandbox on) in a profile used only for the hunt. The owner signs in once; the agent reuses the session. Never solve CAPTCHAs and never type a password into the transcript.

## Notifications

Have the scheduler or agent push a phone notification on a reply (the hunt used a desktop/phone notify hook with `--urgent` for replies). A reply answered within hours is worth more than ten new applications.
