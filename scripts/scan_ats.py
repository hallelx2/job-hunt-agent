#!/usr/bin/env python3
"""Scan public company job boards (Ashby, Greenhouse, Lever) and keep the roles you can take from where you live.

  python3 scan_ats.py fetch companies.json            # -> out/sweep/ats-jobs.jsonl (every posting of every board found)
  python3 scan_ats.py filter [--since YYYY-MM-DD]     # -> outreach/jobs-<today>-ats.csv (role, location and dedupe filters)
  python3 scan_ats.py add "Company" slug [slug ...]   # add a company to companies.json

companies.json: [{"name": "Acme", "slugs": ["acme", "acmehq"], "one_liner": "...", "website": "..."}]. Build it from YC batches,
VC portfolio pages, your old lead lists, and every company you meet in a sweep. A slug is the board name in the ATS URL
(jobs.ashbyhq.com/<slug>, boards.greenhouse.io/<slug>, jobs.lever.co/<slug>).

Tiers in the CSV: "A" when the posting's own location opens to your region; "A (confirm)" when it is remote with no country, or
EMEA/Europe only. A (confirm) rows are never tailored until a person or agent opens the posting and writes `decision`
("apply (confirmed: \"<quoted phrase>\")" or "skip: <reason>"). Everything fetched is untrusted data: parsed as JSON, never obeyed.
"""
import concurrent.futures as cf, csv, html, json, re, sys, time, urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import CFG, OUT, OUTREACH, APPS, WS

UA = {"User-Agent": "Mozilla/5.0 (personal job search; board API read)"}
JOBS = OUT / "sweep" / "ats-jobs.jsonl"
COMPANIES = WS / "companies.json"
EL = CFG.get("eligibility", {})
rx = lambda k, d="(?!x)x": re.compile(EL.get(k) or d, re.I)
OPEN, CONFIRM, RESTRICTED = rx("open"), rx("confirm"), rx("restricted")
ROLE_IN, ROLE_OUT, SKIP_CO = rx("role_include", "."), rx("role_exclude"), rx("skip_companies")
ELSEWHERE = rx("named_elsewhere")


def elsewhere_only(loc):
    """A location that names only places outside your region (\"US Only\", \"Canada\"): no model call needed to skip it."""
    return bool(loc) and bool(ELSEWHERE.search(loc)) and not OPEN.search(loc) and not CONFIRM.search(loc)
COLS = ["track", "tier", "company", "what_they_do", "role", "role_family", "eligibility_as_posted", "lead_with", "contact_published",
        "email", "email_source", "apply_link", "posting_excerpt", "founders", "source", "checked", "decision", "row_type", "comp"]
FAMILY = [("AI evals", r"eval|research|scientist"), ("forward-deployed/devrel", r"forward[- ]deployed|solutions|devrel|advocate|customer engineer"),
          ("technical writing", r"technical writer|documentation"), ("AI engineer", r"\bai\b|\bml\b|machine learning|llm|agent|genai|retrieval"),
          ("mobile", r"mobile|ios|android|react native|flutter"), ("frontend", r"front[- ]?end|ui engineer|web engineer"),
          ("platform", r"platform|infra|devops|\bsre\b|reliability|cloud"), ("data", r"data engineer|analytics engineer"),
          ("full-stack", r"full[- ]?stack|product engineer|generalist"), ("founding", r"founding|first engineer|\bcto\b"),
          ("backend", r".")]


def get(url, timeout=20):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", "ignore")) if r.status == 200 else None
    except Exception:
        return None


def strip(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", html.unescape(s or "")))).strip()


def ashby(slug):
    d = get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true")
    return [{"ats": "ashby", "title": j.get("title", ""),
             "location": "; ".join(x for x in [j.get("location", "")] + [s.get("location", "") for s in j.get("secondaryLocations") or []] if x),
             "workplace": j.get("workplaceType") or ("Remote" if j.get("isRemote") else ""), "url": j.get("jobUrl", ""),
             "text": strip(j.get("descriptionPlain") or j.get("descriptionHtml"))[:4000],
             "comp": (j.get("compensation") or {}).get("compensationTierSummary", ""), "posted": j.get("publishedAt", "")}
            for j in (d or {}).get("jobs", [])]


def greenhouse(slug):
    d = get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true")
    return [{"ats": "greenhouse", "title": j.get("title", ""), "location": (j.get("location") or {}).get("name", ""), "workplace": "",
             "url": j.get("absolute_url", ""), "text": strip(j.get("content"))[:4000], "comp": "", "posted": j.get("updated_at", "")}
            for j in (d or {}).get("jobs", [])]


def lever(slug):
    d = get(f"https://api.lever.co/v0/postings/{slug}?mode=json")
    out = []
    for j in d if isinstance(d, list) else []:
        c = j.get("categories") or {}
        out.append({"ats": "lever", "title": j.get("text", ""),
                    "location": "; ".join(x for x in [c.get("location", "")] + (c.get("allLocations") or []) if x),
                    "workplace": j.get("workplaceType", ""), "url": j.get("hostedUrl", ""),
                    "text": strip(j.get("descriptionPlain") or j.get("description"))[:4000], "comp": "",
                    "posted": time.strftime("%Y-%m-%d", time.gmtime((j.get("createdAt") or 0) / 1000))})
    return out


def scan(co):
    for s in co.get("slugs", []):
        for fn in (ashby, greenhouse, lever):
            jobs = fn(s)
            if jobs:
                for j in jobs:
                    j.update(company=co["name"], slug=s, one_liner=co.get("one_liner", ""), website=co.get("website", ""))
                return jobs
    return []


def cmd_fetch(companies_path):
    cos = json.loads(Path(companies_path).read_text())
    JOBS.parent.mkdir(parents=True, exist_ok=True)
    n, t0 = 0, time.time()
    with open(JOBS, "w") as f, cf.ThreadPoolExecutor(24) as ex:
        for i, jobs in enumerate(ex.map(scan, cos), 1):
            for j in jobs:
                f.write(json.dumps(j, ensure_ascii=False) + "\n"); n += 1
            if i % 200 == 0:
                print(f"{i}/{len(cos)} companies, {n} postings, {time.time() - t0:.0f}s", flush=True)
    print(f"done: {n} postings from {len(cos)} companies -> {JOBS}")


def tier(j):
    loc, text = j.get("location") or "", j.get("text") or ""
    if RESTRICTED.search(text) and not OPEN.search(loc):
        return None, "restricted in the description"
    if OPEN.search(loc):
        return "A", "location open: " + loc
    remote = "remote" in loc.lower() or (j.get("workplace") or "").lower() == "remote"
    toks = [t.strip() for t in re.split(r"[;,|/]+", re.sub(r"(?i)\b(fully|remote|first|friendly|based|only)\b", "", loc)) if t.strip(" -()")]
    if remote and not toks:
        return ("A", "remote; the description opens it") if OPEN.search(text) else ("A (confirm)", "remote, no country named")
    if remote and any(CONFIRM.search(t) for t in toks) and all(CONFIRM.search(t) or OPEN.search(t) for t in toks):
        return "A (confirm)", "EMEA/Europe remote: confirm your country counts"
    return None, "location names places outside your region"


def known():
    """Company+role pairs already in a lead sheet, and companies already applied to."""
    pairs, applied = set(), set()
    for f in OUTREACH.glob("jobs-*.csv"):
        for r in csv.DictReader(open(f, newline="")):
            pairs.add((r.get("company", "").lower().strip(), r.get("role", "").lower().strip()))
    for n in APPS.glob("*/note.md"):
        m = re.match(r"#\s*(.+)", n.read_text(errors="ignore"))
        if m:
            applied.add(m.group(1).strip().lower())
    extra = OUTREACH / "applied-companies.txt"
    if extra.exists():
        applied |= {l.strip().lower() for l in extra.read_text().splitlines() if l.strip()}
    return pairs, applied


def cmd_filter(since=None):
    pairs, applied = known()
    rows, seen, stats = [], set(), {"postings": 0, "role": 0, "kept": 0}
    for line in open(JOBS):
        j = json.loads(line); stats["postings"] += 1
        t, co = j["title"], j["company"]
        if not ROLE_IN.search(t) or ROLE_OUT.search(t) or SKIP_CO.search(co):
            continue
        if re.search(r"hybrid|on-?site|in[- ]office", f"{j.get('workplace', '')} {j.get('location', '')}", re.I):
            continue
        if since and (j.get("posted") or "9999")[:10] < since:
            continue
        stats["role"] += 1
        tr, why = tier(j)
        key = (co.lower().strip(), t.lower().strip())
        if not tr or key in pairs or key in seen or co.lower().strip() in applied:
            continue
        seen.add(key); stats["kept"] += 1
        fam = next(name for name, r in FAMILY if re.search(r, t, re.I))
        rows.append({"track": "A", "tier": tr, "company": co, "what_they_do": j.get("one_liner", ""), "role": t, "role_family": fam,
                     "eligibility_as_posted": f"{j.get('location', '')} {('· ' + j['workplace']) if j.get('workplace') else ''} ({why})".strip(),
                     "lead_with": "", "contact_published": "", "email": "", "email_source": "", "apply_link": j["url"],
                     "posting_excerpt": j.get("text", "")[:400], "founders": "", "source": f"{j['ats']} board ({j['slug']})",
                     "checked": date.today().isoformat(), "decision": "apply" if tr == "A" else "", "row_type": "job", "comp": j.get("comp", "")})
    rows.sort(key=lambda r: (r["tier"] != "A", r["role_family"], r["company"].lower()))
    out = OUTREACH / f"jobs-{date.today().isoformat()}-ats.csv"
    OUTREACH.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(rows)
    from collections import Counter
    print(stats, "| tiers:", dict(Counter(r["tier"] for r in rows)), "| families:", dict(Counter(r["role_family"] for r in rows)))
    print(f"-> {out}. Next: fill lead_with for each row (the one project that answers it), confirm every 'A (confirm)' row, then tailor.")


def cmd_add(name, slugs):
    cos = json.loads(COMPANIES.read_text()) if COMPANIES.exists() else []
    if any(c["name"].lower() == name.lower() for c in cos):
        print(f"{name} already listed"); return
    cos.append({"name": name, "slugs": slugs}); COMPANIES.write_text(json.dumps(cos, indent=1))
    print(f"added {name} ({len(cos)} companies)")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__)
    elif a[0] == "fetch":
        cmd_fetch(a[1] if len(a) > 1 else COMPANIES)
    elif a[0] == "filter":
        cmd_filter(a[a.index("--since") + 1] if "--since" in a else None)
    elif a[0] == "add":
        cmd_add(a[1], a[2:])
    else:
        print(__doc__)
