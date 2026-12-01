# Changelog

## 0.3.0

- New `ai_signs` scanner and fixer covering the WikiProject AI Cleanup catalog (see docs/COVERAGE.md).
- New `wmguard` CLI (`scan`, `fix`, `clean`, `hook`), standard library only.
- New skill `ai-writing-signs`; `remove-ai-marks` and `clean-user-facing-text` repointed to the shared scripts.
- Cross-agent packaging: `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `gemini-extension.json`, `install.py`, pre-commit hook.
- Claude Code hooks now call `wmguard clean`, and never delete lines on their own.
- Tests (`python3 -m unittest discover -s tests`) and CI.

## 0.2.0

- Merge of watermarks-remover 0.7.0 and claude-watermark-remover 0.6.0 into one plugin with a shared `scripts/` folder.

## 0.1.0

- First Claude Code hooks module: strip invisible Unicode from replies and written files.
