"""Shared plumbing for the job-hunt scripts: workspace paths, config, the claude -p call, and the guards every
piece of text passes (numbers traced to the evidence bank, banned words, banned terms, lengths, links).

Every script finds the workspace the same way: --workspace DIR, else $JOB_HUNT_HOME, else the current directory.
The workspace holds config.json, dossier/, master.tex, outreach/, applications/ and out/ (see templates/).
"""
import json, os, re, subprocess, sys
from pathlib import Path


def workspace():
    if "--workspace" in sys.argv:
        i = sys.argv.index("--workspace")
        ws = Path(sys.argv[i + 1]).expanduser().resolve()
        del sys.argv[i:i + 2]
        return ws
    return Path(os.environ.get("JOB_HUNT_HOME", ".")).expanduser().resolve()


WS = workspace()
CONFIG_PATH = WS / "config.json"
if not CONFIG_PATH.exists():
    sys.exit(f"no config.json in {WS}: copy templates/config.example.json there, or pass --workspace DIR")
CFG = json.loads(CONFIG_PATH.read_text())


def path(key):
    defaults = {"dossier": "dossier", "master_tex": "master.tex", "applications": "applications",
                "outreach": "outreach", "out": "out"}
    return WS / CFG.get("paths", {}).get(key, defaults[key])


DOSSIER, MASTER, APPS, OUTREACH, OUT = (path(k) for k in ("dossier", "master_tex", "applications", "outreach", "out"))
ME = CFG["candidate"]
SIGNATURE = ME["signature"]
LIMITS = {"note_words": [90, 150], "profile_words": [80, 120], "linkedin_chars": 300, "links_in_note": 1, **CFG.get("limits", {})}

DEFAULT_BANNED_WORDS = [
    "excited", "thrilled", "passionate", r"leverag\w*", r"seamless\w*", r"unlock\w*", "game-changer", "cutting-edge",
    "robust", r"synerg\w*", r"spearhead\w*", "results-driven", "I'd love to", "delve", "revolutioni[sz]e", "empower",
]
BANNED_WORDS = re.compile(r"\b(" + "|".join(CFG.get("banned_words", DEFAULT_BANNED_WORDS)) + r")\b|—", re.I)
# Terms that must never appear anywhere he sends: a confidential client, a stale claim, a money figure he withdrew.
BANNED_TERMS = re.compile("|".join(CFG["banned_terms"]), re.I) if CFG.get("banned_terms") else None
NUM = re.compile(r"\d[\d,.]*\d|\d")
URL = re.compile(r"(https?://\S+|www\.\S+|\b[a-z0-9-]+\.(?:com|io|ai|app|store|dev|org|net|co|me|so)\b)", re.I)


def dossier_file(name):
    p = DOSSIER / name
    return p.read_text() if p.exists() else ""


def dossier_bundle(include_voice=True):
    """The whole dossier as one prompt block. The model sees the same facts every script does."""
    parts = [("RULES", "rules.md"), ("PERSON", "person.md"), ("ROLE PLAYBOOKS", "roles.md"), ("EVIDENCE", "evidence.md")]
    if include_voice:
        parts.append(("VOICE SAMPLES (messages he approved word for word; match this voice)", "voice-samples.md"))
    return "\n\n".join(f"DOSSIER {title}:\n{dossier_file(f)}" for title, f in parts if dossier_file(f))


def evidence_text():
    """Everything a number may be traced to: the evidence bank plus the master CV."""
    norm = lambda s: s.replace("\\,", "").replace("{,}", ",")
    return norm(dossier_file("evidence.md") + "\n" + (MASTER.read_text() if MASTER.exists() else ""))


def claude_json(prompt, schema, timeout=900):
    """One structured call to Claude Code in print mode, with no tools, settings, MCP servers or slash commands.
    Returns (structured_output, cost_usd). The model can only answer; it cannot browse, write or send."""
    cmd = [CFG.get("claude_bin", "claude"), "-p", "--output-format", "json", "--json-schema", json.dumps(schema),
           "--setting-sources", "", "--strict-mcp-config", "--disable-slash-commands", "--tools", ""]
    if CFG.get("model"):
        cmd += ["--model", CFG["model"]]
    p = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=timeout)
    try:
        d = json.loads(p.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f"claude -p returned no JSON: {p.stderr[-400:]} {p.stdout[-400:]}")
    if d.get("is_error"):
        raise RuntimeError(f"claude -p error: {d.get('result', '')[:400]}")
    return d.get("structured_output") or {}, d.get("total_cost_usd", 0)


def text_problems(field, txt, evidence, extra_ok=""):
    """Guards for one field of generated text. Numbers must trace to the evidence bank (or the lead itself)."""
    probs = []
    norm = txt.replace("\\,", "").replace("{,}", ",")
    allowed = set(CFG.get("numbers_always_ok", []))
    for n in set(NUM.findall(norm)):
        if n not in evidence and n not in extra_ok and n not in allowed:
            probs.append(f"{field}: number {n} is not in the evidence bank or master CV")
    for b in {m.group(0) for m in BANNED_WORDS.finditer(txt)}:
        probs.append(f"{field}: banned word or em dash '{b}'")
    if BANNED_TERMS:
        for b in {m.group(0) for m in BANNED_TERMS.finditer(txt)}:
            probs.append(f"{field}: banned term '{b}'")
    if "!" in txt:
        probs.append(f"{field}: exclamation mark")
    return probs


def words(s):
    return len(s.split())


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")[:60]


def rj(p, default):
    return json.loads(Path(p).read_text()) if Path(p).exists() else default


def wj(p, data):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(data, ensure_ascii=False, indent=1))


def cv_stem(company):
    pattern = CFG.get("cv_filename", "{name} CV ({company})")
    return pattern.format(name=ME["name"], company=re.sub(r"[^A-Za-z0-9 .&-]", "", company)[:40].strip())
