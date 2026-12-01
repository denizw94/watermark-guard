# Notice and attribution

watermark-guard is MIT licensed (see LICENSE).

It incorporates, with modifications:

- **watermarks-remover** v0.7.0, Copyright (c) 2026 Guillaume Meyer and contributors, MIT.
  https://github.com/guillaumemeyer/watermarks-remover
  Source of the cleaners in `scripts/` (everything except `wmguard.py` and `ai_signs.py`),
  the `remove-ai-marks` and `clean-user-facing-text` skills and their references.
- **claude-watermark-remover** v0.6.0, MIT, a fork of the project above.
  https://github.com/haidrrrry/claude-watermark-remover
  Source of the local-first skill layout (no service required) and the wider list of
  AI tool names for generator metadata.

- **humanizer** v3.1.0 by Siqi Chen (blader), MIT. https://github.com/blader/humanizer
  Its pattern taxonomy (staging, rhythm, inflation, formatting, leftovers, wrong reader), its working
  process and its "when not to act" guidance informed the additional detectors in `scripts/ai_signs.py`
  and `skills/ai-writing-signs/references/rewrite-rules.md`. Patterns and rules were re-implemented and
  re-worded; its example texts were not copied.

`scripts/ai_signs.py` implements detection rules based on the catalog at
https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing and the guide at
https://en.wikipedia.org/wiki/Wikipedia:WikiProject_AI_Cleanup/Guide_and_resources
(text under CC BY-SA 4.0). Only facts, short word lists and pattern ideas were used; no text
was copied. Authors of those pages are the Wikipedia editors of the WikiProject AI Cleanup.
The pages change over time; check them for newer signs.

Not affiliated with Wikipedia, the Wikimedia Foundation, or any AI vendor named in the code.
