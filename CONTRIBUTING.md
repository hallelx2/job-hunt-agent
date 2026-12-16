# Contributing

Thank you for helping. The most useful contributions, in order:

1. **A new source.** A job board or ATS with a public feed or API: add a reader to `scripts/feeds.py` or `scripts/scan_ats.py` that returns the same fields as the others (company, title, location, url, posted, text, comp).
2. **A better check.** Anything that catches a false or harmful claim before it leaves: `tailor.problems`, `mail.check`, `sendq.gate`.
3. **A CV template.** A `master.tex` variant with the same block markers and placeholders (`<<TITLE>>`, `<<TAGLINE>>`, `<<PROFILE>>`).
4. **A lesson.** Something your hunt taught you, for `references/lessons.md`, with what it cost and what now prevents it.

## Rules for changes

- Python standard library only. The scripts run on a fresh VM with nothing but Python, `claude` and `tectonic`.
- Every model call goes through `common.claude_json`: a JSON schema, no tools, page text passed as data.
- Nothing new may send, submit or message anyone without a recorded approval. Drafting is always fine.
- Never commit anything from a real workspace. Fixtures use the fictional candidate in `templates/`.
- Run `python3 -m unittest discover -s tests -v` before opening a pull request, and add a test for the behaviour you changed.
