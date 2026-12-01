# Coverage of the WikiProject AI Cleanup catalog

Source: [Wikipedia:WikiProject AI Cleanup/Guide and resources](https://en.wikipedia.org/wiki/Wikipedia:WikiProject_AI_Cleanup/Guide_and_resources)
and the catalog it points to, [Wikipedia:Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing),
read on 2026-12-01. The guide itself says parts of the catalog are outdated for the
newest models, so the word lists are data in `scripts/ai_signs.py`, meant to be updated.

Legend: **Fix** = removed or corrected by `wmguard fix` (or the hooks). **Flag** = detected and
reported by `wmguard scan`, with rewrite rules in
[`rewrite-rules.md`](../skills/ai-writing-signs/references/rewrite-rules.md). **Verify** = checked offline or with `--online`.
**N/A** = only meaningful inside Wikipedia.

## Content

| Sign in the catalog | Status | How |
| --- | --- | --- |
| Undue emphasis on significance, legacy, broader trends | Flag | `significance-puffery` |
| Influence on "discussions about related topics" | Flag | `significance-puffery` |
| Undue emphasis on notability, attribution, media coverage | Flag | `vague-attribution`, `promotional` (partial) |
| Emphasis on identification by primary sources, online presence | Flag (partial) | covered only where phrasing matches `vague-attribution`; needs human review |
| Superficial analyses ("-ing" tails) | Flag (partial) | vocabulary list (`highlighting`, `showcasing`, `emphasizing`) |
| Vague expression of connection or association | Flag | `vague-connection` |
| Vague attributions and overgeneralization of opinions | Flag | `vague-attribution` |
| Outline-like conclusions about challenges and future prospects | Flag | `outline-conclusion` |
| "Awards and recognition" section | N/A | wiki article structure |

## Language and grammar

| Sign | Status | How |
| --- | --- | --- |
| High density of "AI vocabulary" (by era: 2023, 2024-25, 2025-26, 2026+) | Flag | `ai-vocabulary`, strong/weak word sets, per-era term matches in `--json` |
| "Additionally," at sentence start | Flag, Fix (`--style`) | `sentence-initial-additionally` |
| Avoidance of basic copulatives | Flag, Fix (`--style`) | `copula-avoidance` |
| Negative parallelisms ("not just X, but Y") | Flag | `negative-parallelism` |
| Leads treating list titles as proper nouns | N/A | wiki article leads |
| Rule of three | Flag | `rule-of-three` (density threshold only) |
| Elegant variation / lexical diversity | Flag | stylometry in `inspect_text.py --stylometry` (MATTR, burstiness) |

## Style

| Sign | Status | How |
| --- | --- | --- |
| Title case in headings | Flag | `title-case-headings` |
| Overuse of boldface, asterisk bold | Flag | `markdown:bold-asterisks` (outside Markdown files) |
| Inline-header vertical lists | Not covered | needs layout judgement |
| Wrong heading levels | Flag (partial) | `markdown:hash-headings` outside Markdown |
| Emoji in headings and list items | Flag | `emoji-lead` |
| Curly quotes and apostrophes | Flag, Fix (`--typography`) | `curly-quotes` |
| Em-dash overuse (marked historical by the catalog for 2026) | Flag, Fix (`--dashes`) | `em-dash-density`, weak signal by design |

## Communication intended for the user

| Sign | Status | How |
| --- | --- | --- |
| Collaborative communication ("Certainly!", "I hope this helps", "Would you like...") | Flag, Fix | `chatbot-communication` (standalone lines removed by `fix`; hooks only report) |
| Knowledge-cutoff statements, "as an AI language model" | Flag, Fix | same patterns; inline occurrences flagged only |
| Hedging disclaimers about source availability | Flag | `hedging-disclaimer` |
| Phrasal templates and placeholders (`[Your Name]`, `2025-XX-XX`, example URLs) | Flag | `placeholder` (never auto-filled) |
| Prompt refusals | Flag | `chatbot-communication` ("I can't ...") |

## Markup irregularities

| Sign | Status | How |
| --- | --- | --- |
| Markdown in non-Markdown targets (`**`, `#`, `---`, code fences, `[x](url)`) | Flag | `markdown:*` |
| `contentReference[oaicite:N]`, `oai_citation`, `turn0search0`, `iturn0image0` (incl. private-use delimiters), Grok render cards | **Fix** | `artifact:*` |
| Non-existent categories and templates | N/A | wikitext |

## Citations

| Sign | Status | How |
| --- | --- | --- |
| Broken external links | Verify (`--online`) | `broken-links` (only http/https, no private hosts, no private redirects) |
| Invalid DOIs | Verify (`--online`) | `unresolvable-doi` (Crossref) |
| DOIs that lead to unrelated articles | Verify (`--online`) | `doi-title-mismatch` (word overlap heuristic; confirm by hand) |
| Invalid ISBNs | Verify (offline) | `invalid-isbn` (checksum) |
| Book citations without page numbers or URLs | Flag | `book-citation-no-page` |
| `utm_source=chatgpt.com` / `openai` / `copilot.com` in URLs | **Fix** | `artifact:utm_source` removes only that parameter |
| Unused named references, odd reference style | N/A | wikitext `<ref>` mechanics |
| Links to searches | Not covered | needs judgement |

## Edit summaries, comments, miscellaneous, tooling

| Item | Status |
| --- | --- |
| AI-style edit summaries, AfC submission statements, canned user pages, permissions gaming, pre-placed maintenance templates | N/A (Wikipedia workflow) |
| Abrupt cut-offs, outdated `access-date` | Not covered |
| Pronounced shift in writing style, ability to explain choices, age of text vs. ChatGPT launch | Human judgement; documented in the skill, not automated |
| Differences between LLMs and biases in content | Documented only; the era lists approximate it |
| AI detectors (GPTZero, Pangram) | Not bundled. The guide stresses they are never sole evidence; `wmguard` reports signs, not a "probability of AI" |
| Cleanup process (warnings, LLMPROD, noticeboard, presumptive removal, templates) | N/A. Wikipedia community process |
| "Signs of human writing" and "ineffective indicators" | Reflected in design: single weak signs never produce a verdict, and 'unambiguous' is reserved for artifacts |

## Additional patterns adapted from blader/humanizer

| Pattern | Sign |
| --- | --- |
| One-line closers, repeated closers, fragment rows | `staged-closer`, `repeated-closer`, `fragment-row` |
| Sayings that sound deep | `deep-saying` |
| Staged run-up ("Let's dive in", "Here's the thing") | `staged-runup` |
| Arguing with no one | `arguing-with-no-one` |
| Stacked qualifiers (weak) | `stacked-qualifiers` |
| Shallow -ing riders | `ing-riders` |
| Borrowed authority, prestige lists | `borrowed-authority` |
| Knowledge-limit disclaimers and guesses | `knowledge-limit` |
| Writing about the document instead of its subject | `document-narration` |
| Send-offs ("the future looks bright") | `send-off` |
| Repeated sentence openings | `repeated-openings` |
| Bold-label lists, arrow decoration, heading echo | `bold-label-list`, `arrow-decoration`, `heading-echo` |
| Wrong-reader replies | human judgement, described in the rewrite rules |

## Honest limits

- Detection signs are probabilistic. The guide cites studies showing humans detect AI text near chance; this tool inherits that limit.
- The catalog documents English Wikipedia text. Other languages and genres will behave differently.
- Fixing signs improves text quality; it does not make text undetectable and does not remove statistical (token-sampling) watermarks, which only a rewrite can weaken.
- Verifying that a source supports a claim, the guide's most reliable test, needs a human or a research agent with source access.
