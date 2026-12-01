# watermark-guard (Deutsch)

[English version](README.md)

Hygiene für KI-gestützte Texte, für **jeden Coding-Agenten**. Drei Dinge:

1. **Unsichtbares Unicode** (Zero-Width-Zeichen, Tag-Zeichen, ungewöhnliche Leerzeichen) und **Chatbot-Artefakte** (`contentReference[oaicite:1]`, `turn0search0`, `utm_source=chatgpt.com`) werden aus allem entfernt, was ein Agent schreibt.
2. **Anzeichen von KI-Texten** nach dem Katalog von [WikiProject AI Cleanup](https://en.wikipedia.org/wiki/Wikipedia:WikiProject_AI_Cleanup/Guide_and_resources) werden gesucht: liegengebliebene Chatbot-Sätze, nicht ausgefüllte Platzhalter, Markdown an der falschen Stelle, typisches KI-Vokabular, "dient als"-Konstruktionen, "nicht nur X, sondern auch Y", vage Quellenangaben, Lobhudelei. Siehe die [Abdeckungsmatrix](docs/COVERAGE.md).
3. **Quellen werden geprüft** statt nur geglättet: ISBN-Prüfsummen offline, DOIs und Links online (`--online`).

Es ist die Zusammenführung zweier MIT-Projekte, [watermarks-remover](https://github.com/guillaumemeyer/watermarks-remover) und [claude-watermark-remover](https://github.com/haidrrrry/claude-watermark-remover), plus dem neuen Scanner `ai_signs`. Siehe [NOTICE.md](NOTICE.md).

## Was es kann und was nicht

- Es verbessert die Textqualität und fängt erfundene Quellen ab. Es macht Text **nicht unerkennbar**, beweist keine menschliche Autorenschaft und entfernt keine statistischen (Token-Sampling-)Watermarks. Nur ein echtes Umschreiben schwächt diese ab, und auch das ist nicht garantiert.
- Die Anzeichen sind **Wahrscheinlichkeiten**. Der zugrunde liegende Leitfaden sagt selbst: Menschen erkennen KI-Text kaum besser als der Zufall, und Detektoren liefern Fehlalarme. Deshalb führt ein einzelnes schwaches Anzeichen hier nie zu einem Urteil. Nur Artefakte gelten als eindeutig.
- Nutze es für Texte, die dir gehören oder die du bearbeiten darfst, und lass vorgeschriebene Offenlegungen (Studium, Recht, Plattformen) im Text. Wikipedia verbietet zum Beispiel KI-generierte Artikeltexte. Dieses Werkzeug ist kein Weg, das zu umgehen.

## Installation

Du brauchst nur **Python 3.10+**.

### Claude Code (Plugin, mit automatischen Hooks)

```text
/plugin marketplace add denizw94/watermark-guard
/plugin install watermark-guard@watermark-guard
```

Du bekommst die drei Skills **und** die Hooks: Jede Antwort und jedes Write/Edit wird vor dem Speichern bereinigt, Textdateien, die Claude liest, werden auf der Platte nachgeprüft. Details: [docs/MOD-GUIDE.md](docs/MOD-GUIDE.md).

### Claude Cowork

Cowork nutzt dasselbe Plugin-Format wie Claude Code. Füge das Repository in den Plugin-Einstellungen von Cowork hinzu oder lade den Ordner hoch. *Vom Autor nicht getestet. Die Hooks laufen in Cowork möglicherweise nicht, die Skills funktionieren dann trotzdem.*

### Codex CLI, Gemini CLI, Antigravity, Cursor, Copilot und alle anderen

```bash
git clone https://github.com/denizw94/watermark-guard.git
cd watermark-guard
python3 install.py                 # Skripte nach ~/.wmguard, Skills für jeden gefundenen Agenten-Ordner
python3 install.py --agent codex   # oder: claude, gemini, agents
python3 install.py --dest ~/pfad/zu/deinen/skills
python3 install.py --agents-md ./AGENTS.md   # für Tools, die nur eine Anweisungsdatei lesen
python3 install.py --dry-run       # Vorschau
```

- **Gemini CLI** kann es auch als Extension installieren: `gemini extensions install https://github.com/denizw94/watermark-guard`.
- **Tools, die `AGENTS.md` lesen** (Codex, Cursor, Copilot-Agenten, Antigravity u. a.): Die [AGENTS.md](AGENTS.md) dieses Repos funktioniert direkt. `--agents-md` fügt einen kurzen, verwalteten Block in deine eigene Projektdatei ein.
- **Alles andere**: Wenn der Agent einen Shell-Befehl ausführen kann, sag ihm, er soll `python3 -I ~/.wmguard/scripts/wmguard.py scan DATEI` ausführen. Mehr braucht die CLI nicht.

Teststatus: Vom Autor nur mit **Claude Code** getestet. Die anderen Agenten werden über dokumentierte Standardwege unterstützt (`AGENTS.md`, `SKILL.md`, Extension-Manifest, reine CLI), aber nicht von mir ausgeführt. Rückmeldungen willkommen, siehe [docs/AGENTS-GUIDE.md](docs/AGENTS-GUIDE.md).

## Benutzung

```bash
wmguard scan bericht.md                 # nur Bericht; Exit-Code 1 bei Funden
wmguard scan bericht.md --json          # maschinenlesbar
wmguard scan bericht.md --online        # prüft zusätzlich DOIs und Links (nur diese werden gesendet)
wmguard scan bericht.md --fail-on unambiguous    # für CI und Git-Hooks
wmguard fix  bericht.md -o bericht.bereinigt.md  # sichere Korrekturen
wmguard fix  bericht.md --in-place --style --typography
cat entwurf.txt | wmguard clean -       # stdin nach stdout
```

Ohne Installation, aus einem Klon: `python3 -I scripts/wmguard.py ...`.

| Befehl | Ändert Dateien? | Was er tut |
| --- | --- | --- |
| `scan` | nie | Layer A (unsichtbares Unicode) und KI-Anzeichen, gruppiert als `unambiguous` (eindeutig), `probabilistic` (wahrscheinlichkeitsbasiert), `verifiable` (prüfbar) |
| `fix` | nur nach `-o` oder `--in-place` | entfernt unsichtbares Unicode, Chatbot-Artefakte, KI-`utm_source`, alleinstehende Chatbot-Zeilen; optional `--style`, `--typography`, `--dashes` |
| `clean` | stdin nach stdout | die sichere Teilmenge für Hooks; löscht nie Zeilen |
| `hook` | die Datei aus einem PostToolUse-Payload | für Agenten mit Claude-ähnlichen Hooks |

### Skills

| Skill | Wofür |
| --- | --- |
| `ai-writing-signs` | die komplette Schleife Prüfen, Korrigieren, Umschreiben, Verifizieren, mit [Umschreibregeln](skills/ai-writing-signs/references/rewrite-rules.md) |
| `remove-ai-marks` | Dateien: C2PA / Content Credentials, EXIF/XMP, PDF, DOCX, ODT, HTML, MD, TEX, Bilder. Zuerst lokale Skripte, der optionale HTTP-Dienst nur für schwere Pixel-Backends |
| `clean-user-facing-text` | Schlussdurchgang für Prosa: misst zuerst, schreibt nur bei hoher KI-Dichte um, erhält Fakten und Stimme |

Sag deinem Agenten einfach "prüfe diesen Bericht auf KI-Spuren und erfundene Quellen" oder ruf den Skill beim Namen auf.

### Git-Hook

Mit [pre-commit](https://pre-commit.com):

```yaml
repos:
  - repo: https://github.com/denizw94/watermark-guard
    rev: v0.4.0
    hooks:
      - id: wmguard-scan
```

## Sicherheitshinweise

- Die Hooks schreiben in Dateien. Sie entfernen nur unsichtbare Zeichen, Chatbot-Artefakte und KI-`utm_source`-Parameter, in Textdateien bis 4 MiB, und löschen nie von sich aus Zeilen. Es gibt kein Backup, arbeite mit Git.
- `--online` sendet nur die in deinem Text gefundenen DOIs und URLs, an Crossref und die verlinkten Hosts. Nicht-http(s)-URLs sowie private und Loopback-Adressen (auch bei Weiterleitungen) werden abgelehnt.
- Alles andere läuft lokal. Keine Telemetrie.

## Mitmachen, Lizenz

Siehe [CONTRIBUTING.md](CONTRIBUTING.md). MIT, siehe [LICENSE](LICENSE) und [NOTICE.md](NOTICE.md).
