---
name: ai-writing-signs
description: Scan and fix the "signs of AI writing" catalogued by WikiProject AI Cleanup (chatbot artifacts like oaicite and turn0search tokens, utm_source=chatgpt.com, leftover chatbot talk, unfilled placeholders, stray Markdown, AI vocabulary, copula avoidance, negative parallelisms, vague attribution, puffery, invalid ISBNs, dead or unrelated DOIs and links) plus invisible Unicode. Use when the user asks to clean, check, proofread or finalize text that an AI helped write, to find hallucinated citations, or to remove chatbot leftovers. Also use before finalizing any prose file you wrote.
---

# AI writing signs: scan, fix, verify

This skill turns the catalog at
<https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing> (and the guide at
<https://en.wikipedia.org/wiki/Wikipedia:WikiProject_AI_Cleanup/Guide_and_resources>)
into a repeatable check. It runs on top of `wmguard`, a standard-library Python CLI.

The purpose is **text quality and honest citations**, not disguise. Never use it
to hide AI use where a rule, a publisher, a school or a platform requires
disclosure, and never claim a cleaned text is "undetectable" or "proves human
authorship". Required disclosures stay in the text.

## Find the scripts

```bash
for d in "${WMGUARD_HOME:+$WMGUARD_HOME/scripts}" "${CLAUDE_PLUGIN_ROOT:+$CLAUDE_PLUGIN_ROOT/scripts}" \
         "$HOME/.wmguard/scripts" "$(dirname "$0")/../../scripts" ./scripts; do
  [ -n "$d" ] && [ -f "$d/wmguard.py" ] && WM="$d" && break
done
python3 -I "$WM/wmguard.py" --help >/dev/null && echo "ready: $WM"
```

If nothing answers, ask the user where `wmguard` is installed. Never run a path that has not answered `--help`.

## Workflow

1. **Scan first, change nothing.**
   `python3 -I "$WM/wmguard.py" scan FILE` (or `-` for stdin; add `--json` for tools).
   Exit code 1 means findings. That is a result, not an error.
2. **Read the classes, as the guide does.**
   - `unambiguous`: chatbot artifacts, leftover chatbot talk, placeholders, Markdown in non-Markdown text. Act on these.
   - `probabilistic`: vocabulary, phrasing and style signs. One hit proves nothing. Several independent hits together are worth a rewrite. Do not "fix" a text only because one word matched.
   - `verifiable`: ISBN checksums offline; DOIs and links with `--online`. These are the most reliable test for hallucinated sources.
3. **Fix what is mechanical.**
   `python3 -I "$WM/wmguard.py" fix FILE -o FILE.cleaned` removes invisible Unicode, `oaicite`/`oai_citation`/`turnNsearchN` artifacts, AI `utm_source` parameters and standalone chatbot lines. Opt-in flags: `--typography` (curly to straight quotes), `--dashes`, `--style` (`serves as a` to `is a`, filler openers). Prefer a new file over `--in-place` unless asked.
4. **Rewrite what is probabilistic, by hand, once.** If a `humanizer` skill (blader/humanizer) is installed, you may use its rewrite process for this step; the scan tells you where to look and the scan after it tells you what survived. They do not conflict: humanizer rewrites, this skill also removes artifacts, strips invisible Unicode and verifies sources. Follow `references/rewrite-rules.md` (which includes the process, voice and "when not to act" rules): say the plain thing, keep every fact, number, name and citation, never invent a detail to vary the prose, keep the writer's own voice. For long prose use the sibling skill `clean-user-facing-text`, which measures before and after.
5. **Verify sources, do not just polish them.**
   `python3 -I "$WM/wmguard.py" scan FILE --online` checks DOIs against Crossref, flags DOIs whose title does not match the citation, and lists dead links. Only DOIs and URLs found in the text are sent. If a citation cannot be verified, say so and mark it for the user; do not delete or "repair" it silently. Checking that sources support the claims is the most reliable test of all and no script replaces it.
6. **Scan again** and report: what was removed, what remains, what could not be verified. State that the scan is probabilistic and that statistical (token-sampling) watermarks are only reduced by rewriting, never guaranteed gone.

## What is not covered

Wikipedia-only mechanics (edit filters, templates, AfC drafts, edit summaries,
user pages, categories, speedy deletion) have no equivalent outside the wiki.
`docs/COVERAGE.md` lists every section of the catalog and how it is handled.
Signs go stale as models change: the 2026 era lists are in `scripts/ai_signs.py`
(`VOCAB_ERAS`) and are meant to be edited.
