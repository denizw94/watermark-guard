# watermark-guard

[Deutsche Version](README.de.md)

Hygiene for AI-assisted text, for **every coding agent**. It does three things:

1. **Strips invisible Unicode** (zero-width characters, tag characters, odd spaces) and **chatbot artifacts** (`contentReference[oaicite:1]`, `turn0search0`, `utm_source=chatgpt.com`) from what an agent writes.
2. **Scans for the signs of AI writing** catalogued by [WikiProject AI Cleanup](https://en.wikipedia.org/wiki/Wikipedia:WikiProject_AI_Cleanup/Guide_and_resources): chatbot talk left in the text, unfilled placeholders, stray Markdown, "AI vocabulary", `serves as a` constructions, negative parallelisms, vague attribution, puffery, and more. See the [coverage matrix](docs/COVERAGE.md).
3. **Verifies citations** instead of polishing them: ISBN checksums offline, DOIs and links online (`--online`).

It is a merge of two MIT projects, [watermarks-remover](https://github.com/guillaumemeyer/watermarks-remover) and [claude-watermark-remover](https://github.com/haidrrrry/claude-watermark-remover), plus the new `ai_signs` scanner. Pattern ideas and the rewrite process also draw on [blader/humanizer](https://github.com/blader/humanizer) (MIT). See [NOTICE.md](NOTICE.md).

## What it is, and what it is not

- It improves text quality and catches hallucinated sources. It does **not** make text undetectable, does not prove human authorship, and does not remove statistical (token-sampling) watermarks. Only a real rewrite weakens those, and nothing here guarantees it.
- Detection signs are **probabilistic**. The guide it is based on says so itself: humans spot AI text barely better than chance, and detectors have false positives. So single weak signs never produce a verdict here, and only artifacts count as "unambiguous".
- Use it on text you own or are allowed to process, and keep required disclosures (academic, legal, platform) in place. Wikipedia, for one, bans LLM-generated article text; this tool is not a way around that.

## Install

Pick the line for your tool. All paths need **Python 3.10+** and nothing else.

### Claude Code (plugin, with automatic hooks)

```text
/plugin marketplace add denizw94/watermark-guard
/plugin install watermark-guard@watermark-guard
```

This gives you the three skills **and** the hooks: every reply and every Write/Edit is cleaned before it is stored, and text files Claude reads are re-checked on disk. See [docs/MOD-GUIDE.md](docs/MOD-GUIDE.md).

### Claude Cowork

Cowork uses the same plugin format as Claude Code. Add the repository as a plugin source in Cowork's plugin settings, or upload the folder. *Not tested by the author; the hooks in `hooks/` may not run in Cowork, in which case the skills still work.*

### Codex CLI, Gemini CLI, Antigravity, Cursor, Copilot, and any other agent

```bash
git clone https://github.com/denizw94/watermark-guard.git
cd watermark-guard
python3 install.py                 # scripts to ~/.wmguard, skills for every agent folder it finds
python3 install.py --agent codex   # or: claude, gemini, agents
python3 install.py --dest ~/path/to/your/skills
python3 install.py --agents-md ./AGENTS.md   # for tools that only read an instructions file
python3 install.py --dry-run       # preview
```

- **Gemini CLI** can also install it as an extension: `gemini extensions install https://github.com/denizw94/watermark-guard`. The extension loads [GEMINI.md](GEMINI.md), which points to [AGENTS.md](AGENTS.md).
- **Tools that read `AGENTS.md`** (Codex, Cursor, Copilot agents, Antigravity and others): this repository's [AGENTS.md](AGENTS.md) works as is; `--agents-md` adds a short managed block to your own project file.
- **Anything else**: if the agent can run a shell command, tell it to run `python3 -I ~/.wmguard/scripts/wmguard.py scan FILE`. That is all the CLI needs.

Verification status: tested by the author on **Claude Code** only. The other agents are supported through documented, standard mechanisms (`AGENTS.md`, `SKILL.md`, extension manifest, plain CLI) but not run by me. Reports welcome; see [docs/AGENTS-GUIDE.md](docs/AGENTS-GUIDE.md).

## Use it

```bash
wmguard scan report.md                 # report only; exit 1 if anything is found
wmguard scan report.md --json          # machine-readable
wmguard scan report.md --online        # also check DOIs and links (only those are sent)
wmguard scan report.md --fail-on unambiguous    # for CI and git hooks
wmguard fix  report.md -o report.cleaned.md     # safe fixes
wmguard fix  report.md --in-place --style --typography
cat draft.txt | wmguard clean -        # stdin to stdout
```

Without installing: `python3 -I scripts/wmguard.py ...` from a clone.

| Command | Changes files? | What it does |
| --- | --- | --- |
| `scan` | never | Layer A (invisible Unicode) and AI-writing signs, grouped as `unambiguous`, `probabilistic`, `verifiable` |
| `fix` | only to `-o` or `--in-place` | removes invisible Unicode, chatbot artifacts, AI `utm_source`, standalone chatbot lines; opt-in `--style`, `--typography`, `--dashes` |
| `clean` | stdin to stdout | the safe subset used by hooks; never deletes lines |
| `hook` | the file named in a PostToolUse payload | for agents with Claude-style hooks |

Example:

```text
$ wmguard scan draft.txt
Verdict: unambiguous AI/chatbot artifacts present
  [unambiguous] artifact:oaicite x1 line 6 [fixable]: chatbot citation/markup artifact (oaicite)
  [unambiguous] chatbot-communication x3 line 1 [fixable]: line is chatbot correspondence, not content
  [probabilistic] copula-avoidance x3 line 4 [fixable]: e.g. 'serves as a'
  [probabilistic] significance-puffery x3 line 4: e.g. 'stands as a testament to'
  [verifiable] invalid-isbn x1 line 6: ISBN 978-0-306-40615-8 fails its checksum (possibly hallucinated)
```

### Skills

| Skill | Use it for |
| --- | --- |
| `ai-writing-signs` | the full scan, fix, rewrite, verify loop above, with [rewrite rules](skills/ai-writing-signs/references/rewrite-rules.md). Works alongside the `humanizer` skill if you have it: humanizer rewrites, this skill also cleans artifacts and verifies sources |
| `remove-ai-marks` | files: C2PA / Content Credentials, EXIF/XMP, PDF, DOCX, ODT, HTML, MD, TEX, images. Local scripts first; the optional HTTP service of watermarks-remover only for heavy pixel backends |
| `clean-user-facing-text` | final pass on prose: measures first, rewrites only when AI density is high, keeps facts and voice |

Ask your agent in plain words ("scan this report for AI traces and hallucinated sources", "clean this text"), or call the skill by name.

### Git hook

With [pre-commit](https://pre-commit.com):

```yaml
repos:
  - repo: https://github.com/denizw94/watermark-guard
    rev: v0.4.0
    hooks:
      - id: wmguard-scan
```

## Repository layout

```text
.claude-plugin/        Claude Code plugin + marketplace manifest
hooks/                 Claude Code hooks module (the "mod")
skills/                Agent Skills (SKILL.md), usable by any tool that reads them
scripts/               wmguard.py, ai_signs.py and the merged upstream cleaners
install.py             installer for non-Claude agents
AGENTS.md              universal agent instructions (CLAUDE.md and GEMINI.md import it)
gemini-extension.json  Gemini CLI extension manifest
docs/                  COVERAGE.md, AGENTS-GUIDE.md, MOD-GUIDE.md
tests/                 python3 -m unittest discover -s tests
```

## Safety notes

- The hooks write to files. They only strip invisible characters, chatbot artifacts and AI `utm_source` parameters, on text files up to 4 MiB, and they never delete lines on their own. There is no backup; keep your work in git.
- `--online` sends only the DOIs and URLs found in your text, to Crossref and the linked hosts. It refuses non-http(s) URLs and private or loopback addresses, including on redirects.
- Everything else runs locally. No telemetry.

## Contributing, license

See [CONTRIBUTING.md](CONTRIBUTING.md). MIT, see [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md).
