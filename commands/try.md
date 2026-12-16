---
description: Try the pipeline on one job posting URL (Ashby, Greenhouse or Lever) and get a tailored CV and note
argument-hint: <posting URL>
---
Load the job-hunt-agent skill. Run `python3 ${CLAUDE_PLUGIN_ROOT}/skills/job-hunt-agent/scripts/one.py $ARGUMENTS` from the workspace (create one with `python3 ${CLAUDE_PLUGIN_ROOT}/skills/job-hunt-agent/scripts/init.py` first if there is no config.json here). Then show me: the CV's first page as an image if you can render it, the note, what was cut to fit the page and why, and every CHECK FIRST risk. Send nothing.
