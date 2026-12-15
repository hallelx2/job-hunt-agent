#!/usr/bin/env python3
"""Second-opinion passes over tailored applications, each a separate Claude call that sees only what it judges.

  python3 guards.py omit  [--keys FILE] [--dry]   # rejection risk: drop blocks that would count against you (config omit_candidates)
  python3 guards.py voice [--keys FILE] [--dry]   # rewrite notes that drift from dossier/voice-samples.md

Both write their decision into out/tailor/<key>.json (omit_blocks, rewritten text), log it to out/guards/<pass>/<key>.json, and list
changed keys in out/guards/<pass>/changed.keys. After either: tailor.py check, tailor.py render --keys out/guards/<pass>/changed.keys,
and mail.py update for keys that already have a draft.

Every rewrite must pass the same checks as a first draft (tailor.problems); a rewrite that fails is discarded and the old text stays.
"""
import argparse, concurrent.futures as cf, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import CFG, ME, OUT, dossier_file, claude_json, rj, wj
import tailor

TAILOR = OUT / "tailor"
TEXT_FIELDS = ("profile", "subject", "note", "linkedin_note")

OMIT_PROMPT = """You decide what {name}'s job applications should leave out so that nothing in them gets the application rejected.

THE RULE: every line has to help with that employer. Omitting is fine; never invent a replacement and never explain a gap.

PERSON (authoritative):
{person}

OMIT CANDIDATES (each a block of the CV, the names that identify it, and the test for keeping it):
{candidates}

For each application and each candidate, decide "keep" or "omit" with a one-line reason. When unsure for a full-time role at a tiny
early-stage company, omit: the rest of the record carries it.
If you omit a candidate, rewrite profile, subject, note and linkedin_note so none of its names appear: remove the clause or sentence
and repair the sentence around it. Keep every other fact, number, link and sentence as it is, in his voice. The note stays
{lo} to {hi} words. If you keep everything, echo the four texts unchanged.

APPLICATIONS (JSON):
{items}

Return one item per application, same order."""

VOICE_PROMPT = """You are checking cover notes {name} will send against his real voice.

VOICE SAMPLES (approved word for word; this is the standard):
{voice}

THE HOUSE STYLE, as the samples show it:
1. Open on something specific about THEM (the role, their product, a post, their stack).
2. Concrete, checkable observations or proofs, not adjectives.
3. What he built, tied to exactly what they need.
4. A plain, humble ask at the end.
5. Plain words; no hype, no exclamation marks, no em dashes. Numbers only where the current text or FACTS have them; never a new
   number or a new fact.

For each note: verdict "keep" when it already follows the style in substance (wording may differ), echoing subject, note and
linkedin_note unchanged; or "rewrite" when it drifts, saying the drift in one line. A rewrite keeps every fact, number and link from
the current text, uses only facts in the current text or FACTS, is {lo} to {hi} words, has no greeting change and no signature,
and keeps linkedin_note at {chars} characters or fewer (empty stays empty). Never mention anything listed in "never_mention".

FACTS (his evidence bank, the only source for anything about him):
{evidence}

NOTES (JSON):
{items}

Return one item per note, same order."""


def omit_schema(cands):
    return {"type": "object", "required": ["items"], "properties": {"items": {"type": "array", "items": {"type": "object",
            "required": ["key", "decisions", *TEXT_FIELDS], "properties": {
                "key": {"type": "string"},
                "decisions": {"type": "array", "items": {"type": "object", "required": ["block", "verdict", "reason"], "properties": {
                    "block": {"type": "string", "enum": cands}, "verdict": {"type": "string", "enum": ["keep", "omit"]},
                    "reason": {"type": "string"}}}},
                **{f: {"type": "string"} for f in TEXT_FIELDS}}}}}}


VOICE_SCHEMA = {"type": "object", "required": ["items"], "properties": {"items": {"type": "array", "items": {"type": "object",
                "required": ["key", "verdict", "drift", "subject", "note", "linkedin_note"], "properties": {
                    "key": {"type": "string"}, "verdict": {"type": "string", "enum": ["keep", "rewrite"]},
                    "drift": {"type": "string"}, "subject": {"type": "string"}, "note": {"type": "string"},
                    "linkedin_note": {"type": "string"}}}}}}


def load(keys):
    out = []
    for f in sorted(TAILOR.glob("*.json")):
        t = json.loads(f.read_text())
        if keys is None or t["key"] in keys:
            out.append(t)
    return out


def lead_view(t):
    l = t["lead"]
    return {k: l.get(k) for k in ("name", "role", "role_family", "what_they_do", "eligibility_as_posted", "posting_excerpt", "tier", "track") if l.get(k)}


def run(pass_name, a):
    out_dir = OUT / "guards" / pass_name
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = load(a.keyset)
    cands = CFG.get("omit_candidates", [])
    if pass_name == "omit" and not cands:
        print("no omit_candidates in config.json: nothing to decide"); return
    lo, hi = CFG.get("limits", {}).get("note_words", [90, 150])
    chars = CFG.get("limits", {}).get("linkedin_chars", 300)
    changed, cost = [], 0.0
    batches = [ts[i:i + 10] for i in range(0, len(ts), 10)]

    def ask(batch):
        if pass_name == "omit":
            items = [{"key": t["key"], "engagement": t["engagement"], "lead": lead_view(t), "risk": t.get("risk", ""),
                      **{f: t.get(f, "") for f in TEXT_FIELDS}} for t in batch]
            prompt = OMIT_PROMPT.format(name=ME["name"], person=dossier_file("person.md"), lo=lo, hi=hi,
                                        candidates=json.dumps(cands, ensure_ascii=False, indent=1),
                                        items=json.dumps(items, ensure_ascii=False, indent=1))
            return claude_json(prompt, omit_schema([c["block"] for c in cands]))
        items = [{"key": t["key"], "company": t["lead"].get("name"), "role": t["lead"].get("role"),
                  "never_mention": tailor.omit_names(t), "subject": t["subject"], "note": t["note"],
                  "linkedin_note": t.get("linkedin_note", "")} for t in batch]
        prompt = VOICE_PROMPT.format(name=ME["name"], voice=dossier_file("voice-samples.md"), evidence=dossier_file("evidence.md"),
                                     lo=lo, hi=hi, chars=chars, items=json.dumps(items, ensure_ascii=False, indent=1))
        return claude_json(prompt, VOICE_SCHEMA)

    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for batch, fut in [(b, ex.submit(ask, b)) for b in batches]:
            try:
                res, c = fut.result()
            except Exception as e:
                print("batch failed:", [t["key"] for t in batch], e); continue
            cost += c
            byk = {t["key"]: t for t in batch}
            for it in res.get("items", []):
                t = byk.get(it.get("key"))
                if not t:
                    continue
                new = json.loads(json.dumps(t))
                if pass_name == "omit":
                    new["omit_blocks"] = [d["block"] for d in it["decisions"] if d["verdict"] == "omit"]
                    new["omit_reasons"] = {d["block"]: d["reason"] for d in it["decisions"]}
                    for f in TEXT_FIELDS:
                        new[f] = it[f]
                    label = f"omit {new['omit_blocks'] or 'nothing'}"
                else:
                    if it["verdict"] == "keep":
                        wj(out_dir / f"{t['key']}.json", it); continue
                    for f in ("subject", "note", "linkedin_note"):
                        new[f] = it[f]
                    label = f"rewrite: {it['drift']}"
                before = set(tailor.problems(t))
                after = [p for p in tailor.problems(new) if p not in before]
                wj(out_dir / f"{t['key']}.json", {**it, "new_problems": after})
                if after:
                    print(f"{t['key']}: {label}, REJECTED (would add: {'; '.join(after)})"); continue
                matters = any(new.get(f) != t.get(f) for f in TEXT_FIELDS) or new.get("omit_blocks") != t.get("omit_blocks", [])
                print(f"{t['key']}: {label}")
                if not a.dry and new != t:
                    wj(TAILOR / f"{t['key']}.json", new)      # the decision and its reason are kept even when nothing changes
                    if matters:
                        changed.append(t["key"])
    (out_dir / "changed.keys").write_text("\n".join(changed) + ("\n" if changed else ""))
    print(f"{len(changed)} changed, ${cost:.2f}. Next: tailor.py check; tailor.py render --keys {out_dir / 'changed.keys'}; "
          f"mail.py update <drafted keys>")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pass_name", choices=["omit", "voice"])
    ap.add_argument("--keys"); ap.add_argument("--dry", action="store_true"); ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    a.keyset = set(Path(a.keys).read_text().split()) if a.keys else None
    run(a.pass_name, a)


if __name__ == "__main__":
    main()
