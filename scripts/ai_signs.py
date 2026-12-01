#!/usr/bin/env python3
"""Detect and fix the "signs of AI writing" catalogued by WikiProject AI Cleanup.

Source catalog: https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing
(guide: https://en.wikipedia.org/wiki/Wikipedia:WikiProject_AI_Cleanup/Guide_and_resources).
Standard library only.

Findings carry one of three classes, mirroring the guide's own distinction:

  unambiguous   chatbot artifacts, leftover chatbot talk, unfilled placeholders.
                Safe to fix mechanically (artifacts, utm_source) or to remove.
  probabilistic style and vocabulary signs. A single hit proves nothing; the
                guide stresses that co-occurrence is what matters, so these are
                scored together and never auto-rewritten.
  verifiable    citations that can be checked (ISBN checksum offline, DOI/links
                online, only with --online).

Nothing here proves how a text was produced, and nothing here claims a text
becomes undetectable. Detection signs go stale as models change; the word lists
below are dated on purpose.
"""

from __future__ import annotations

import ipaddress
import json
import re
import socket
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Iterable

# --------------------------------------------------------------------------
# Catalogs (data, not logic: extend freely)
# --------------------------------------------------------------------------

PUA = "\ue000-\uf8ff"  # private-use range, written as an escape on purpose

# Chatbot artifacts left in pasted output. Unambiguous. Auto-fixable.
ARTIFACT_PATTERNS: dict[str, re.Pattern[str]] = {
    "oaicite": re.compile(r":?contentReference\[oaicite:\d+\](?:\{index\s*=\s*\d+\})?"),
    "oai_citation": re.compile(r"\s?\[?oai_citation:\d+[‡:][^\]\n]*\]?(?:\([^)\n]*\))?"),
    "turn_tokens": re.compile(
        rf"[{PUA}]*(?:cite|i|navlist|entity|filecite)?(?:turn\d+[a-z]+\d+[{PUA}]*)+"
    ),
    "grok_card": re.compile(r"<grok:render[^>]*>.*?</grok:render>", re.S),
}

AI_UTM_VALUES = {"chatgpt.com", "openai", "copilot.com", "perplexity.ai", "gemini.google.com"}
URL_RE = re.compile(r"https?://[^\s<>\"'\])}]+", re.I)

# Leftover chatbot correspondence ("Collaborative communication").
# Unambiguous when a whole line consists of it.
CHATBOT_LINE_RE = re.compile(
    r"^\s*(?:"
    r"(?:of course|certainly|sure|absolutely)[!,.]?(?:\s+here(?:'s| is| are)[^\n]{0,120})?"
    r"|you(?:'|’)re (?:absolutely )?right[!.]?"
    r"|i hope this (?:helps|message finds you well)[^\n]{0,80}"
    r"|(?:would you like|do you want)(?: me)? to[^\n]{0,140}\?"
    r"|is there anything else[^\n]{0,80}\??"
    r"|let me know if[^\n]{0,140}"
    r"|feel free to (?:ask|reach out)[^\n]{0,100}"
    r"|here(?:'s| is) (?:a|an|the|your)[^\n]{0,100}(?:article|draft|version|template|summary|breakdown)[^\n]{0,60}:?"
    r"|as an ai(?: language model)?[^\n]{0,160}"
    r"|i (?:cannot|can't|can’t) (?:browse|access the internet|verify)[^\n]{0,140}"
    r"|as of my (?:last|latest) (?:knowledge|training)[^\n]{0,140}"
    r")\s*$",
    re.I,
)
CHATBOT_INLINE_RE = re.compile(
    r"\b(?:i hope this helps|as an ai language model|as of my last (?:knowledge|training) (?:update|cutoff)|"
    r"a wikipedia-style article|(?:check|verify|confirm)[^.\n]{0,60}before (?:publishing|publication|submitting))\b",
    re.I,
)

PLACEHOLDER_RE = re.compile(
    r"\[(?:your|insert|describe|enter|add|brief|name|date|company|article title|url|link|email|"
    r"month|day|year|city|phone|address)[^\]\n]{0,100}\]"
    r"|\{\{\s*(?:insert|placeholder|your)[^}\n]{0,60}\}\}"
    r"|\b(?:19|20)\d\d-(?:XX|MM|00)-(?:XX|DD|00)\b"
    r"|\b(?:XX|MM)/(?:XX|DD)/(?:YYYY|20XX)\b"
    r"|https?://(?:www\.)?(?:example\.(?:com|org|net)|yourwebsite\.\w+|your-?domain\.\w+)\S*"
    r"|\blorem ipsum\b",
    re.I,
)

# Markdown where it does not belong (flagged only for non-Markdown formats).
MARKDOWN_RES: dict[str, re.Pattern[str]] = {
    "bold-asterisks": re.compile(r"(?<!\*)\*\*[^*\n]{1,80}\*\*(?!\*)"),
    "hash-headings": re.compile(r"^#{1,6} +\S", re.M),
    "rule-dividers": re.compile(r"^-{3,}\s*$", re.M),
    "code-fence": re.compile(r"^```", re.M),
    "md-links": re.compile(r"\[[^\]\n]+\]\(https?://[^)\s]+\)"),
}
MARKDOWN_EXTS = {".md", ".markdown", ".mdx", ".rmd", ".qmd"}

# "AI vocabulary". Dated: the guide notes lists shift per model generation and
# that many 2023-era words have faded. Strong = distinctive; weak = ordinary
# words that only matter in bulk.
VOCAB_STRONG = (
    "delve", "delves", "delving", "tapestry", "testament", "pivotal", "intricate", "intricacies",
    "interplay", "meticulous", "meticulously", "multifaceted", "bolstered", "garner", "garnered",
    "showcase", "showcasing", "showcases", "underscore", "underscores", "underscoring", "underscored",
    "fostering", "foster", "fosters", "vibrant", "enduring", "boasts", "emphasizing", "emphasising",
    "deep dive", "align with", "aligns with", "leverage", "leveraging", "dependable", "echoed",
    "prioritize", "prioritizing", "universally", "steady", "quietly",
)
VOCAB_WEAK = (
    "crucial", "robust", "valuable", "enhance", "enhancing", "highlight", "highlights",
    "highlighting", "landscape", "key", "challenge", "practical", "clearer", "matters",
)
VOCAB_ERAS = {
    "2023-mid-2024 (GPT-4)": ("additionally", "boasts", "bolstered", "crucial", "delve", "emphasizing",
                              "enduring", "garner", "intricate", "interplay", "landscape", "meticulously",
                              "pivotal", "underscore", "tapestry", "testament", "valuable", "vibrant"),
    "mid-2024-mid-2025 (GPT-4o)": ("align with", "bolstered", "crucial", "emphasizing", "enhance", "enduring",
                                   "fostering", "highlighting", "pivotal", "showcasing", "underscore", "vibrant"),
    "mid-2025-mid-2026 (GPT-5)": ("emphasizing", "enhance", "highlighting", "showcasing"),
    "mid-2026+ (GPT-6)": ("challenge", "clearer", "dependable", "echoed", "foster", "leverage", "matters",
                          "multifaceted", "practical", "prioritize", "quietly", "steady", "universally"),
}

PHRASE_SIGNS: dict[str, tuple[str, re.Pattern[str]]] = {
    # name -> (guide section, pattern)
    "copula-avoidance": ("Avoidance of basic copulatives", re.compile(
        r"\b(?:serves|stands|functions|operates|acts) as (?:a|an|the)\b|\b(?:boasts|features|maintains|offers) (?:a|an)\b"
        r"|\b(?:represents|marks) (?:a|an) (?:significant|pivotal|key|important|major)\b", re.I)),
    "negative-parallelism": ("Negative parallelisms", re.compile(
        r"\bnot (?:just|only|merely|simply) [^.;\n]{1,80}?,? but (?:also )?\b"
        r"|\bit(?:'s| is|’s) not (?:about )?[^.;\n]{1,60}[,;—–-]+ ?it(?:'s| is|’s) (?:about )?\b"
        r"|\bno [^.,;\n]{1,30}, no [^.,;\n]{1,30}, just\b", re.I)),
    "significance-puffery": ("Undue emphasis on significance, legacy, and broader trends", re.compile(
        r"\b(?:stands? as|serves as|is|remains) a testament to\b|\bplays? an? (?:vital|crucial|pivotal|significant|key|important) role\b"
        r"|\bleaves? an? (?:indelible|lasting|enduring) (?:mark|impact|legacy)\b|\brich (?:cultural )?(?:tapestry|heritage)\b"
        r"|\bin today(?:'s|’s) (?:fast-paced|digital|ever-changing)\b|\bit(?:'s| is|’s) (?:important|worth) (?:to note|noting)\b"
        r"|\b(?:shaping|shaped) the (?:future|landscape)\b|\bbroader (?:trends|landscape|context)\b"
        r"|\bcontribut(?:es|ing) to (?:the|a) (?:broader|wider|larger)\b|\bhas (?:also )?(?:shaped|influenced) discussions\b", re.I)),
    "vague-attribution": ("Vague attributions and overgeneralization of opinions", re.compile(
        r"\b(?:experts|critics|observers|analysts|scholars|historians|commentators) (?:say|argue|believe|note|suggest|have noted)\b"
        r"|\b(?:some|many) (?:argue|believe|say|critics)\b|\bindustry reports\b|\bhas been described as\b"
        r"|\bis widely (?:regarded|considered|seen) as\b|\bstudies (?:show|suggest|indicate)\b", re.I)),
    "vague-connection": ("Vague expression of connection or association", re.compile(
        r"\bventured into\b|\bbegan (?:his|her|their|its) (?:career|journey) as\b|\bmade (?:his|her|their) (?:mark|debut) in\b"
        r"|\bis (?:closely )?(?:tied|linked|connected) to\b|\bhas (?:deep )?roots in\b", re.I)),
    "outline-conclusion": ("Outline-like conclusions about challenges and future prospects", re.compile(
        r"(?m)^\s*(?:in (?:conclusion|summary)|overall|ultimately|to summari[sz]e)\b[,:]?"
        r"|\bdespite (?:these|its|the) (?:challenges|setbacks|limitations)\b[^.\n]{0,80}\b(?:continues?|remains?|looks?|appears?)\b"
        r"|\bfuture (?:prospects|outlook)\b|\bchallenges and (?:opportunities|legacy)\b", re.I)),
    "hedging-disclaimer": ("Hedging disclaimers about source availability", re.compile(
        r"\bnot (?:widely|extensively|well) (?:documented|covered|reported)\b|\bspecific details? (?:are|is) (?:limited|scarce|not available)\b"
        r"|\bmay vary (?:depending|based)\b|\bfurther research is needed\b|\bsources? (?:are|is) (?:limited|scarce)\b"
        r"|\bI (?:could not|couldn't|was unable to) (?:find|verify|locate)\b", re.I)),
    "sentence-initial-additionally": ("AI vocabulary: Additionally", re.compile(
        r"(?:^|(?<=[.!?] ))Additionally,", re.M)),
    "promotional": ("Promotional language", re.compile(
        r"\b(?:nestled|boasts a|rich history|must-see|breathtaking|stunning|vibrant (?:community|city|culture)|commitment to excellence)\b", re.I)),
}


# --- Additional patterns, adapted from the MIT-licensed blader/humanizer skill (v3.1.0).
# Same upstream catalog, finer-grained: staging, borrowed authority, document narration.
Q = "(?:'|’)"
PHRASE_SIGNS.update({
    "staged-closer": ("One-line closers and dramatic fragments", re.compile(
        r"(?mi)^\s*(?:that" + Q + r"?s the real (?:win|point|story)|that is the real (?:win|point)|read that again|let that sink in"
        r"|that distinction matters|and that matters)\W*$|\bevery\. single\. \w+")),
    "deep-saying": ("Sayings that sound deep", re.compile(
        r"\b(?:the real question is|at its core|what really matters|the deeper issue|the heart of the matter|at the end of the day)\b"
        r"|\bis the (?:language|currency|architecture) of\b|\bnot a tool but a mirror\b", re.I)),
    "staged-runup": ("Staged run-up before the point", re.compile(
        r"\b(?:let" + Q + r"s (?:dive in|dive into|explore|break this down|unpack)|here" + Q + r"s what you need to know|without further ado"
        r"|here" + Q + r"s the thing|the thing is,|let" + Q + r"s be honest|real talk)\b|^\s*honestly\?", re.I | re.M)),
    "arguing-with-no-one": ("Arguing with no one", re.compile(
        r"\b(?:i" + Q + r"?m not saying|i am not saying|to be clear,|don" + Q + r"t get me wrong|this is not to say|a tempting approach (?:would|is)"
        r"|one might be tempted to|an obvious approach would be)\b|\bthis isn" + Q + r"t (?:mainly |really )?about\b", re.I)),
    "stacked-qualifiers": ("Stacked qualifiers (weak alone)", re.compile(
        r"\b(?:could potentially|might arguably|may potentially|it(?:" + Q + r"s| is) also possible that|in some cases it may)\b", re.I)),
    "ing-riders": ("Shallow -ing riders", re.compile(
        r",\s+(?:highlighting|underscoring|emphasi[sz]ing|ensuring|reflecting|symboli[sz]ing|contributing to|cultivating|fostering"
        r"|encompassing|showcasing)\b", re.I)),
    "borrowed-authority": ("Borrowed authority and prestige lists", re.compile(
        r"\b(?:cited|featured|profiled|quoted) (?:in|by) (?:[A-Z][\w&.' -]+, ){2,}|\bactive social media presence\b"
        r"|\bover \d[\d,]* (?:followers|subscribers)\b")),
    "knowledge-limit": ("Knowledge-limit disclaimers and guesses", re.compile(
        r"\b(?:maintains a low profile|keeps (?:her|his|their) personal (?:life|details) private|based on (?:the )?available information"
        r"|not publicly available|it is believed that|(?:he|she|they) likely (?:grew|studied|began|attended))\b", re.I)),
    "document-narration": ("Writing about the document instead of its subject", re.compile(
        r"\b(?:this (?:section|document|article|page) (?:is organi[sz]ed|provides|outlines|explores|covers)"
        r"|the (?:table|figure|list|chart) below (?:compares|shows|lists|summari[sz]es)|(?:was|were) (?:generated|compiled|drawn) from"
        r"|was added to replace)\b", re.I)),
    "send-off": ("Inflated significance: send-offs", re.compile(
        r"\b(?:the future looks bright|exciting times (?:lie |are )?ahead|a step in the right direction|setting the stage for"
        r"|evolving landscape|journey toward excellence)\b", re.I)),
})
PHRASE_SIGNS["vague-connection"] = ("Vague expression of connection or association", re.compile(
    PHRASE_SIGNS["vague-connection"][1].pattern + r"|\bassociated with\b|\bin (?:connection|association) with\b", re.I))
PHRASE_SIGNS["promotional"] = ("Promotional / sales language", re.compile(
    r"\b(?:nestled|boasts a|rich history|rich (?:cultural )?heritage|must-visit|must-see|breathtaking|stunning|natural beauty"
    r"|diverse array|renowned|groundbreaking|in the heart of|vibrant (?:community|city|culture)|commitment to excellence)\b", re.I))
VOCAB_WEAK = VOCAB_WEAK + ("actually", "deep dive")

SENT_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'])")
BOLD_LABEL_RE = re.compile(r"(?m)^\s*(?:[-*]|\d+\.)\s+\*\*[^*\n]{1,60}\*\*:?")

CURLY_RE = re.compile("[‘’“”]")
EMDASH_RE = re.compile("—")
EMOJI_LINE_RE = re.compile(
    "^(?:[#*\\-\\s]*)[\U0001F300-\U0001FAFF☀-➿⭐✅❌]", re.M
)
SMALL_WORDS = {"a", "an", "the", "and", "or", "of", "in", "on", "for", "to", "with", "at", "by", "from", "as", "vs", "but", "nor"}

ISBN_RE = re.compile(r"\b(?:ISBN(?:-1[03])?:?\s*)?((?:97[89][-\s]?)?\d(?:[-\s]?\d){8}[-\s]?[\dXx])\b")
DOI_RE = re.compile(r"\b(10\.\d{4,9}/[^\s\"<>]+?)(?=[.,;:)\]]*(?:\s|$))")

PAGE_HINT_RE = re.compile(r"\b(?:pp?\.|pages?|S\.)\s*\d|:\s*\d+(?:[-–]\d+)?\b|#page=|&pg=|/page/\d", re.I)


# --------------------------------------------------------------------------
# Data classes
# --------------------------------------------------------------------------

@dataclass
class Finding:
    sign: str
    cls: str  # unambiguous | probabilistic | verifiable
    detail: str
    line: int = 0
    count: int = 1
    fixable: bool = False
    section: str = ""

    def to_dict(self) -> dict:
        return {"sign": self.sign, "class": self.cls, "detail": self.detail, "line": self.line,
                "count": self.count, "fixable": self.fixable, "guide_section": self.section}


@dataclass
class Report:
    words: int
    findings: list[Finding] = field(default_factory=list)
    vocab: dict = field(default_factory=dict)
    verdict: str = "no signs"

    def to_dict(self) -> dict:
        return {"words": self.words, "verdict": self.verdict, "vocab": self.vocab,
                "findings": [f.to_dict() for f in self.findings]}


def _line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def _words(text: str) -> list[str]:
    return re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ'’-]+", text)


# --------------------------------------------------------------------------
# Verifiable: ISBN checksums, DOI syntax (offline)
# --------------------------------------------------------------------------

def isbn_valid(raw: str) -> bool:
    digits = re.sub(r"[-\s]", "", raw).upper()
    if len(digits) == 10 and re.fullmatch(r"\d{9}[\dX]", digits):
        total = sum((10 - i) * (10 if c == "X" else int(c)) for i, c in enumerate(digits))
        return total % 11 == 0
    if len(digits) == 13 and digits.isdigit():
        total = sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(digits))
        return total % 10 == 0
    return False


# --------------------------------------------------------------------------
# Scan
# --------------------------------------------------------------------------

def scan(text: str, *, is_markdown: bool = False, online: bool = False) -> Report:
    words = _words(text)
    n_words = max(len(words), 1)
    rep = Report(words=len(words))
    add = rep.findings.append

    # --- unambiguous: artifacts ---
    for name, rx in ARTIFACT_PATTERNS.items():
        ms = list(rx.finditer(text))
        if ms:
            add(Finding(f"artifact:{name}", "unambiguous", f"chatbot citation/markup artifact ({name})",
                        _line_of(text, ms[0].start()), len(ms), True, "Internal formatting and reference markup bugs"))
    utm = [m for m in URL_RE.finditer(text) if _ai_utm(m.group(0))]
    if utm:
        add(Finding("artifact:utm_source", "unambiguous", "URL carries an AI-assistant utm_source parameter",
                    _line_of(text, utm[0].start()), len(utm), True, "utm_source="))

    # --- unambiguous: chatbot talk and placeholders ---
    chat_lines = [i for i, ln in enumerate(text.split("\n"), 1) if CHATBOT_LINE_RE.match(ln)]
    if chat_lines:
        add(Finding("chatbot-communication", "unambiguous", "line is chatbot correspondence, not content",
                    chat_lines[0], len(chat_lines), True, "Collaborative communication"))
    inline = [m for m in CHATBOT_INLINE_RE.finditer(text) if _line_of(text, m.start()) not in chat_lines]
    if inline:
        add(Finding("chatbot-communication-inline", "unambiguous", f"chatbot phrase inside prose: {inline[0].group(0)!r}",
                    _line_of(text, inline[0].start()), len(inline), False, "Collaborative communication"))
    ph = list(PLACEHOLDER_RE.finditer(text))
    if ph:
        add(Finding("placeholder", "unambiguous", f"unfilled placeholder: {ph[0].group(0)[:60]!r}",
                    _line_of(text, ph[0].start()), len(ph), False, "Phrasal templates and placeholder text"))

    # --- markup irregularities (only outside Markdown) ---
    if not is_markdown:
        for name, rx in MARKDOWN_RES.items():
            ms = list(rx.finditer(text))
            if ms:
                strong = name in ("code-fence", "hash-headings")
                add(Finding(f"markdown:{name}", "unambiguous" if strong else "probabilistic",
                            f"Markdown syntax in non-Markdown text ({name})",
                            _line_of(text, ms[0].start()), len(ms), False, "Markup irregularities"))

    # --- probabilistic: vocabulary ---
    low = text.lower()
    strong_hits = _count_terms(low, VOCAB_STRONG)
    weak_hits = _count_terms(low, VOCAB_WEAK)
    s_total, w_total = sum(strong_hits.values()), sum(weak_hits.values())
    per1k = round((s_total + 0.35 * w_total) * 1000 / n_words, 2)
    eras = {era: sum(1 for t in terms if re.search(rf"\b{re.escape(t)}\b", low)) for era, terms in VOCAB_ERAS.items()}
    rep.vocab = {"strong": strong_hits, "weak": weak_hits, "weighted_per_1000_words": per1k, "era_term_matches": eras}
    if s_total >= 3 or (n_words >= 80 and per1k >= 6):
        add(Finding("ai-vocabulary", "probabilistic",
                    f"{s_total} distinctive and {w_total} common 'AI vocabulary' words ({per1k}/1000 words)",
                    0, s_total + w_total, False, "High density of AI vocabulary words"))

    # --- probabilistic: phrases ---
    for name, (section, rx) in PHRASE_SIGNS.items():
        ms = list(rx.finditer(text))
        if ms:
            add(Finding(name, "probabilistic", f"e.g. {ms[0].group(0).strip()[:70]!r}",
                        _line_of(text, ms[0].start()), len(ms), name in SAFE_STYLE_FIXES, section))

    # --- style ---
    curly = len(CURLY_RE.findall(text))
    if curly >= 4:
        add(Finding("curly-quotes", "probabilistic", f"{curly} curly quotes/apostrophes", 0, curly, True,
                    "Style: curly quotation marks"))
    dashes = len(EMDASH_RE.findall(text))
    if dashes and dashes * 1000 / n_words >= 6:
        add(Finding("em-dash-density", "probabilistic",
                    f"{dashes} em dashes ({round(dashes * 1000 / n_words, 1)}/1000 words); weak alone, the guide marks it outdated for 2026 models",
                    0, dashes, True, "Overuse of em dashes (historical)"))
    emoji = list(EMOJI_LINE_RE.finditer(text))
    if len(emoji) >= 2:
        add(Finding("emoji-lead", "probabilistic", "emoji at the start of headings/list items",
                    _line_of(text, emoji[0].start()), len(emoji), False, "Style: emoji"))
    title_case = [ln for ln in text.split("\n") if _is_title_case_heading(ln)]
    if len(title_case) >= 2:
        add(Finding("title-case-headings", "probabilistic", f"{len(title_case)} headings in Title Case",
                    0, len(title_case), False, "Style: title case in headings"))
    rot = len(re.findall(r"\b[\w-]+, [\w-]+,? and [\w-]+\b", text))
    if rot >= 4 and rot * 1000 / n_words >= 8:
        add(Finding("rule-of-three", "probabilistic", f"{rot} 'A, B, and C' triads", 0, rot, False, "Rule of three"))


    # --- structural patterns (adapted from blader/humanizer) ---
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    sents = [x for p in paras if not p.lstrip().startswith(("#", "-", "*", "|", ">", "`")) for x in SENT_SPLIT_RE.split(p)]
    run, best, prev = 1, 1, None
    for x in sents:
        w = (re.match(r"[A-Za-z']+", x) or [None])[0]
        run = run + 1 if w and prev and w.lower() == prev.lower() else 1
        best = max(best, run)
        prev = w
    if best >= 3:
        add(Finding("repeated-openings", "probabilistic", f"{best} consecutive sentences start with the same word",
                    0, best, False, "Repeated sentence openings"))
    short_run = 0
    frag_max = 0
    for x in sents:
        short_run = short_run + 1 if len(x.split()) <= 4 else 0
        frag_max = max(frag_max, short_run)
    if frag_max >= 3:
        add(Finding("fragment-row", "probabilistic", f"{frag_max} very short fragments in a row", 0, frag_max, False,
                    "One-line closers and dramatic fragments"))
    shorts = [p for p in paras if len(p.split()) <= 8 and not p.startswith(("#", "-", "*", "|"))]
    dup = {p for p in shorts if shorts.count(p) >= 2}
    if dup:
        add(Finding("repeated-closer", "probabilistic", f"same short paragraph repeated: {sorted(dup)[0][:50]!r}",
                    0, len(dup), False, "One-line closers and dramatic fragments"))
    bl = BOLD_LABEL_RE.findall(text)
    if len(bl) >= 3:
        add(Finding("bold-label-list", "probabilistic", f"{len(bl)} list items with a bold label", 0, len(bl), False,
                    "Bold as decoration"))
    arrows = text.count(chr(0x2192))
    if arrows >= 3:
        add(Finding("arrow-decoration", "probabilistic", f"{arrows} arrows used as decoration", 0, arrows, False,
                    "Decorative headings"))
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        if re.match(r"^#{1,6} +\S", ln) or re.match(r"^={2,} *\S", ln):
            h = {w.lower() for w in re.findall(r"[A-Za-z]{3,}", ln)}
            nxt = next((l for l in lines[i + 1:] if l.strip()), "")
            nw = {w.lower() for w in re.findall(r"[A-Za-z]{3,}", nxt)}
            if h and nxt and not nxt.startswith(("#", "=", "-", "*")) and len(nxt.split()) <= 6 and len(h & nw) / len(h) >= 0.5:
                add(Finding("heading-echo", "probabilistic", f"heading {ln.strip()[:40]!r} is restated by the next line",
                            i + 1, 1, False, "A heading repeated in the first sentence"))
                break

    # --- verifiable ---
    for m in ISBN_RE.finditer(text):
        raw = m.group(1)
        if not isbn_valid(raw):
            add(Finding("invalid-isbn", "verifiable", f"ISBN {raw.strip()} fails its checksum (possibly hallucinated)",
                        _line_of(text, m.start()), 1, False, "Invalid DOI and ISBNs"))
    for ln_no, ln in enumerate(text.split("\n"), 1):
        if ISBN_RE.search(ln) and not PAGE_HINT_RE.search(ln) and len(ln) > 40:
            add(Finding("book-citation-no-page", "verifiable", "book citation with ISBN but no page number or URL",
                        ln_no, 1, False, "Book citations without page numbers or URLs"))
    if online:
        for f in verify_online(text):
            add(f)

    _verdict(rep)
    return rep


def _is_title_case_heading(line: str) -> bool:
    s = line.strip().lstrip("#= ").rstrip("= ").strip()
    if not (line.lstrip().startswith(("#", "=")) and 3 <= len(s.split()) <= 10):
        return False
    ws = [w for w in s.split() if w.lower() not in SMALL_WORDS]
    return len(ws) >= 3 and all(w[:1].isupper() for w in ws)


def _count_terms(low: str, terms: Iterable[str]) -> dict[str, int]:
    out: dict[str, int] = {}
    for t in terms:
        c = len(re.findall(rf"\b{re.escape(t)}\b", low))
        if c:
            out[t] = c
    return out


def _ai_utm(url: str) -> bool:
    try:
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
    except ValueError:
        return False
    return any(v.lower() in AI_UTM_VALUES for v in q.get("utm_source", []))


def _verdict(rep: Report) -> None:
    un = [f for f in rep.findings if f.cls == "unambiguous"]
    pr = [f for f in rep.findings if f.cls == "probabilistic"]
    ve = [f for f in rep.findings if f.cls == "verifiable"]
    if un:
        rep.verdict = "unambiguous AI/chatbot artifacts present"
    elif len(pr) >= 3:
        rep.verdict = f"{len(pr)} independent style signs co-occur (probabilistic, not proof)"
    elif pr or ve:
        rep.verdict = "weak or isolated signs (do not conclude anything from these alone)"


# --------------------------------------------------------------------------
# Fix
# --------------------------------------------------------------------------

SAFE_STYLE_FIXES = {"copula-avoidance", "sentence-initial-additionally"}
COPULA_MAP = [
    (re.compile(r"\b(serves|stands|functions|operates) as (a|an|the)\b", re.I), None),
]


def strip_artifacts(text: str) -> tuple[str, int]:
    n = 0
    for rx in ARTIFACT_PATTERNS.values():
        text, k = rx.subn("", text)
        n += k

    def fix_url(m: re.Match[str]) -> str:
        nonlocal n
        url = m.group(0)
        if not _ai_utm(url):
            return url
        parts = urllib.parse.urlsplit(url)
        kept = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
                if not (k == "utm_source" and v.lower() in AI_UTM_VALUES)]
        n += 1
        return urllib.parse.urlunsplit(parts._replace(query=urllib.parse.urlencode(kept)))

    text = URL_RE.sub(fix_url, text)
    text = re.sub(r"[ \t]+([.,;:!?])", r"\1", text) if n else text
    return text, n


def strip_chatbot_lines(text: str) -> tuple[str, int]:
    out, n = [], 0
    for ln in text.split("\n"):
        if CHATBOT_LINE_RE.match(ln):
            n += 1
            continue
        out.append(ln)
    return "\n".join(out), n


def fix_typography(text: str) -> str:
    return text.translate({0x2018: "'", 0x2019: "'", 0x201C: '"', 0x201D: '"'})


def fix_dashes(text: str) -> str:
    return re.sub(r"\s*—\s*", " - ", text)


def fix_style(text: str) -> str:
    """Opt-in, meaning-preserving rewrites: copulas and filler openers."""
    text = re.sub(r"\b(serves|stands|functions|operates) as (a|an|the)\b",
                  lambda m: "is " + m.group(2), text, flags=re.I)
    text = re.sub(r"\bboasts (a|an)\b", r"has \1", text, flags=re.I)
    text = re.sub(r"(^|(?<=[.!?] ))Additionally, (\w)", lambda m: m.group(1) + m.group(2).upper(), text, flags=re.M)
    text = re.sub(r"\bIt(?:'s| is|’s) (?:important|worth) (?:to note|noting) that (\w)",
                  lambda m: m.group(1).upper(), text)
    return text


# --------------------------------------------------------------------------
# Online verification (opt-in; sends only DOIs/URLs found in the text)
# --------------------------------------------------------------------------

_MAX_ONLINE = 40
_UA = "ai-signs-verifier/1.0 (+https://github.com/ ; link check)"


class _NoPrivateRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not _public_host(urllib.parse.urlsplit(newurl).hostname):
            raise urllib.error.URLError("redirect to non-public host refused")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _public_host(host: str | None) -> bool:
    if not host:
        return False
    try:
        infos = socket.getaddrinfo(host, None)
    except OSError:
        return True  # unresolved: let the request fail on its own and be reported
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            return False
    return True


def _http(url: str, method: str = "HEAD", timeout: float = 8.0) -> tuple[int, bytes]:
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not _public_host(parts.hostname):
        raise urllib.error.URLError("non-public or non-http(s) URL refused")
    opener = urllib.request.build_opener(_NoPrivateRedirect())
    req = urllib.request.Request(url, method=method, headers={"User-Agent": _UA})
    try:
        with opener.open(req, timeout=timeout) as r:
            return r.status, (r.read(200_000) if method == "GET" else b"")
    except urllib.error.HTTPError as e:
        return e.code, b""


def verify_online(text: str) -> list[Finding]:
    out: list[Finding] = []
    urls = list(dict.fromkeys(m.group(0).rstrip(".,;)") for m in URL_RE.finditer(text)))[:_MAX_ONLINE]
    dead = []
    for u in urls:
        try:
            code, _ = _http(u)
            if code in (405, 403):
                code, _ = _http(u, "GET")
            if code == 404 or code == 410:
                dead.append(u)
        except (urllib.error.URLError, OSError, ValueError):
            dead.append(u)
    if dead:
        out.append(Finding("broken-links", "verifiable",
                           f"{len(dead)} of {len(urls)} links unreachable or 404, e.g. {dead[0][:80]}",
                           0, len(dead), False, "Broken external links"))
    for m in list(DOI_RE.finditer(text))[:_MAX_ONLINE]:
        doi = m.group(1).rstrip(".,;)")
        try:
            code, body = _http("https://api.crossref.org/works/" + urllib.parse.quote(doi), "GET")
        except (urllib.error.URLError, OSError, ValueError):
            continue
        ln = _line_of(text, m.start())
        if code == 404:
            out.append(Finding("unresolvable-doi", "verifiable", f"DOI {doi} is not registered",
                               ln, 1, False, "Invalid DOI and ISBNs"))
        elif code == 200:
            try:
                title = " ".join(json.loads(body)["message"].get("title", [""])).lower()
            except (ValueError, KeyError):
                continue
            ctx = text[max(0, m.start() - 400): m.start()].lower()
            tw = {w for w in re.findall(r"[a-z]{4,}", title)}
            if tw and len(tw & set(re.findall(r"[a-z]{4,}", ctx))) / len(tw) < 0.25:
                out.append(Finding("doi-title-mismatch", "verifiable",
                                   f"DOI {doi} resolves to {title[:70]!r}, which shares little with the citation text",
                                   ln, 1, False, "DOIs that lead to unrelated articles"))
    return out


# --------------------------------------------------------------------------
# Human-readable output
# --------------------------------------------------------------------------

def format_report(rep: Report) -> str:
    lines = [f"Words: {rep.words}", f"Verdict: {rep.verdict}"]
    for f in rep.findings:
        loc = f" line {f.line}" if f.line else ""
        fx = " [fixable]" if f.fixable else ""
        lines.append(f"  [{f.cls}] {f.sign} x{f.count}{loc}{fx}: {f.detail}")
    if rep.vocab.get("strong") or rep.vocab.get("weak"):
        lines.append(f"Vocabulary: {json.dumps(rep.vocab['strong'] | rep.vocab['weak'], ensure_ascii=False)}")
    lines.append("Note: signs are probabilistic; co-occurring signs matter, single ones do not.")
    return "\n".join(lines)
