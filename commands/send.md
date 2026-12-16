---
description: Record your approval and schedule approved batches for sending in each recipient's working hours
argument-hint: <batch numbers> and your approval in your own words
---
Load the job-hunt-agent skill and read references/sending.md. My approval, word for word with today's date: $ARGUMENTS. Write it to config.json mail.approval, run `mail.py check` on the batches and fix or drop any draft with problems, then `sendq.py clear`, `sendq.py tz` and `sendq.py plan`. Make sure the cron line from references/rig.md is installed. Show me the plan in my time zone and theirs.
