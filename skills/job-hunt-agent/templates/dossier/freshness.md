# Freshness: what goes stale and how to re-measure it

A number on a CV is a measurement with a date. Re-measure a ⏱ fact when its date is more than 30 days old. If you can't, write the claim without the number or give the number with its date ("410 users as of Nov 2025"). When a re-measurement differs, update `evidence.md` and `../master.tex` in the same change.

## Re-measuring

| Fact | How to measure it now |
|---|---|
| Product users and paying users | <your admin dashboard, API or database query> |
| Merged PRs | `gh search prs --author <you> --merged --merged-at 2025-03-01..<today> --limit 1000 --json url -q length` (the search API caps at 1,000; page by month) |
| Lines and tests in a repo | `cloc <repo>`; `grep -rc '#\[test\]' <repo>` or the test runner's count |
| A live site | `curl -sL -o /dev/null -w '%{http_code} %{url_effective}' <url>` (print the final URL: a 200 can be the login page it redirected to) |
| An upstream PR | `gh pr view <url> --json state` |

## Contradictions found in older material

Older CVs, LinkedIn and portfolio pages disagree with each other. List each contradiction with the version that wins, so no agent copies the stale one:

1. <Older CV says X; the master says Y. Use Y.>
