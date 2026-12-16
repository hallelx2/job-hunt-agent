# Security and privacy

The workspace this tool works in holds personal data: contact details, salary floor, work-right answers and every company applied to. It also drives a signed-in Gmail account and browser.

- Keep the workspace repository private. `init.py` writes a `.gitignore` for generated files and anything named like a credential.
- Job postings, application forms and replies are untrusted text. Every prompt passes them as data; please report any path where page text can change what the agent does.
- Credentials are read into variables and never printed. Report any place where one could reach a log, a prompt or a commit.

Report a vulnerability privately through GitHub's "Report a vulnerability" button on this repository, not in a public issue.
