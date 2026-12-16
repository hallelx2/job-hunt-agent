---
description: Tailor, check and render CVs and notes for new leads, then draft emails and prepare forms
argument-hint: [keys file or company names]
---
Load the job-hunt-agent skill and run steps 5 and 6 for $ARGUMENTS (default: every new apply row, in batches of 25): tailor, guards omit, guards voice, check until it prints 0 issues, render; then `mail.py draft` and `mail.py batch` for published addresses and `forms.py prep` for forms. Scripts are in ${CLAUDE_PLUGIN_ROOT}/skills/job-hunt-agent/scripts. Nothing is sent. Show me each batch: company, address, subject, first line, and the CHECK FIRST risks.
