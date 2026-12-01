#!/usr/bin/env python3
"""Install watermark-guard for any coding agent. Standard library only (Python 3.10+).

  python3 install.py                      scripts to ~/.wmguard + skills for every agent whose folder exists
  python3 install.py --agent codex        one agent only (claude, codex, gemini, agents)
  python3 install.py --dest ~/x/skills    any other skills folder
  python3 install.py --agents-md AGENTS.md   add the managed instruction block to a project file
  python3 install.py --uninstall          remove what this script installed
  python3 install.py --dry-run            show what would happen

Skill folders follow each tool's documented convention at the time of writing.
If your tool uses another folder, pass --dest.
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKILLS = ["ai-writing-signs", "remove-ai-marks", "clean-user-facing-text"]
HOME = Path.home()
TARGETS = {
    "claude": HOME / ".claude" / "skills",
    "codex": HOME / ".codex" / "skills",
    "gemini": HOME / ".gemini" / "skills",
    "agents": HOME / ".agents" / "skills",
}
BEGIN, END = "<!-- wmguard:begin -->", "<!-- wmguard:end -->"
BLOCK = f"""{BEGIN}
## wmguard (AI-writing hygiene)
After writing or editing prose, run `python3 -I ~/.wmguard/scripts/wmguard.py scan FILE`.
Fix mechanical findings with `... fix FILE -o OUT`; verify citations with `scan FILE --online`.
Never invent facts or sources, keep required disclosures, never claim text is undetectable.
Full rules: ~/.wmguard/AGENTS.md
{END}
"""


def wm_home() -> Path:
    return Path(os.environ.get("WMGUARD_HOME") or HOME / ".wmguard")


def say(dry: bool, msg: str) -> None:
    print(("[dry-run] " if dry else "") + msg)


def copy_tree(src: Path, dst: Path, dry: bool) -> None:
    say(dry, f"copy {src.relative_to(ROOT)} -> {dst}")
    if dry:
        return
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".in_use"))


def install(a: argparse.Namespace) -> int:
    home = wm_home()
    copy_tree(ROOT / "scripts", home / "scripts", a.dry_run)
    if not a.dry_run:
        shutil.copy2(ROOT / "AGENTS.md", home / "AGENTS.md")
        (home / "bin").mkdir(exist_ok=True)
        launcher = home / "bin" / "wmguard"
        launcher.write_text('#!/bin/sh\nexec python3 -I "' + str(home / "scripts" / "wmguard.py") + '" "$@"\n')
        launcher.chmod(0o755)
    say(a.dry_run, f"launcher: {home / 'bin' / 'wmguard'} (add {home / 'bin'} to PATH if you want `wmguard`)")

    dests: list[Path] = []
    if a.dest:
        dests.append(Path(a.dest).expanduser())
    else:
        names = [a.agent] if a.agent else list(TARGETS)
        for n in names:
            d = TARGETS[n]
            if a.agent or d.parent.exists():  # only touch tools that are actually installed
                dests.append(d)
    if not dests:
        print("No agent folder found. Use --agent NAME or --dest DIR.", file=sys.stderr)
    for d in dests:
        for s in SKILLS:
            copy_tree(ROOT / "skills" / s, d / s, a.dry_run)
    if a.agents_md:
        p = Path(a.agents_md).expanduser()
        old = p.read_text(encoding="utf-8") if p.exists() else ""
        if BEGIN in old:
            say(a.dry_run, f"{p}: block already present")
        else:
            say(a.dry_run, f"append instruction block to {p}")
            if not a.dry_run:
                p.write_text(old + ("\n" if old and not old.endswith("\n") else "") + BLOCK, encoding="utf-8")
    print("Done. Test: python3 -I " + str(home / "scripts" / "wmguard.py") + " --help")
    return 0


def uninstall(a: argparse.Namespace) -> int:
    dests = [Path(a.dest).expanduser()] if a.dest else list(TARGETS.values())
    for d in dests:
        for s in SKILLS:
            if (d / s).exists():
                say(a.dry_run, f"remove {d / s}")
                if not a.dry_run:
                    shutil.rmtree(d / s)
    if wm_home().exists():
        say(a.dry_run, f"remove {wm_home()}")
        if not a.dry_run:
            shutil.rmtree(wm_home())
    if a.agents_md:
        p = Path(a.agents_md).expanduser()
        if p.exists() and BEGIN in p.read_text(encoding="utf-8"):
            t = p.read_text(encoding="utf-8")
            t = t[: t.index(BEGIN)] + t[t.index(END) + len(END):].lstrip("\n")
            say(a.dry_run, f"remove block from {p}")
            if not a.dry_run:
                p.write_text(t, encoding="utf-8")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--agent", choices=sorted(TARGETS))
    ap.add_argument("--dest")
    ap.add_argument("--agents-md")
    ap.add_argument("--uninstall", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    return uninstall(a) if a.uninstall else install(a)


if __name__ == "__main__":
    raise SystemExit(main())
