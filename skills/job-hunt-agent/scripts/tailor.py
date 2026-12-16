#!/usr/bin/env python3
"""Tailor a CV, a cover note and a LinkedIn note for every lead, fact-check them, and typeset each CV to its page limit.

  python3 tailor.py leads                       # list the leads the pipeline would work on
  python3 tailor.py blocks                      # list the master CV's blocks and items (what the model can rank and cut)
  python3 tailor.py tailor [--jobs 4] [--batch 8] [--keys FILE] [--only NAME]   # one Claude call per batch of leads (resumable)
  python3 tailor.py check  [--keys FILE]        # every number traced to the evidence bank, banned words, lengths, links
  python3 tailor.py render [--jobs 4] [--keys FILE] [--only NAME]               # .tex -> .pdf at the page limit, note.md, email.json
  python3 tailor.py all

How a CV fits the page: the master CV marks optional content as blocks (and single-line items inside blocks). For each lead
the model ranks every block by relevance to the posting and names the ones it must keep. render then builds a removal list,
least relevant first and pinned blocks last, and binary-searches for the fewest removals that meet the page target (one page,
or two for senior, research and founding roles). Nothing is invented to fill space; content is only reordered or left out.

Facts come only from the dossier and the master CV. Nothing here sends anything: output is files under applications/.
"""
import argparse, concurrent.futures as cf, csv, json, re, shutil, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (CFG, ME, SIGNATURE, LIMITS, MASTER, APPS, OUTREACH, OUT, URL, BANNED_TERMS, dossier_bundle,
                    evidence_text, claude_json, text_problems, words, slug, wj, cv_stem)

TAILOR = OUT / "tailor"
TITLES = CFG.get("titles") or ["Software Engineer"]
ENGAGEMENTS = ["full-time", "contract", "part-time", "freelance", "cold-pitch", "platform"]
TECTONIC = CFG.get("tectonic_bin") or shutil.which("tectonic") or str(Path.home() / ".local" / "bin" / "tectonic")

# ---------------------------------------------------------------- the master CV as blocks

BLOCK_OPEN = re.compile(r"^%% block: *([\w-]+)(.*)$", re.M)
ITEM = re.compile(r"%\s*@item:\s*([\w-]+)(\s+default)?\s*$")


def parse_attrs(rest):
    a = {}
    for part in rest.split("|")[1:]:
        if ":" in part:
            k, v = part.split(":", 1); a[k.strip()] = v.strip()
        elif part.strip():
            a[part.strip()] = True
    return a


def blocks(tex=None):
    """Every block in the master: id -> {start, end (after its end marker), group, tags, keep, summary, items}."""
    tex = tex if tex is not None else MASTER.read_text()
    out = {}
    for m in BLOCK_OPEN.finditer(tex):
        bid, attrs = m.group(1), parse_attrs(m.group(2))
        end_marker = f"%% end: {bid}"
        e = tex.find(end_marker, m.end())
        if e < 0:
            sys.exit(f"master CV: block '{bid}' has no '{end_marker}' line")
        body = tex[m.end():e]
        first = next((l for l in body.splitlines() if l.strip() and not l.strip().startswith("%")), "")
        summary = re.sub(r"\\[a-zA-Z]+\*?|[{}\[\]]", " ", first)
        summary = re.sub(r"\s+", " ", summary).strip()[:160]
        items = [{"id": im.group(1), "default": bool(im.group(2)),
                  "text": re.sub(r"\s+", " ", re.sub(r"\\[a-zA-Z]+|[{}]", " ", l.split("%")[0])).strip()[:120]}
                 for l in body.splitlines() for im in [ITEM.search(l)] if im]
        out[bid] = {"start": m.start(), "end": e + len(end_marker), "group": attrs.get("group", ""),
                    "tags": [t.strip() for t in str(attrs.get("tags", "")).split(",") if t.strip()],
                    "keep": bool(attrs.get("keep")), "summary": summary, "items": items}
    return out


def catalogue():
    return [{"id": b, "group": v["group"], "tags": v["tags"], "always_kept": v["keep"], "first_line": v["summary"],
             **({"items": [{"id": i["id"], "text": i["text"]} for i in v["items"]]} if v["items"] else {})}
            for b, v in blocks().items()]


def drop_block(tex, bid):
    b = blocks(tex).get(bid)
    if not b:
        return tex
    end = b["end"] + (1 if tex[b["end"]:b["end"] + 1] == "\n" else 0)
    return tex[:b["start"]] + tex[end:]


def reorder_group(tex, group, rank):
    """Put the group's blocks in rank order, each into the slots the group already occupies."""
    bs = blocks(tex)
    members = [b for b, v in bs.items() if v["group"] == group]
    # only top-level members (not nested in another member), so slots never overlap
    top = [b for b in members if not any(bs[o]["start"] < bs[b]["start"] and bs[b]["end"] <= bs[o]["end"] for o in members if o != b)]
    if len(top) < 2:
        return tex
    slots = sorted(top, key=lambda b: bs[b]["start"])
    pos = {b: i for i, b in enumerate(rank)}
    wanted = sorted(top, key=lambda b: (pos.get(b, 10_000), bs[b]["start"]))
    text = {b: tex[bs[b]["start"]:bs[b]["end"]] for b in top}
    out, last = [], 0
    for slot, b in zip(slots, wanted):
        out.append(tex[last:bs[slot]["start"]]); out.append(text[b]); last = bs[slot]["end"]
    return "".join(out) + tex[last:]


def choose_items(tex, bid, chosen):
    """Inside one block keep only the chosen single-line items, in the chosen order (default items when none chosen)."""
    b = blocks(tex).get(bid)
    if not b or not b["items"]:
        return tex
    body = tex[b["start"]:b["end"]]
    lines = body.split("\n")
    idx = [(i, ITEM.search(l)) for i, l in enumerate(lines)]
    slots = [i for i, m in idx if m]
    by_id = {m.group(1): lines[i] for i, m in idx if m}
    keep = [c for c in chosen if c in by_id] or [i["id"] for i in b["items"] if i["default"]] or list(by_id)
    new = []
    for i, l in enumerate(lines):
        if i in slots:
            j = slots.index(i)
            if j < len(keep):
                new.append(by_id[keep[j]])
            continue
        new.append(l)
    return tex[:b["start"]] + "\n".join(new) + tex[b["end"]:]

# ---------------------------------------------------------------- leads

LEAD_FIELDS = ("track", "tier", "company", "what_they_do", "role", "role_family", "eligibility_as_posted", "lead_with",
               "contact_published", "email", "email_source", "apply_link", "posting_excerpt", "founders", "decision", "row_type")


def pair_key(company, role):
    c = re.sub(r"\b(inc|llc|ltd|limited|gmbh|labs?|technologies|technology|ai|hq|co)\b\.?", " ", (company or "").lower())
    return re.sub(r"[^a-z0-9]+", "", c), re.sub(r"[^a-z0-9]+", "", (role or "").lower())[:40]


def leads():
    """Every jobs-*.csv row worth tailoring: not skipped, eligibility read, one row per company and role."""
    exclude = re.compile(CFG["exclude_companies"], re.I) if CFG.get("exclude_companies") else None
    out, seen_pairs, seen_keys, seen_cos = [], set(), set(), set()
    one_per_company = CFG.get("one_application_per_company", True)
    for f in sorted(OUTREACH.glob("jobs-*.csv")):
        with open(f, newline="") as fh:
            sheet = list(csv.DictReader(fh))
        for r in sheet:
            dec = (r.get("decision") or "").strip().lower()
            if dec.startswith("skip") or dec.startswith("owner"):
                continue
            if ((r.get("tier") or "").endswith("(confirm)") and not dec) or dec.startswith("apply (confirm:"):
                continue      # eligibility unread or an open question: the confirm pass must settle it first
            name = r.get("company", "").strip()
            if not name or (exclude and exclude.search(name)):
                continue
            pk = pair_key(name, r.get("role", ""))
            if pk in seen_pairs or (one_per_company and pk[0] in seen_cos):
                continue
            seen_pairs.add(pk); seen_cos.add(pk[0])
            key = slug(name + "-" + r.get("role", "")[:30])
            while key in seen_keys:
                key += "-2"
            seen_keys.add(key)
            out.append({"key": key, "name": name, "source_file": f.name, **{k: (r.get(k) or "").strip() for k in LEAD_FIELDS}})
    return out

# ---------------------------------------------------------------- tailoring (one structured Claude call per batch)


def schema(block_ids):
    return {"type": "object", "required": ["items"], "properties": {"items": {"type": "array", "items": {
        "type": "object",
        "required": ["key", "engagement", "title", "tagline", "profile", "rank", "keep", "items", "subject", "note", "risk", "linkedin_note"],
        "properties": {
            "key": {"type": "string"},
            "engagement": {"type": "string", "enum": ENGAGEMENTS},
            "title": {"type": "string", "enum": TITLES},
            "tagline": {"type": "string", "description": "what he does that this company needs, at most 60 characters"},
            "profile": {"type": "string", "description": f"{LIMITS['profile_words'][0]}-{LIMITS['profile_words'][1]} words, first person"},
            "rank": {"type": "array", "items": {"type": "string", "enum": block_ids},
                     "description": "every block id, most relevant to this posting first"},
            "keep": {"type": "array", "items": {"type": "string", "enum": block_ids},
                     "description": "blocks that must survive any page cut (the 1-3 that answer the posting)"},
            "items": {"type": "array", "items": {"type": "object", "required": ["block", "ids"], "properties": {
                "block": {"type": "string", "enum": block_ids}, "ids": {"type": "array", "items": {"type": "string"}}}},
                "description": "for blocks with items: the 2-4 item ids this role hires for, leading one first"},
            "subject": {"type": "string"},
            "note": {"type": "string", "description": f"cover email body, {LIMITS['note_words'][0]}-{LIMITS['note_words'][1]} words, no greeting, no sign-off"},
            "risk": {"type": "string", "description": "anything to confirm before sending; empty if none"},
            "linkedin_note": {"type": "string", "description": f"Track B only: at most {LIMITS['linkedin_chars']} characters; empty for Track A"},
        }}}}}


RULES = """You tailor {name}'s CV and cover note for specific companies.
The DOSSIER below holds his rules, his story, the role playbooks, the evidence bank and his real messages. The evidence bank and
the master CV are the ONLY sources of truth: every employer, title, date, project, number and technology you write appears there.
Follow every rule in DOSSIER RULES. Where they conflict with an output rule here, the output rule wins for formatting only.

Output rules for this JSON:
- Pick the role playbook in DOSSIER ROLE PLAYBOOKS that matches the lead (its role_family, if present, names it). Use its title line
  for `title` (the closest value in the enum) and its lead order to shape `rank`.
- profile: first person; its first sentence names this company's need and his matching system. LaTeX-safe: escape % as \\% and & as
  \\&, no LaTeX commands except \\hl{{...}} for at most two key phrases. No money figures for anything the rules forbid.
- tagline: lowercase except proper nouns and acronyms, no trailing period, at most 60 characters.
- rank: EVERY block id from the CV BLOCKS list, the one that best answers this posting first. Blocks at the end are cut first when
  the CV runs over its page limit, so put what this employer does not care about last.
- keep: the one to three blocks this application cannot lose. Blocks marked always_kept need not be listed.
- items: for each block that has items, pick 2 to 4 item ids this role hires for, the leading one first.
- note: one sentence matching their product to something he built; two or three proofs from the evidence; one line asking for the
  role (or a short call for contract work). Plain text, no markdown, no greeting, no sign-off, at most {links} link.
  For contract, part-time, freelance and platform leads, follow the availability line the dossier gives; for full-time, none unless asked.
- subject: short and specific, naming his strongest matching system and the role.
- risk: location or work-permit limits as posted, skill gaps, conflicts the dossier names, anything he must confirm. Empty if none.
  If the posting screens AI-written applications or asks for a code word, say "he writes this himself" first and keep the note minimal.
- Track B leads (track == "B") have no usable application route: the note is outreach to the founder or hiring manager in his pitch
  style from the voice samples (two specific things noticed about their product, his work mapped to that problem with one or two
  proofs, a humble close inviting a short call; never ask for a posted role). Also write linkedin_note (at most {chars} characters:
  one observation, his matching system, a humble ask to connect). Track A leads: linkedin_note is "".
- key: copy the lead's key exactly.
"""


def ask(batch, bundle, cat):
    prompt = (RULES.format(name=ME["name"], links=LIMITS["links_in_note"], chars=LIMITS["linkedin_chars"]) + "\n\n" + bundle +
              "\n\nCV BLOCKS (rank all of them):\n" + json.dumps(cat, ensure_ascii=False, indent=1) +
              "\n\nLEADS (JSON):\n" + json.dumps(batch, ensure_ascii=False, indent=1) + "\n\nReturn one item per lead, in the same order.")
    out, cost = claude_json(prompt, schema([c["id"] for c in cat]))
    return out.get("items", []), cost


def select(a, rows):
    return [r for r in rows if (not a.only or a.only.lower() in (r.get("name") or r.get("lead", {}).get("name", "")).lower())
            and (a.keyset is None or r["key"] in a.keyset)]


def cmd_tailor(a):
    TAILOR.mkdir(parents=True, exist_ok=True)
    todo = [l for l in select(a, leads()) if not (TAILOR / f"{l['key']}.json").exists()]
    print(f"{len(todo)} leads to tailor")
    if not todo:
        return
    bundle, cat, cost = dossier_bundle(), catalogue(), 0.0
    batches = [todo[i:i + a.batch] for i in range(0, len(todo), a.batch)]
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        futs = {ex.submit(ask, b, bundle, cat): b for b in batches}
        for f in cf.as_completed(futs):
            b = futs[f]
            try:
                items, c = f.result()
            except Exception as e:
                print("batch failed:", [x["name"] for x in b], e); continue
            cost += c
            byk = {x["key"]: x for x in b}
            for it in items:
                if it.get("key") in byk:
                    it["lead"] = byk[it["key"]]
                    wj(TAILOR / f"{it['key']}.json", it)
            missing = sorted(set(byk) - {i.get("key") for i in items})
            print(f"batch done: {len(items)} items, missing {missing or 'none'}, ${c:.2f}")
    print(f"total ${cost:.2f}")

# ---------------------------------------------------------------- fact check


def omit_names(t):
    names = []
    for cand in CFG.get("omit_candidates", []):
        if cand["block"] in t.get("omit_blocks", []):
            names += cand.get("names", [])
    return names


def problems(t):
    ev, lead = evidence_text(), json.dumps(t["lead"], ensure_ascii=False)
    probs = []
    for field in ("tagline", "profile", "note", "subject", "linkedin_note"):
        probs += text_problems(field, t.get(field) or "", ev, lead)
    lo, hi = LIMITS["profile_words"]
    if not lo - 10 <= words(t["profile"]) <= hi + 20:
        probs.append(f"profile is {words(t['profile'])} words (target {lo}-{hi})")
    lo, hi = LIMITS["note_words"]
    if not lo <= words(t["note"]) <= hi:
        probs.append(f"note is {words(t['note'])} words (needs {lo}-{hi})")
    if len(URL.findall(t["note"])) > LIMITS["links_in_note"]:
        probs.append(f"note has more than {LIMITS['links_in_note']} link")
    if len(t["tagline"]) > 60:
        probs.append(f"tagline is {len(t['tagline'])} characters (max 60)")
    ln = t.get("linkedin_note") or ""
    if len(ln) > LIMITS["linkedin_chars"]:
        probs.append(f"linkedin_note is {len(ln)} characters (max {LIMITS['linkedin_chars']})")
    if t["lead"].get("track") == "B" and not ln:
        probs.append("Track B lead has no linkedin_note")
    for n in omit_names(t):
        for field in ("title", "tagline", "profile", "note", "subject", "linkedin_note"):
            if n.lower() in (t.get(field) or "").lower():
                probs.append(f"{field}: names '{n}', which this application omits")
    line = CFG.get("contract_line")
    if line and t["engagement"] in ("contract", "part-time", "freelance", "platform") and line not in t["note"]:
        probs.append(f"note: contract line missing ('{line}')")
    return probs


def cmd_check(a):
    bad = 0
    for f in sorted(TAILOR.glob("*.json")):
        t = json.loads(f.read_text())
        if select(a, [t]):
            p = problems(t)
            if p:
                bad += 1; print(f"\n{t['lead']['name']} ({t['key']})"); [print("  -", x) for x in p]
    print(f"\n{bad} leads with issues")
    return bad

# ---------------------------------------------------------------- render: fill the master, fit the page, write the files


def esc(s):
    s = re.sub(r"(?<!\\)%", r"\\%", s)
    s = re.sub(r"(?<!\\)&", r"\\&", s)
    s = re.sub(r"(?<!\\)_", r"\\_", s)
    s = re.sub(r"(?<!\\)#", r"\\#", s)
    s = re.sub(r"(?<!\\)\$", r"\\$", s)
    return s.replace("\u2014", ", ").replace("\u2013", "-")


def pins(t):
    """Blocks the config says survive every cut for this kind of role, plus the model's own keep list."""
    lead = t["lead"]
    hay = " ".join(str(x) for x in (lead.get("role_family"), lead.get("role"), t.get("title")) if x)
    out = list(t.get("keep", []))
    for rule in CFG.get("pins", []):
        if re.search(rule["when"], hay, re.I):
            out += rule["blocks"]
    return list(dict.fromkeys(out))


def build_tex(t):
    tex = MASTER.read_text()
    tex = tex.replace("<<TITLE>>", esc(t["title"])).replace("<<TAGLINE>>", esc(t["tagline"]))
    tex = tex.replace("<<PROFILE>>", esc(t["profile"]))
    for bid in t.get("omit_blocks", []):
        tex = drop_block(tex, bid)
    for it in t.get("items", []):
        tex = choose_items(tex, it["block"], it["ids"])
    for group in {v["group"] for v in blocks(tex).values() if v["group"]}:
        tex = reorder_group(tex, group, t["rank"])
    for n in omit_names(t):
        assert n.lower() not in tex.lower(), f"'{n}' left in a CV that omits it"
    return tex


def removals(t, tex):
    """Least relevant first; pinned blocks last, cut only when the page leaves no other choice."""
    bs = blocks(tex)
    cuttable = [b for b, v in bs.items() if not v["keep"]]
    ranked = [b for b in t["rank"] if b in cuttable]
    unranked = [b for b in cuttable if b not in ranked]
    order = sorted(unranked, key=lambda b: -bs[b]["start"]) + list(reversed(ranked))
    p = [b for b in pins(t) if b in order]
    return [b for b in order if b not in p] + list(reversed(p))


def apply(tex, cuts):
    for b in cuts:
        tex = drop_block(tex, b)
    return tex


def pages_of(pdf):
    if shutil.which("gs"):
        p = subprocess.run(["gs", "-q", "-dNODISPLAY", "-dNOSAFER", "-c", f"({pdf}) (r) file runpdfbegin pdfpagecount = quit"],
                           capture_output=True, text=True)
        try:
            return int(p.stdout.strip().split()[-1])
        except (ValueError, IndexError):
            pass
    return len(re.findall(rb"/Type\s*/Page\b", Path(pdf).read_bytes())) or 99


def compile_pages(tex, d, stem):
    (d / f"{stem}.tex").write_text(tex)
    p = subprocess.run([TECTONIC, "-X", "compile", f"{stem}.tex"], cwd=d, capture_output=True, text=True)
    if p.returncode:
        return 99, p.stderr[-600:]
    return pages_of(str(d / f"{stem}.pdf")), ""


def target_pages(t):
    lead = t["lead"]
    role = f"{lead.get('role', '')} {t['title']}"
    rx = CFG.get("two_pages_if", r"senior|staff|lead|principal|founding|research|cto|head")
    return 2 if re.search(rx, role, re.I) or t["engagement"] == "cold-pitch" else 1


def fit(t, d, stem):
    base = build_tex(t)
    rs = removals(t, base)
    target = target_pages(t)
    worst, err = compile_pages(apply(base, rs), d, stem)
    if err:
        return None, err, target, []
    if worst > target and target == 1:
        target = 2           # one page is out of reach even fully cut: allow two rather than cut pinned work
    lo, hi = 0, len(rs)
    while lo < hi:           # pages fall as cuts grow, so binary search finds the fewest cuts that fit
        mid = (lo + hi) // 2
        pg, err = compile_pages(apply(base, rs[:mid]), d, stem)
        if err:
            return None, err, target, []
        if pg <= target:
            hi = mid
        else:
            lo = mid + 1
    pg, err = compile_pages(apply(base, rs[:lo]), d, stem)
    return pg, err, target, rs[:lo]


def render_one(t):
    lead = t["lead"]
    d = APPS / t["key"]; d.mkdir(parents=True, exist_ok=True)
    stem = cv_stem(lead["name"])
    pg, err, target, cuts = fit(t, d, stem)
    if err or pg is None:
        return t["key"], f"FAILED {err}"
    risk = t.get("risk", "")
    cut_pins = [b for b in pins(t) if b in cuts]
    if cut_pins:
        risk = (risk.rstrip(". ") + ". " if risk else "") + f"Page limit forced cutting pinned block(s): {', '.join(cut_pins)}."
    link = lead.get("apply_link", "")
    (d / "note.md").write_text(
        f"# {lead['name']}\n\n- Role: {lead.get('role')}\n- Engagement: {t['engagement']}\n- Track: {lead.get('track') or 'A'}\n"
        f"- Email: {lead.get('email') or '(none published)'}" + (f" (source: {lead.get('email_source')})" if lead.get("email") else "") +
        f"\n- Link: {link}\n- Pages: {pg} (target {target}); cut: {', '.join(cuts) or 'nothing'}\n" +
        (f"- CHECK FIRST: {risk}\n" if risk else "") +
        f"\n**Subject:** {t['subject']}\n\n{t['note']}\n\n{SIGNATURE}\n" +
        (f"\n## LinkedIn note ({len(t['linkedin_note'])} chars)\n\n{t['linkedin_note']}\n" if t.get("linkedin_note") else ""))
    wj(d / "email.json", {"key": t["key"], "track": lead.get("track", "A"), "to": lead.get("email", ""),
                          "email_source": lead.get("email_source", ""), "subject": t["subject"],
                          "body": f"{t['note']}\n\n{SIGNATURE}\n", "attachment": str(d / f"{stem}.pdf"), "filename": f"{stem}.pdf"})
    (d / "pages.txt").write_text(f"{pg} (target {target})\ncut: {' '.join(cuts)}\n")
    if shutil.which("pdftotext"):      # plain text for ATS forms that want pasted text
        subprocess.run(["pdftotext", "-layout", f"{stem}.pdf", f"{stem}.txt"], cwd=d, capture_output=True)
    for junk in d.glob(f"{stem}.*"):
        if junk.suffix not in (".pdf", ".tex", ".txt"):
            junk.unlink()
    return t["key"], (f"OVER: {pg} pages, target {target}" if pg > target else "")


def cmd_render(a):
    todo = select(a, [json.loads(f.read_text()) for f in sorted(TAILOR.glob("*.json"))])
    if a.clean_only:
        todo = [t for t in todo if not problems(t)]
    ok = fail = 0
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for key, msg in ex.map(render_one, todo):
            if msg.startswith("FAILED"):
                fail += 1; print(key, msg)
            else:
                ok += 1
                if msg:
                    print(key, msg)
    print(f"rendered {ok}, failed {fail} -> {APPS}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["leads", "blocks", "tailor", "check", "render", "all"])
    ap.add_argument("--only"); ap.add_argument("--jobs", type=int, default=4); ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--keys", help="file with one lead key per line")
    ap.add_argument("--clean-only", action="store_true", help="render only leads that pass check")
    a = ap.parse_args()
    a.keyset = set(Path(a.keys).read_text().split()) if a.keys else None
    if a.cmd == "leads":
        ls = select(a, leads())
        for l in ls:
            print(f"{l['key']:<55} {l['track'] or 'A'} {l['tier']:<14} {l['name']} | {l['role']}")
        print(len(ls), "leads")
    if a.cmd == "blocks":
        for c in catalogue():
            print(f"{c['id']:<24} group={c['group'] or '-':<10} tags={','.join(c['tags']) or '-':<18} "
                  f"{'KEEP ' if c['always_kept'] else ''}{c['first_line'][:70]}")
            for i in c.get("items", []):
                print(f"    item {i['id']:<18} {i['text'][:70]}")
    if a.cmd in ("tailor", "all"):
        cmd_tailor(a)
    if a.cmd in ("check", "all"):
        cmd_check(a)
    if a.cmd in ("render", "all"):
        a.clean_only = a.clean_only or a.cmd == "all"
        cmd_render(a)


if __name__ == "__main__":
    main()
