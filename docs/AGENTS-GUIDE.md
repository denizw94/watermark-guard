# Using watermark-guard with each agent

Three mechanisms cover almost every agent. Pick what your tool supports.

| Mechanism | Files | Tools that read it (per their public docs; verify for your version) |
| --- | --- | --- |
| Plugin with hooks | `.claude-plugin/`, `hooks/` | Claude Code; Claude Cowork uses the same plugin format |
| Agent Skills (`SKILL.md`) | `skills/*/SKILL.md` | Claude Code, Codex CLI, Gemini CLI and other tools that adopted the skill folder convention |
| Instructions file | `AGENTS.md` (`CLAUDE.md`, `GEMINI.md` import it) | Codex, Cursor, Copilot agents, Gemini CLI, Antigravity and many more |
| Plain CLI | `scripts/wmguard.py` | anything that can run a shell command |

**Status:** tested by the author on Claude Code only. Everything else rests on the tool's own
documented conventions. If a path or format has changed, `install.py --dest` and the plain CLI
always work.

## Claude Code

```text
/plugin marketplace add denizw94/watermark-guard
/plugin install watermark-guard@watermark-guard
```

Skills appear namespaced (`watermark-guard:ai-writing-signs`). Hooks are active after install.
Disable the original `watermarks-remover` plugin if you had it: this one contains its skills and
scripts, so both together are redundant.

## Claude Cowork

Same plugin format. Add the repository through Cowork's plugin settings. If hooks are not
supported there, the skills still work; ask Cowork to "scan this file for AI writing signs".

## Codex CLI

```bash
python3 install.py --agent codex
python3 install.py --agents-md ./AGENTS.md    # optional, per project
```

Codex reads `AGENTS.md` from the project and `~/.codex/AGENTS.md` globally. The installer puts
the skills in `~/.codex/skills/`; if your version looks elsewhere, use `--dest`.

## Gemini CLI

```bash
gemini extensions install https://github.com/denizw94/watermark-guard
# or
python3 install.py --agent gemini
```

The extension manifest loads `GEMINI.md`, which imports `AGENTS.md`.

## Antigravity, Cursor, Copilot, Windsurf, and others

Antigravity and most editor agents read `AGENTS.md` or their own rules file. Either:

```bash
python3 install.py --agents-md ./AGENTS.md
```

or copy the block from `AGENTS.md` into the tool's rules file (for example `.cursor/rules/`,
`.github/copilot-instructions.md`). Then the agent runs `wmguard` through its terminal tool.

## "GPT Work" and other hosted agents

I could not verify how this product loads extensions. If it can run a shell command or has a
code interpreter, upload `scripts/` and tell it to run `python3 -I scripts/wmguard.py scan FILE`.
If it only accepts an instruction text, paste the Rules section of `AGENTS.md`; you then get
the behaviour rules but no automatic scan.

## Agents with hooks other than Claude Code

`wmguard hook` reads a Claude-style PostToolUse JSON payload (`tool_input.file_path`, `cwd`) on
stdin and cleans that file. If your agent can run a command after file writes and can pass a
JSON payload of that shape, wire it up:

```bash
python3 -I ~/.wmguard/scripts/wmguard.py hook
```

## Git and CI for any agent's output

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/denizw94/watermark-guard
    rev: v0.4.0
    hooks:
      - id: wmguard-scan
```

or in CI: `python3 -I scripts/wmguard.py scan --fail-on unambiguous FILE...` (one file per call).

## Troubleshooting

- `command not found: python3`: install Python 3.10 or newer.
- `ready:` line does not print in a skill: set `WMGUARD_HOME` to the folder that contains `scripts/`.
- Scan exit code 1 is a finding, not a failure.
- False positives: probabilistic signs are meant to be read together. Fix only what is real.
