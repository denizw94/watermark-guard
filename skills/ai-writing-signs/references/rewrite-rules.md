# Rewrite rules for probabilistic signs

Apply these by hand. Each rule names the sign (as `wmguard scan` reports it) and
the catalog section it comes from. Change a sentence only when the sign is real in
context, and never change the facts.

| Sign | Typical wording | Do this |
| --- | --- | --- |
| `copula-avoidance` | "serves as a", "stands as", "boasts a", "features a" | Use "is" / "has". `wmguard fix --style` does the simple cases. |
| `significance-puffery` | "stands as a testament to", "plays a vital role", "rich tapestry", "shaping the future" | Delete the claim or replace it with the concrete fact behind it (a number, a date, a named event). If there is no fact, there is no sentence. |
| `negative-parallelism` | "not just X, but also Y", "it's not about X, it's about Y" | State Y. Keep X only if the reader would otherwise assume it. |
| `vague-attribution` | "experts say", "critics argue", "industry reports", "widely regarded as" | Name the source and date, or drop the claim. Do not invent a source. |
| `vague-connection` | "ventured into", "began his career as", "is closely tied to" | Say what happened: "was a candidate", "was a clerk". |
| `outline-conclusion` | "In conclusion", "Despite these challenges ... continues to", "Future prospects" | Delete the summary paragraph unless the document needs one. End on the last real point. |
| `hedging-disclaimer` | "sources are limited", "may vary depending", "further research is needed" | Delete, or replace with the one specific uncertainty and where it comes from. |
| `ai-vocabulary` | delve, tapestry, pivotal, intricate, underscore, showcase, foster, leverage, ... | Replace with a plain, specific word. A word being overused does not make its synonyms suspect. Mind literal uses ("underscore" the character). |
| `promotional` | "nestled", "breathtaking", "vibrant community" | Neutral, checkable description. |
| `rule-of-three` | "A, B, and C" everywhere | Keep triads that are real lists; break up reflexive ones. |
| `title-case-headings` | "Early Life And Career" | Sentence case: "Early life and career". |
| `emoji-lead` | emoji at the start of headings | Remove them in prose and reference documents. |
| `em-dash-density` | many em dashes | Weak alone. Use commas or periods where the dash is only rhythm. |
| `curly-quotes` | typographic quotes | `--typography` if the target format wants straight quotes. |

## Guardrails

- Keep every fact, number, name, quotation, citation and required disclosure.
- Never add a detail, a source or a personal anecdote to make text sound less generic.
- Keep the author's real voice; do not imitate a named person.
- Leave code, commands, identifiers, paths and verbatim quotations unchanged.
- If a text had more than three independent signs, consider rewriting the section from the source material instead of patching it.
- Re-run `wmguard scan` afterwards. A lower count is a gauge, not proof of anything.
