# Using and changing the Claude Code mod

The "mod" is the hooks module in [`hooks/register.ts`](../hooks/register.ts). It runs inside
Claude Code and applies `wmguard` automatically. Other agents do not run it; they use the skills
and the CLI (see [AGENTS-GUIDE.md](AGENTS-GUIDE.md)).

## What it does

| Hook | When | Action |
| --- | --- | --- |
| `session.append` (door `response`) | before each reply is stored | cleans every text block of the reply |
| `tool.call` for `Write`, `Edit`, `MultiEdit` | before the tool runs | cleans the new content; afterwards re-checks the file on disk |
| `tool.call` for `Read` | before the tool runs | re-checks the text file and cleans it in place |
| `prompt.compose` | each session | adds one short rule to the system prompt: never emit invisible characters |

"Cleans" means `wmguard clean`: invisible Unicode, chatbot citation artifacts, AI `utm_source`
parameters. It never deletes lines. A toast tells you how many characters were removed.

Limits: only text files with known extensions up to 4 MiB; files created through `Bash` and
notebooks are not covered; there is no backup. If Python 3 is missing, a small fallback strips
the unambiguous zero-width characters.

## Install and load

- Through the plugin (recommended): see the [README](../README.md).
- During development: `claude --plugin-dir /path/to/watermark-guard`, or put the folder under
  `~/.claude/dev-mods/<session-id>/` for hot reload in an app session that allows mods.
- Check it: `claude plugin validate /path/to/watermark-guard` should print `Validation passed`.

Try it: ask Claude to write a file containing a zero-width space, then run
`wmguard scan` on it. The scan should report nothing.

## Turn parts off

Open `hooks/register.ts` and remove or comment out the `on(...)` block you do not want, for
example the `Read` block if you do not want files changed when they are read. The blocks are
numbered 1 to 4 in comments. Reload by restarting the session.

## Add your own rules

Everything the hooks strip comes from `scripts/wmguard.py` and its helpers, so a change there
applies to the CLI, the skills and the mod at once.

- New chatbot artifact pattern: add a regex to `ARTIFACT_PATTERNS` in `scripts/ai_signs.py`.
- New phrase sign: add an entry to `PHRASE_SIGNS` (name, catalog section, regex).
- New vocabulary or a new model era: edit `VOCAB_STRONG`, `VOCAB_WEAK`, `VOCAB_ERAS`.
  The catalog it follows says these lists age quickly, so expect to maintain them.
- New tool name for generator metadata (images, documents): `AI_GENERATOR_PRODUCTS` in
  `scripts/image_meta.py` and `_GENERATOR_AI_RE` in `scripts/container_meta.py`.

Then run `python3 -m unittest discover -s tests -v` and add a test next to the others.

## Writing a hooks module like this one

A mod is three files: `.claude-plugin/plugin.json`, `hooks/hooks.json` (`{ "modules": ["./register.ts"] }`)
and the module, which exports `register`:

```ts
import type { Register } from 'claude-code'

export const register: Register = on => {
  on('tool.call', { tool: 'Write' }, async ($, e, next) => {
    const ran = await next({ ...e, content: e.content.trim() + '\n' })
    return ran
  })
}
```

Notes learned while building this one:

- Helper functions that receive `$` must be declared at the top level of the file, not inside
  `register`; the validator follows `$` only through top-level functions.
- Keep invisible characters out of the module's own source: write them as `\uXXXX` escapes or
  build them with `String.fromCodePoint`. A tool that cleans files will otherwise clean the module itself.
- A hook that gates something should end in `.catch(($, e, next) => next.called ? next(e) : next(e))`
  so a failure lets the call through.
