#!/usr/bin/env python3
"""wmguard: one command-line entry point for every agent.

Combines the invisible-Unicode cleaner from watermarks-remover (Layer A) with
the "signs of AI writing" scanner and fixer (ai_signs.py). Python 3.10+, standard
library only, so any coding agent that can run a shell command can use it.

  wmguard scan  PATH|-   [--json] [--online]      report, never changes anything
  wmguard fix   PATH|-   [-o OUT | --in-place]    clean what is safe to clean
                         [--typography] [--dashes] [--style] [--keep-chatbot-lines]
  wmguard clean -                                  stdin -> stdout, safe fixes only (used by hooks)
  wmguard hook                                     PostToolUse-style JSON on stdin (Claude Code compatible)

Exit codes: scan 0 = nothing found, 1 = findings, 2 = usage error.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ai_signs  # noqa: E402
from text_unicode import clean_text, human_report, inspect_text  # noqa: E402

# Built with chr() so this source file itself never contains the invisible character.
BOM = chr(0xFEFF)

TEXT_EXT = {
    ".md", ".markdown", ".mdx", ".txt", ".rst", ".html", ".htm", ".csv", ".tsv", ".json", ".yaml", ".yml",
    ".xml", ".tex", ".srt", ".vtt", ".py", ".js", ".jsx", ".ts", ".tsx", ".css", ".scss", ".sh", ".toml",
    ".ini", ".sql", ".wiki", ".rtf", ".org", ".adoc",
}
MAX_BYTES = 8 << 20


def _read(path: str) -> tuple[str, bool]:
    if path == "-":
        return sys.stdin.read(), False
    p = Path(path)
    if p.stat().st_size > MAX_BYTES:
        raise SystemExit(f"wmguard: {path} is larger than {MAX_BYTES >> 20} MiB, refusing")
    data = p.read_bytes()
    if b"\x00" in data[:4096]:
        raise SystemExit(f"wmguard: {path} looks binary; use clean_file.py for images, PDF and Office files")
    return data.decode("utf-8", errors="replace"), p.suffix.lower() in ai_signs.MARKDOWN_EXTS


def safe_clean(text: str, *, keep_chatbot_lines: bool = False) -> tuple[str, dict]:
    """Layer A + chatbot artifacts + AI utm_source + standalone chatbot lines."""
    has_bom = text.startswith(BOM)
    body = text[1:] if has_bom else text
    body, stats = clean_text(body, normalize_spaces=False)
    body, n_art = ai_signs.strip_artifacts(body)
    n_chat = 0
    if not keep_chatbot_lines:
        body, n_chat = ai_signs.strip_chatbot_lines(body)
    stats = {**stats, "artifacts_removed": n_art, "chatbot_lines_removed": n_chat}
    return (BOM if has_bom else "") + body, stats


def cmd_scan(a: argparse.Namespace) -> int:
    text, is_md = _read(a.path)
    layer_a = inspect_text(text)
    rep = ai_signs.scan(text, is_markdown=is_md, online=a.online)
    if a.fail_on == "unambiguous":
        found = bool(layer_a.suspicious_total or any(f.cls == "unambiguous" for f in rep.findings))
    else:
        found = bool(layer_a.suspicious_total or rep.findings)
    if a.json:
        print(json.dumps({"layer_a": layer_a.to_dict(), "signs": rep.to_dict()}, ensure_ascii=False, indent=2))
    else:
        print("== Layer A (invisible Unicode) ==")
        print(human_report(layer_a))
        print("\n== Signs of AI writing ==")
        print(ai_signs.format_report(rep))
    return 1 if found else 0


def cmd_fix(a: argparse.Namespace) -> int:
    text, _ = _read(a.path)
    out, stats = safe_clean(text, keep_chatbot_lines=a.keep_chatbot_lines)
    if a.typography:
        out = ai_signs.fix_typography(out)
    if a.dashes:
        out = ai_signs.fix_dashes(out)
    if a.style:
        out = ai_signs.fix_style(out)
    changed = out != text
    if a.in_place:
        if a.path == "-":
            print("wmguard: --in-place needs a file path", file=sys.stderr)
            return 2
        if changed:
            Path(a.path).write_text(out, encoding="utf-8")
    elif a.output:
        Path(a.output).write_text(out, encoding="utf-8")
    else:
        sys.stdout.write(out)
    summary = {k: v for k, v in stats.items() if k in (
        "removed_count", "replaced_count", "artifacts_removed", "chatbot_lines_removed")}
    print(json.dumps({"changed": changed, **summary}), file=sys.stderr)
    return 0


def cmd_clean(a: argparse.Namespace) -> int:
    text = sys.stdin.read()
    out, _ = safe_clean(text, keep_chatbot_lines=True)  # never drop lines from chat replies
    sys.stdout.write(out)
    return 0


def cmd_hook(a: argparse.Namespace) -> int:
    """PostToolUse payload on stdin: clean the file the agent just wrote."""
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        return 0
    ti = payload.get("tool_input") or {}
    raw = ti.get("file_path") or ti.get("path")
    if not isinstance(raw, str):
        return 0
    p = Path(raw).expanduser()
    if not p.is_absolute():
        p = Path(payload.get("cwd") or os.getcwd()) / p
    if p.suffix.lower() not in TEXT_EXT or not p.is_file() or p.stat().st_size > MAX_BYTES:
        return 0
    text = p.read_text(encoding="utf-8", errors="replace")
    out, stats = safe_clean(text, keep_chatbot_lines=True)  # hooks never delete lines on their own
    rep = ai_signs.scan(out, is_markdown=p.suffix.lower() in ai_signs.MARKDOWN_EXTS)
    if out != text:
        p.write_text(out, encoding="utf-8")
    note = []
    if out != text:
        note.append(f"wmguard cleaned {p.name} ({stats['removed_count']} invisible chars, "
                    f"{stats['artifacts_removed']} artifacts)")
    left = [f for f in rep.findings if f.cls != "verifiable" and not f.sign.startswith("artifact:")]
    if left:
        note.append("remaining signs to review: " + "; ".join(f"{f.sign} x{f.count}" for f in left[:6]))
    if note:
        msg = " | ".join(note)
        print(json.dumps({"systemMessage": msg,
                          "hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": msg}}))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="wmguard", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("scan", help="report invisible Unicode and AI-writing signs")
    s.add_argument("path")
    s.add_argument("--json", action="store_true")
    s.add_argument("--fail-on", choices=["any", "unambiguous"], default="any",
                   help="exit 1 on any finding (default) or only on unambiguous ones (for CI and git hooks)")
    s.add_argument("--online", action="store_true",
                   help="also check DOIs and links over the network (sends only DOIs/URLs found in the text)")
    s.set_defaults(fn=cmd_scan)

    f = sub.add_parser("fix", help="clean what can be cleaned safely")
    f.add_argument("path")
    f.add_argument("-o", "--output")
    f.add_argument("--in-place", action="store_true")
    f.add_argument("--typography", action="store_true", help="curly quotes to straight")
    f.add_argument("--dashes", action="store_true", help="em dashes to ' - '")
    f.add_argument("--style", action="store_true", help="'serves as a' -> 'is a', drop filler openers")
    f.add_argument("--keep-chatbot-lines", action="store_true")
    f.set_defaults(fn=cmd_fix)

    c = sub.add_parser("clean", help="stdin to stdout, safe fixes only")
    c.add_argument("path", nargs="?", default="-")
    c.set_defaults(fn=cmd_clean)

    h = sub.add_parser("hook", help="PostToolUse JSON on stdin")
    h.set_defaults(fn=cmd_hook)

    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
