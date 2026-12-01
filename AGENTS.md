# watermark-guard: instructions for coding agents

This repository ships `wmguard`, a standard-library Python CLI, and three Agent Skills
(`skills/*/SKILL.md`). Any agent that can run a shell command can use it.

## When to use it

- After you write or edit prose, documentation, README text, emails, reports or any
  user-facing text: run `wmguard scan FILE`.
- Before you finalize text that contains citations: run `wmguard scan FILE --online`.
- When a user asks to "clean", "humanize", "remove watermarks", "remove AI traces" or
  "check for hallucinated sources".

## Commands

```bash
python3 -I scripts/wmguard.py scan FILE            # report only; exit 1 on findings
python3 -I scripts/wmguard.py scan FILE --online   # also check DOIs and links (sends only those to the network)
python3 -I scripts/wmguard.py fix FILE -o OUT      # safe fixes; never overwrites unless --in-place
python3 -I scripts/wmguard.py fix FILE --style --typography
printf '%s' "$TEXT" | python3 -I scripts/wmguard.py clean -
```

Installed copies live in `~/.wmguard/scripts` (see `docs/AGENTS-GUIDE.md`).

## Rules

1. Scan first, then fix. Do not rewrite text because one weak sign matched.
2. Never invent facts, sources or quotes to make text read differently. If a citation
   fails verification, report it; do not delete or "repair" it silently.
3. Keep required disclosures (academic, legal, platform, regulatory) in the text.
4. Never claim cleaned text is undetectable or proves human authorship.
5. Leave code, commands, identifiers, paths and verbatim quotations unchanged.
6. Do not emit zero-width or other invisible Unicode characters in anything you write.

Details: `skills/ai-writing-signs/SKILL.md`, coverage matrix: `docs/COVERAGE.md`.
