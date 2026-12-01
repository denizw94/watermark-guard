"""Stdlib unittest suite: python3 -m unittest discover -s tests -v"""
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)

import ai_signs  # noqa: E402
import wmguard  # noqa: E402

PUA_OPEN, PUA_CLOSE = chr(0xE200), chr(0xE201)
ZWSP, WJ = chr(0x200B), chr(0x2060)


class Artifacts(unittest.TestCase):
    def test_oaicite_removed(self):
        out, n = ai_signs.strip_artifacts("Fact.:contentReference[oaicite:3]{index=3} More.")
        self.assertNotIn("oaicite", out)
        self.assertEqual(n, 1)

    def test_turn_tokens_removed(self):
        txt = "Official site." + PUA_OPEN + "citeturn0search1" + PUA_CLOSE + " Done."
        out, n = ai_signs.strip_artifacts(txt)
        self.assertNotIn("turn0", out)
        self.assertGreaterEqual(n, 1)

    def test_utm_source_only_ai_values(self):
        out, n = ai_signs.strip_artifacts("a https://x.org/p?utm_source=chatgpt.com&id=7 b https://y.org/?utm_source=newsletter")
        self.assertIn("id=7", out)
        self.assertNotIn("chatgpt", out)
        self.assertIn("utm_source=newsletter", out)
        self.assertEqual(n, 1)


class Chatbot(unittest.TestCase):
    def test_standalone_lines_flagged_and_removed(self):
        txt = "Certainly! Here is a draft:\nReal content.\nI hope this helps!\n"
        out, n = ai_signs.strip_chatbot_lines(txt)
        self.assertEqual(out.strip(), "Real content.")
        self.assertEqual(n, 2)

    def test_prose_is_not_deleted(self):
        txt = "The committee said it would let me know if anything changed, and then it did."
        out, n = ai_signs.strip_chatbot_lines(txt)
        self.assertEqual(out, txt)
        self.assertEqual(n, 0)

    def test_hook_path_keeps_lines(self):
        out, stats = wmguard.safe_clean("Let me know if you have questions.\nBody.\n", keep_chatbot_lines=True)
        self.assertIn("Let me know", out)
        self.assertEqual(stats["chatbot_lines_removed"], 0)


class Scan(unittest.TestCase):
    def test_clean_prose_has_no_findings(self):
        rep = ai_signs.scan("The bridge opened in 1932. It carries four lanes of traffic and a footpath.")
        self.assertEqual(rep.findings, [])

    def test_vocabulary_and_phrases(self):
        txt = ("The city serves as a vibrant hub and stands as a testament to its rich tapestry. "
               "Additionally, it plays a pivotal role in the landscape. Experts say it is not just a port, but also a gateway.")
        names = {f.sign for f in ai_signs.scan(txt).findings}
        for want in ("ai-vocabulary", "copula-avoidance", "significance-puffery", "vague-attribution", "negative-parallelism"):
            self.assertIn(want, names)

    def test_markdown_only_flagged_outside_markdown(self):
        txt = "## Heading\n**bold** text"
        self.assertTrue(any(f.sign.startswith("markdown:") for f in ai_signs.scan(txt, is_markdown=False).findings))
        self.assertFalse(any(f.sign.startswith("markdown:") for f in ai_signs.scan(txt, is_markdown=True).findings))

    def test_placeholders(self):
        self.assertTrue(any(f.sign == "placeholder" for f in ai_signs.scan("Contact [Your Email Address] on 2025-XX-XX.").findings))

    def test_isbn_checksum(self):
        self.assertTrue(ai_signs.isbn_valid("978-0-306-40615-7"))
        self.assertFalse(ai_signs.isbn_valid("978-0-306-40615-8"))
        self.assertTrue(ai_signs.isbn_valid("0-306-40615-2"))
        names = {f.sign for f in ai_signs.scan("See ISBN 978-0-306-40615-8, p. 4.").findings}
        self.assertIn("invalid-isbn", names)

    def test_single_weak_sign_is_not_a_verdict(self):
        rep = ai_signs.scan("Experts say the river is long, and the town sits on it.")
        self.assertNotIn("unambiguous", rep.verdict)


class Fixers(unittest.TestCase):
    def test_style_fix(self):
        self.assertEqual(ai_signs.fix_style("The tower serves as a landmark."), "The tower is a landmark.")
        self.assertEqual(ai_signs.fix_style("It boasts a pool."), "It has a pool.")

    def test_typography_and_dashes(self):
        self.assertEqual(ai_signs.fix_typography(chr(0x201C) + "hi" + chr(0x201D) + chr(0x2019)), '"hi"\'')
        self.assertEqual(ai_signs.fix_dashes("a" + chr(0x2014) + "b"), "a - b")

    def test_layer_a_through_safe_clean(self):
        out, stats = wmguard.safe_clean("Hel" + ZWSP + "lo" + WJ + " world")
        self.assertEqual(out, "Hello world")
        self.assertEqual(stats["removed_count"], 2)

    def test_bom_kept(self):
        out, _ = wmguard.safe_clean(wmguard.BOM + "x" + ZWSP)
        self.assertEqual(out, wmguard.BOM + "x")


class HumanizerDerived(unittest.TestCase):
    def names(self, txt):
        return {f.sign for f in ai_signs.scan(txt, is_markdown=True).findings}

    def test_staging_patterns(self):
        n = self.names("Let's dive in. At its core, the real question is trust, and I'm not saying otherwise.")
        for want in ("staged-runup", "deep-saying", "arguing-with-no-one"):
            self.assertIn(want, n)

    def test_structure_patterns(self):
        n = self.names("She noted the door. She noted the lock. She filed both away.\n\nThat is the real win.\n\nThat is the real win.\n")
        self.assertIn("repeated-openings", n)
        self.assertIn("repeated-closer", n)

    def test_bold_label_list(self):
        self.assertIn("bold-label-list", self.names("- **Speed:** quick\n- **Safety:** strong\n- **Cost:** low\n"))

    def test_riders_and_authority(self):
        n = self.names("The tower opened in 1901, highlighting its reach. Her work was cited in The Times, BBC, Reuters, and Le Monde.")
        self.assertIn("ing-riders", n)
        self.assertIn("borrowed-authority", n)

    def test_plain_text_stays_quiet(self):
        self.assertEqual(self.names("The bridge opened in 1932. It has four lanes. Engineers at the firm designed it."), set())


class Cli(unittest.TestCase):
    def run_cli(self, *args, stdin=""):
        return subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "wmguard.py"), *args],
                              input=stdin, capture_output=True, text=True)

    def test_scan_exit_codes(self):
        self.assertEqual(self.run_cli("scan", "-", stdin="Plain and ordinary sentence here.").returncode, 0)
        self.assertEqual(self.run_cli("scan", "-", stdin="Fine." + ZWSP + " Text").returncode, 1)

    def test_clean_roundtrip(self):
        r = self.run_cli("clean", "-", stdin="a" + ZWSP + "b")
        self.assertEqual(r.stdout, "ab")


if __name__ == "__main__":
    unittest.main()
