#!/usr/bin/env python3
"""Try it on one job: a posting URL in, a screened lead, a tailored CV, a note and an email out. Nothing is sent.

  python3 one.py <posting URL> [--company "Name"] [--force]

Reads Ashby (jobs.ashbyhq.com/<org>/<id>), Greenhouse (boards.greenhouse.io/<org>/jobs/<id>, job-boards.greenhouse.io/...) and
Lever (jobs.lever.co/<org>/<id>) postings through their public APIs. One Claude call screens the posting against your dossier
(eligibility as posted, the one project that answers it); a skip stops here with the reason unless you pass --force. Then the
normal pipeline runs for that one lead: tailor, check, render. The row is kept in outreach/jobs-try.csv, so the board tracks it.
"""
import csv, json, re, subprocess, sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import WS, OUTREACH, slug, claude_json, dossier_file
import forms, feeds, scan_ats


def lever(link):
    m = re.search(r"jobs\.(?:eu\.)?lever\.co/([^/?#]+)/([0-9a-f-]{36})", link)
    if not m:
        raise RuntimeError("not a Lever job link")
    org, pid = m.groups()
    eu = ".eu" if ".eu." in link else ""
    j = json.loads(forms.get(f"https://api{eu}.lever.co/v0/postings/{org}/{pid}"))
    cat = j.get("categories") or {}
    text = forms.strip(j.get("descriptionPlain") or j.get("description")) + " " + " ".join(
        forms.strip(x.get("content")) for x in j.get("lists", []))
    return {"ats": "lever", "url": j.get("hostedUrl", link), "title": j.get("text", ""),
            "location": f"{cat.get('location', '')} ({j.get('workplaceType', '')})", "posting": text[:6000], "org": org}


def fetch(link):
    if "ashbyhq.com" in link:
        f = forms.ashby(link); f["org"] = re.search(r"ashbyhq\.com/([^/?#]+)", link).group(1)
    elif "lever.co" in link:
        f = lever(link)
    elif "greenhouse.io" in link:
        f = forms.greenhouse(link); f["org"] = re.search(r"greenhouse\.io/(?:embed/job_app\?for=)?([A-Za-z0-9_-]+)", link).group(1)
    else:
        sys.exit("one.py reads Ashby, Greenhouse and Lever links. For any other posting, add a row to outreach/jobs-*.csv by hand "
                 "(templates/outreach/jobs-template.csv shows the columns) and run tailor.py all --only <company>.")
    return f


def main():
    sys.stdout.reconfigure(line_buffering=True)
    a = sys.argv[1:]
    if not a or a[0].startswith("-"):
        sys.exit(__doc__)
    link, force = a[0], "--force" in a
    f = fetch(link)
    company = a[a.index("--company") + 1] if "--company" in a else re.sub(r"[-_]+", " ", f["org"]).title()
    item = {"i": 0, "source": f["ats"], "company": company, "title": f["title"], "location": f["location"], "url": f["url"],
            "posted": "", "comp": "", "text": f.get("posting", "")[:4000]}
    ctx = dict(person=dossier_file("person.md"), roles=dossier_file("roles.md"), evidence=dossier_file("evidence.md"))
    res, cost = claude_json(feeds.PROMPT.format(items=json.dumps([item], ensure_ascii=False, indent=1), **ctx), feeds.SCREEN)
    s = (res.get("items") or [{}])[0]
    print(f"{company} | {f['title']} | {f['location']}\n  screen: {s.get('decision')} | tier {s.get('tier')} | ${cost:.2f}\n"
          f"  eligibility: {s.get('eligibility_as_posted')}\n  lead with: {s.get('lead_with')}")
    if s.get("decision", "").startswith("skip") and not force:
        sys.exit("Skipped by the screen. Pass --force to tailor it anyway.")
    row = {"track": "A", "tier": "A" if force or not s.get("tier", "").endswith("(confirm)") else s["tier"], "company": company,
           "what_they_do": s.get("what_they_do", ""), "role": s.get("role") or f["title"], "role_family": s.get("role_family", ""),
           "eligibility_as_posted": s.get("eligibility_as_posted", ""), "lead_with": s.get("lead_with", ""), "contact_published": "",
           "email": s.get("email", ""), "email_source": s.get("email_source", ""), "apply_link": f["url"],
           "posting_excerpt": s.get("posting_excerpt", ""), "founders": "", "source": f"one.py {f['ats']}",
           "checked": date.today().isoformat(), "decision": "apply" if force or s.get("decision", "").startswith("apply") else s.get("decision", ""),  # invariant-ok: a display stamp like feeds.py and scan_ats.py write; caps and windows use the owner home_tz in sendq.py
           "row_type": "job", "comp": ""}
    if row["decision"].startswith("apply (confirm"):
        row["decision"] = "apply"; print("  (open eligibility question kept in RISKS: answer it before you apply)")
    out = OUTREACH / "jobs-try.csv"
    new = not out.exists()
    with open(out, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=scan_ats.COLS)
        if new:
            w.writeheader()
        w.writerow(row)
    key = slug(company + "-" + row["role"][:30])
    keys = WS / "out" / "one.keys"; keys.parent.mkdir(parents=True, exist_ok=True); keys.write_text(key + "\n")
    tailor = Path(__file__).resolve().parent / "tailor.py"
    r = subprocess.run([sys.executable, str(tailor), "all", "--keys", str(keys)], cwd=WS)
    d = WS / "applications" / key
    if r.returncode or not d.exists():
        sys.exit(f"tailoring did not finish for {key}; run tailor.py check --keys {keys} to see why")
    print(f"\nDone: {d}\n  " + "\n  ".join(sorted(p.name for p in d.iterdir())))
    print((d / "pages.txt").read_text().strip())


if __name__ == "__main__":
    main()
