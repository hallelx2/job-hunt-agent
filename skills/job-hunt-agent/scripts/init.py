#!/usr/bin/env python3
"""Create a job-hunt workspace from the templates and check the machine has what the pipeline needs.

  python3 init.py [DIR]          # default: the current directory
  python3 init.py --check [DIR]  # only report what is installed and what is missing

Copies dossier/, master.tex and config.json (never over a file that exists), makes outreach/, applications/ and out/, writes a
.gitignore that keeps the generated files and anything secret out of git, and starts a git repository so every batch can be
committed. The files hold your phone number, salary floor and every company you applied to: keep the repository private.
"""
import shutil, subprocess, sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
T = KIT / "templates"
TOOLS = [("claude", "every model call (claude -p)", True), ("tectonic", "typesets the CVs", True),
         ("gs", "counts PDF pages for the fit (a slower fallback exists)", False),
         ("pdftotext", "plain-text CV beside each PDF for ATS paste fields", False),
         ("gws", "Gmail drafts and sending (only for the email channel)", False), ("dig", "mail-server check before a send", False)]
IGNORE = """out/
applications/**/*.pdf
applications/**/*.txt
*.env
.env*
credentials*
__pycache__/
"""


def check():
    ok = True
    print(f"python {sys.version.split()[0]}{'' if sys.version_info >= (3, 11) else '  (3.11+ needed)'}")
    for tool, why, required in TOOLS:
        found = shutil.which(tool) or (tool == "gws" and Path("~/.local/bin/gws").expanduser().exists())
        print(f"{'ok  ' if found else ('MISSING' if required else 'absent ')} {tool:<10} {why}")
        ok &= bool(found) or not required
    return ok


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    ws = Path(a[0] if a else ".").expanduser().resolve()
    if "--check" in sys.argv:
        sys.exit(0 if check() else 1)
    ws.mkdir(parents=True, exist_ok=True)
    made = []
    for src, dst in ((T / "dossier", ws / "dossier"), (T / "master.tex", ws / "master.tex"), (T / "config.example.json", ws / "config.json")):
        if dst.exists():
            continue
        (shutil.copytree if src.is_dir() else shutil.copy)(src, dst); made.append(dst.name)
    for d in ("outreach", "applications", "out"):
        (ws / d).mkdir(exist_ok=True)
    if not (ws / ".gitignore").exists():
        (ws / ".gitignore").write_text(IGNORE); made.append(".gitignore")
    if not (ws / ".git").exists() and shutil.which("git"):
        subprocess.run(["git", "init", "-q", str(ws)]); made.append(".git")
    print(f"workspace {ws}: created {', '.join(made) or 'nothing (already set up)'}")
    print("The templates hold a fictional candidate, so the pipeline runs before you change anything. Next:")
    print(f"  python3 {KIT / 'scripts' / 'one.py'} <an Ashby, Greenhouse or Lever posting URL>   # see it work on one job")
    print("  then replace the dossier with your own facts (/job-hunt:setup, or references/dossier.md)\n")
    check()


if __name__ == "__main__":
    main()
