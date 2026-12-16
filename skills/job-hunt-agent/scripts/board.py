#!/usr/bin/env python3
"""One board for the whole hunt: every lead and application with its route, files, risks and status, merged from every log.

  python3 board.py build      # -> out/board.html (self-contained: search, filters, counts) and out/board.json
  python3 board.py stats      # the counts only: applied, replied, interviews, rejected, waiting on you

Sources: outreach/jobs-*.csv (leads), out/tailor (tailored), applications/<key>/ (CV, note), outreach/mail-state.json (emails),
outreach/form-applied.jsonl (forms and portals), outreach/status-overrides.json (statuses you set by hand:
{"<key>": {"status": "interview", "note": "call on Tue"}}). Overrides always win, so the board can say "interview" for a reply that
arrived on LinkedIn or by phone.
"""
import csv, html, json, sys
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import APPS, OUTREACH, OUT, ME, rj, wj
import tailor

ORDER = ["needs_you", "interview", "replied", "applied", "followed_up", "ready", "tailored", "lead", "held", "bounced", "rejected", "skipped"]


def rows():
    mail = rj(OUTREACH / "mail-state.json", {"emails": {}})["emails"]
    forms = {}
    if (OUTREACH / "form-applied.jsonl").exists():
        for l in (OUTREACH / "form-applied.jsonl").read_text().splitlines():
            if l.strip():
                r = json.loads(l); forms[r["key"]] = r
    over = rj(OUTREACH / "status-overrides.json", {})
    out = []
    for lead in tailor.leads():
        k = lead["key"]; t = rj(OUT / "tailor" / f"{k}.json", None); d = APPS / k
        pdf = next(iter(d.glob("*.pdf")), None) if d.exists() else None
        e, f = mail.get(k, {}), forms.get(k, {})
        status = "lead"
        if t:
            status = "tailored"
        if pdf:
            status = "ready"
        st = e.get("status")
        status = {"drafted": "held" if e.get("send_hold") else status, "sent": "applied", "followup_drafted": "applied",
                  "followed_up": "followed_up", "replied": "replied", "bounced": "bounced", "dropped": "skipped"}.get(st, status)
        fs = f.get("status")
        if fs == "confirmed":
            status = "applied"
        elif fs in ("captcha", "owner"):
            status = "needs_you"
        elif fs == "skipped":
            status = "skipped"
        o = over.get(k, {})
        status = o.get("status", status)
        route = "email" if lead.get("email") else ("form" if any(x in lead.get("apply_link", "") for x in ("ashbyhq", "greenhouse", "lever")) else "link")
        out.append({"key": k, "company": lead["name"], "role": lead.get("role", ""), "track": lead.get("track") or "A", "tier": lead.get("tier", ""),
                    "family": lead.get("role_family", ""), "route": route, "status": status, "link": lead.get("apply_link", ""),
                    "email": lead.get("email", ""), "pdf": str(pdf) if pdf else "", "note": str(d / "note.md") if (d / "note.md").exists() else "",
                    "risk": (t or {}).get("risk", ""), "sent_at": e.get("sent_at") or f.get("at", ""), "reply": e.get("reply_snippet", ""),
                    "draft": e.get("draft_url", ""), "detail": o.get("note") or f.get("detail") or e.get("send_hold", ""), "source": lead.get("source_file", "")})
    out.sort(key=lambda r: (ORDER.index(r["status"]) if r["status"] in ORDER else 99, r["route"] != "email", r["company"].lower()))
    return out


def build():
    rs = rows(); wj(OUT / "board.json", rs)
    c = Counter(r["status"] for r in rs)
    esc = lambda s: html.escape(str(s or ""))
    link = lambda href, text: f'<a href="{esc(href)}">{esc(text)}</a>' if href else ""
    body = "\n".join(
        f'<tr data-s="{esc(r["status"])}"><td><span class="st {esc(r["status"])}">{esc(r["status"])}</span></td><td><b>{esc(r["company"])}</b><br>'
        f'<small>{esc(r["role"])}</small></td><td>{esc(r["track"])} {esc(r["tier"])}<br><small>{esc(r["family"])}</small></td>'
        f'<td>{esc(r["route"])}<br><small>{esc(r["email"])}</small></td><td>{link(r["link"], "posting")} {link("file://" + r["pdf"], "CV") if r["pdf"] else ""} '
        f'{link("file://" + r["note"], "note") if r["note"] else ""} {link(r["draft"], "draft")}</td><td><small>{esc(r["sent_at"][:10])}</small></td>'
        f'<td><small>{esc(r["risk"])}</small></td><td><small>{esc(r["reply"] or r["detail"])}</small></td></tr>' for r in rs)
    chips = " ".join(f'<button data-f="{s}">{s} {c[s]}</button>' for s in ORDER if c[s])
    page = f"""<!doctype html><meta charset="utf-8"><title>Job hunt board, {esc(ME['name'])}</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{{font:14px/1.4 system-ui,sans-serif;margin:16px;color:#1b2a4a}}table{{border-collapse:collapse;width:100%}}td,th{{border-bottom:1px solid #e3e7ee;
padding:6px 8px;vertical-align:top;text-align:left}}th{{position:sticky;top:0;background:#fff}}small{{color:#556}}.st{{padding:1px 6px;border-radius:8px;
background:#e8edf5;font-size:12px}}.needs_you,.interview{{background:#fde2c8}}.replied{{background:#d6f0dd}}.bounced,.rejected{{background:#f6d5d5}}
input{{padding:6px;width:280px}}button{{margin:2px;border:1px solid #ccd;background:#fff;border-radius:12px;padding:3px 9px;cursor:pointer}}
button.on{{background:#1b2a4a;color:#fff}}@media(max-width:700px){{td:nth-child(n+6),th:nth-child(n+6){{display:none}}}}</style>
<h2>Job hunt board <small>{date.today()} · {len(rs)} rows</small></h2>
<p><input id=q placeholder="search company, role, risk"> {chips}</p>
<table><thead><tr><th>Status<th>Company and role<th>Track<th>Route<th>Files<th>Sent<th>Risks<th>Reply or detail</thead><tbody>{body}</tbody></table>
<script>let f=null;const q=document.getElementById('q');function run(){{const t=q.value.toLowerCase();document.querySelectorAll('tbody tr').forEach(r=>
r.style.display=(!f||r.dataset.s===f)&&r.textContent.toLowerCase().includes(t)?'':'none')}}q.oninput=run;document.querySelectorAll('button').forEach(b=>
b.onclick=()=>{{f=f===b.dataset.f?null:b.dataset.f;document.querySelectorAll('button').forEach(x=>x.classList.toggle('on',x.dataset.f===f));run()}})</script>"""
    (OUT / "board.html").write_text(page)
    print(f"{len(rs)} rows -> {OUT / 'board.html'}"); stats(rs)


def stats(rs=None):
    rs = rs if rs is not None else rows()
    c = Counter(r["status"] for r in rs)
    applied = sum(c[s] for s in ("applied", "followed_up", "replied", "interview", "rejected", "bounced"))
    print(f"applied {applied} | replied {c['replied']} | interview {c['interview']} | rejected {c['rejected']} | bounced {c['bounced']} | "
          f"waiting on you {c['needs_you']} | ready to send {c['ready']} | held {c['held']}")


if __name__ == "__main__":
    {"build": build, "stats": stats}.get((sys.argv[1:] or ["build"])[0], lambda: print(__doc__))()
