# Contributing

- Python 3.10+, standard library only for `scripts/wmguard.py` and `scripts/ai_signs.py`.
- Run `python3 -m unittest discover -s tests -v` before a pull request. Add a test for every new rule.
- New detection rules: cite the catalog section in the rule's data (`PHRASE_SIGNS` has a field for it) and
  decide the class honestly: `unambiguous` only for artifacts that no human writes by accident;
  everything stylistic is `probabilistic`.
- Rules that rewrite text must be opt-in and meaning-preserving, and must never touch code blocks.
- Do not add anything that sends text to a network service without an explicit flag.
- Keep invisible characters out of source files; write them as escapes or build them with `chr()`.
- Reports of what works in Codex, Gemini CLI, Antigravity, Cowork and other agents are very welcome:
  open an issue with the tool, version and what you ran.
