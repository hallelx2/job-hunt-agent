#!/usr/bin/env python3
"""Email channel: Gmail drafts with the tailored CV attached, batches you approve, sends, follow-ups, replies. Uses the gws CLI.

  python3 mail.py draft KEY [KEY ...]         # one Gmail draft per application (applications/<key>/email.json), CV attached
  python3 mail.py batch N KEY [KEY ...]       # group drafted keys as batch N: what you approve
  python3 mail.py show N                      # company, address, subject and first line for batch N
  python3 mail.py check N [N ...] [--show]    # the live drafts: recipient, attached PDF byte-identical to the local CV, banned terms
  python3 mail.py send N                      # send exactly batch N's drafts, one at a time (only after you say "send batch N")
  python3 mail.py update KEY [KEY ...]        # replace a pending draft with the rewritten email.json, keeping its batch
  python3 mail.py drop "REASON" KEY [KEY ...] # delete unsent drafts and take them out of their batch
  python3 mail.py replies                     # check every sent thread for a reply from them
  python3 mail.py followups                   # draft one follow-up in the same thread after N working days without a reply
  python3 mail.py status                      # one line per tracked email

Rules built in: one email per address; plain text only (no HTML, no tracking pixel); the address comes only from the published
`email` column, never guessed; at most mail.daily_cap sends a day, mail.gap_seconds apart; one follow-up per company at most.
State: outreach/mail-state.json. For unattended sending inside recipients' working hours, see sendq.py.
"""
import base64, fcntl, glob, hashlib, json, re, subprocess, sys, tempfile, time
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import make_msgid
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import CFG, ME, SIGNATURE, APPS, OUTREACH, OUT, BANNED_TERMS, BANNED_WORDS

M = CFG.get("mail", {})
GWS = str(Path(M.get("gws_bin", "~/.local/bin/gws")).expanduser())
STATE = OUTREACH / "mail-state.json"
TMP = OUT / "mail-tmp"           # gws uploads files from its working directory
DAILY_CAP = int(M.get("daily_cap", 25))
GAP = int(M.get("gap_seconds", 20))
FOLLOWUP_WORKDAYS = int(M.get("followup_workdays", 5))
FOLLOWUP = M.get("followup_template") or (
    "Hi again,\n\nI wrote on {date} about {subject}. One short follow-up in case it got buried: I'm still keen, and happy to do a "
    "short call or a small take-home if that helps you decide. My CV is attached to the earlier email.\n\n{signature}\n")


def load():
    return json.loads(STATE.read_text()) if STATE.exists() else {"emails": {}, "batches": {}}


def save(s):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    with open(STATE, "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0); f.truncate(); json.dump(s, f, ensure_ascii=False, indent=1)


def patch(key, **fields):
    """Re-read and write only this key, so a concurrent writer (the scheduler, another command) is not clobbered."""
    with open(STATE, "r+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        s = json.load(f); s["emails"][key].update(fields)
        f.seek(0); f.truncate(); json.dump(s, f, ensure_ascii=False, indent=1)


def gws(*args, upload=None, ctype=None):
    cmd = [GWS, *args]
    if upload:
        cmd += ["--upload", Path(upload).name, "--upload-content-type", ctype]
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=Path(upload).parent if upload else None)
    out = p.stdout[p.stdout.find("{"):] if "{" in p.stdout else p.stdout
    try:
        d = json.loads(out)
    except json.JSONDecodeError:
        raise SystemExit(f"gws failed: {p.stderr[-400:]} {p.stdout[-400:]}")
    if isinstance(d, dict) and "error" in d:
        raise SystemExit(f"gws error: {d['error'].get('message')}")
    return d


@lru_cache(None)
def me():
    return gws("gmail", "users", "getProfile", "--params", '{"userId":"me"}')["emailAddress"].lower()


def now():
    return datetime.now(timezone.utc)


def stamp():
    return now().isoformat(timespec="seconds")


def build(to, subject, body, attachment=None, filename=None, reply_to_id=None, references=None):
    m = EmailMessage()
    m["From"], m["To"], m["Subject"] = f"{ME['name']} <{me()}>", to, subject
    m["Message-ID"] = make_msgid(domain=me().split("@")[-1])
    if reply_to_id:
        m["In-Reply-To"] = reply_to_id; m["References"] = references or reply_to_id
    m.set_content(body)
    if attachment:
        m.add_attachment(Path(attachment).read_bytes(), maintype="application", subtype="pdf", filename=filename)
    return m


def upload_draft(msg, method="create", draft_id=None, thread_id=None):
    TMP.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("wb", suffix=".eml", delete=False, dir=TMP) as f:
        f.write(bytes(msg)); p = f.name
    try:
        if method == "create":
            extra = ["--json", json.dumps({"message": {"threadId": thread_id}})] if thread_id else []
            return gws("gmail", "users", "drafts", "create", "--params", '{"userId":"me"}', *extra, upload=p, ctype="message/rfc822")
        return gws("gmail", "users", "drafts", "update", "--params", json.dumps({"userId": "me", "id": draft_id}),
                   "--json", json.dumps({"id": draft_id}), upload=p, ctype="message/rfc822")
    finally:
        Path(p).unlink(missing_ok=True)


def header(msg_json, name):
    return next((h["value"] for h in msg_json.get("payload", {}).get("headers", []) if h["name"].lower() == name.lower()), "")


def email_json(key):
    return json.loads((APPS / key / "email.json").read_text())


def draft_url(mid):
    return f"https://mail.google.com/mail/u/0/#drafts?compose={mid}"


def cmd_draft(keys):
    s = load()
    for key in keys:
        e = email_json(key)
        if not e.get("to"):
            print(f"{key}: no published address, skipped"); continue
        if s["emails"].get(key, {}).get("draft_id"):
            print(f"{key}: already drafted"); continue
        same = [k for k, x in s["emails"].items() if x["to"].lower() == e["to"].lower() and x.get("status") != "dropped"]
        if same:
            print(f"{key}: one email per address; {e['to']} already has {same[0]}"); continue
        pdf = Path(e["attachment"]) if e.get("attachment") else None
        if pdf and not pdf.exists():
            print(f"{key}: CV PDF missing; run tailor.py render first"); continue
        d = upload_draft(build(e["to"], e["subject"], e["body"], pdf, e.get("filename")))
        s["emails"][key] = {"track": e.get("track", ""), "to": e["to"], "email_source": e.get("email_source", ""), "subject": e["subject"],
                            "first_line": e["body"].strip().split("\n")[0][:160], "draft_id": d["id"], "message_id": d["message"]["id"],
                            "thread_id": d["message"].get("threadId", ""), "draft_url": draft_url(d["message"]["id"]),
                            "status": "drafted", "drafted_at": stamp()}
        save(s); print(f"{key}: draft {d['id']}")


def cmd_batch(n, keys):
    s = load()
    missing = [k for k in keys if not s["emails"].get(k, {}).get("draft_id")]
    if missing:
        raise SystemExit(f"not drafted: {missing}")
    s["batches"][str(n)] = {"keys": keys, "created_at": stamp(), "approved": False}
    for k in keys:
        s["emails"][k]["batch"] = n
    save(s); cmd_show(n)


def cmd_show(n):
    s = load(); b = s["batches"][str(n)]
    print(f"Batch {n} ({len(b['keys'])} emails)")
    for i, k in enumerate(b["keys"], 1):
        e = s["emails"][k]
        print(f"{i:>2}. {k}\n    to: {e['to']}  ({e['email_source']})\n    subject: {e['subject']}\n    first line: {e['first_line']}\n    status: {e['status']}")

# ---------------------------------------------------------------- the live-draft check (what Gmail will actually send)


def walk(part, out):
    if part.get("parts"):
        for p in part["parts"]:
            walk(p, out)
    else:
        out.append(part)


def check(key, show=False):
    """(problems, line) for one pending draft, read back from Gmail rather than trusted from local state."""
    e = load()["emails"].get(key)
    if not e or e.get("status") != "drafted":
        return None, f"{key}: status {e.get('status') if e else 'untracked'}"
    d = gws("gmail", "users", "drafts", "get", "--params", json.dumps({"userId": "me", "id": e["draft_id"], "format": "full"}))
    m = d["message"]; h = {x["name"].lower(): x["value"] for x in m["payload"]["headers"]}
    parts = []; walk(m["payload"], parts)
    body, cvtext, att, mismatch = "", "", [], []
    local = {hashlib.sha256(open(x, "rb").read()).hexdigest() for x in glob.glob(str(APPS / key / "*.pdf"))}
    for p in parts:
        if p.get("filename"):
            att.append(p["filename"])
            aid = p["body"].get("attachmentId")
            if aid and p["filename"].lower().endswith(".pdf"):
                a = gws("gmail", "users", "messages", "attachments", "get", "--params",
                        json.dumps({"userId": "me", "messageId": m["id"], "id": aid}))
                if hashlib.sha256(base64.urlsafe_b64decode(a["data"] + "==")).hexdigest() not in local:
                    mismatch.append(p["filename"])
                cvtext += "".join(open(x).read() for x in glob.glob(str(APPS / key / "*.tex")))
        elif p.get("mimeType") == "text/plain" and p.get("body", {}).get("data"):
            body += base64.urlsafe_b64decode(p["body"]["data"] + "==").decode("utf-8", "ignore")
    probs = []
    if not h.get("to"):
        probs.append("no recipient")
    elif e["to"].lower() not in h["to"].lower():
        probs.append(f"recipient {h['to']} differs from tracked {e['to']}")
    if email_json(key).get("attachment") and not att:
        probs.append("no CV attached")
    if mismatch:
        probs.append("attached PDF differs from the current local CV")
    norm = lambda x: re.sub(r"\s+", " ", x).strip()
    if norm(body) != norm(email_json(key)["body"]):
        probs.append("body differs from the local email")
    for where, txt in (("body", body), ("cv", cvtext)):
        if BANNED_TERMS:
            probs += [f"{where}: banned term '{x.group(0)}'" for x in BANNED_TERMS.finditer(txt)]
    probs += [f"body: banned word '{x.group(0)}'" for x in BANNED_WORDS.finditer(body)]
    line = f"{key}: to={h.get('to')} att={att} words={len(body.split())} {'OK' if not probs else 'PROBLEMS ' + '; '.join(probs)}"
    if show:
        line += "\n   SUBJECT: " + str(h.get("subject")) + "\n   " + body.strip().replace("\n", "\n   ") + "\n"
    return probs, line


def cmd_check(batches, show):
    s, bad = load(), 0
    for b in batches:
        for k in s["batches"][str(b)]["keys"]:
            probs, line = check(k, show)
            print(f"[{b}] {line}"); bad += bool(probs)
    print("drafts with problems:", bad)
    return bad

# ---------------------------------------------------------------- sending, follow-ups, replies


def sent_today(s, day_of=lambda t: t.date()):
    today = day_of(now())
    return sum(1 for e in s["emails"].values() for t in (e.get("sent_at"), e.get("followup_sent_at"))
               if t and day_of(datetime.fromisoformat(t)) == today)


def send_one(key):
    e = load()["emails"][key]
    fu = e.get("status") == "followup_drafted"
    d = gws("gmail", "users", "drafts", "send", "--params", '{"userId":"me"}', "--json",
            json.dumps({"id": e["followup_draft_id"] if fu else e["draft_id"]}))
    if fu:
        patch(key, followup_sent_at=stamp(), followup_gmail_id=d["id"], status="followed_up")
    else:
        patch(key, sent_at=stamp(), gmail_id=d["id"], thread_id=d.get("threadId", e.get("thread_id")), status="sent", send_hold="")
    return d["id"]


def cmd_send(n):
    s = load(); b = s["batches"][str(n)]
    b["approved"], b["approved_at"] = True, stamp(); save(s)
    if cmd_check([n], False):
        print("fix or drop the drafts with problems first (mail.py update / drop), then send again"); return
    for k in b["keys"]:
        st = load()["emails"][k].get("status")
        if st not in ("drafted", "followup_drafted"):
            print(f"{k}: {st}, not sent"); continue
        if sent_today(load()) >= DAILY_CAP:
            print(f"daily cap of {DAILY_CAP} reached; {k} and the rest wait"); break
        print(f"{k}: sent {send_one(k)}"); time.sleep(GAP)


def add_workdays(d, n):
    while n:
        d += timedelta(days=1)
        n -= d.weekday() < 5
    return d


def cmd_replies():
    s, flagged = load(), []
    for k, e in s["emails"].items():
        if not e.get("sent_at") or e.get("status") == "bounced":
            continue
        th = gws("gmail", "users", "threads", "get", "--params", json.dumps(
            {"userId": "me", "id": e["thread_id"], "format": "metadata", "metadataHeaders": ["From", "Subject", "Date"]}))
        theirs = [m for m in th.get("messages", []) if me() not in header(m, "From").lower()]
        if theirs and e.get("reply_id") != theirs[-1]["id"]:
            last = theirs[-1]
            patch(k, status="replied", reply_id=last["id"], reply_from=header(last, "From"),
                  reply_snippet=last.get("snippet", "")[:200], reply_seen_at=stamp())
            flagged.append(k)
    s = load()
    for k in flagged:
        e = s["emails"][k]; print(f"NEW REPLY {k}: {e['reply_from']}: {e['reply_snippet']}")
    print(f"{len(flagged)} new replies")


def cmd_followups():
    n = 0
    for k, e in load()["emails"].items():
        if e.get("status") != "sent" or e.get("followup_draft_id"):
            continue
        sent = datetime.fromisoformat(e["sent_at"])
        if now() < add_workdays(sent, FOLLOWUP_WORKDAYS):
            continue
        orig = gws("gmail", "users", "messages", "get", "--params",
                   json.dumps({"userId": "me", "id": e["gmail_id"], "format": "metadata", "metadataHeaders": ["Message-ID"]}))
        body = FOLLOWUP.format(date=f"{sent.day} {sent:%B}", subject=e["subject"], signature=SIGNATURE)
        subj = e["subject"] if e["subject"].lower().startswith("re:") else "Re: " + e["subject"]
        d = upload_draft(build(e["to"], subj, body, reply_to_id=header(orig, "Message-ID")), thread_id=e["thread_id"])
        patch(k, followup_draft_id=d["id"], status="followup_drafted", followup_drafted_at=stamp())
        n += 1; print(f"{k}: follow-up draft {d['id']}")
    print(f"{n} follow-ups drafted")


def cmd_drop(why, keys):
    s = load()
    for k in keys:
        e = s["emails"].get(k)
        if not e:
            print(f"{k}: not tracked"); continue
        if e.get("sent_at"):
            print(f"{k}: already sent at {e['sent_at']}, cannot drop"); continue
        if e.get("draft_id"):
            p = subprocess.run([GWS, "gmail", "users", "drafts", "delete", "--params", json.dumps({"userId": "me", "id": e["draft_id"]})],
                               capture_output=True, text=True)
            if p.returncode and "404" not in p.stdout + p.stderr:
                raise SystemExit(f"{k}: delete failed {p.stderr[-300:]}")
        b = s["batches"].get(str(e.get("batch", "")))
        if b and k in b["keys"]:
            b["keys"].remove(k)
        e.update(status="dropped", dropped_reason=why, dropped_at=stamp(), draft_id="", batch=None)
        save(s); print(f"{k}: dropped ({why})")


def cmd_update(keys):
    for k in keys:
        e = load()["emails"].get(k)
        if not e or e.get("status") != "drafted":
            print(f"{k}: not a pending draft, skipped"); continue
        new = email_json(k)
        pdf = Path(new["attachment"]) if new.get("attachment") else None
        d = upload_draft(build(new["to"], new["subject"], new["body"], pdf, new.get("filename")), "update", e["draft_id"])
        patch(k, subject=new["subject"], first_line=new["body"].strip().split("\n")[0][:160], message_id=d["message"]["id"],
              draft_url=draft_url(d["message"]["id"]), updated_at=stamp())
        print(f"{k}: draft updated")


def cmd_status():
    for k, e in sorted(load()["emails"].items()):
        print(f"{e['status']:<17} b{str(e.get('batch', '-')):<3} {k:<50} {e['to']}")


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__); return
    c, rest = a[0], a[1:]
    cmds = {"draft": lambda: cmd_draft(rest), "batch": lambda: cmd_batch(int(rest[0]), rest[1:]), "show": lambda: cmd_show(int(rest[0])),
            "check": lambda: cmd_check([x for x in rest if x.isdigit()], "--show" in rest), "send": lambda: cmd_send(int(rest[0])),
            "update": lambda: cmd_update(rest), "drop": lambda: cmd_drop(rest[0], rest[1:]), "replies": cmd_replies,
            "followups": cmd_followups, "status": cmd_status}
    if c not in cmds:
        print(__doc__); return
    cmds[c]()


if __name__ == "__main__":
    main()
