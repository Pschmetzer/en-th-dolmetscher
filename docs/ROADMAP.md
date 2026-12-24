# Roadmap (Ideen)

> **Das sind Ideen, keine Zusagen.** Sie stammen aus den bekannten Grenzen im README, dem [CHANGELOG](../CHANGELOG.md)
> und dem Aufbau des Codes. Es gibt keine Termine. Was gebaut wird, entscheidet sich im Issue.
> Neue Ideen bitte mit der Vorlage *Funktion vorschlagen* einreichen.

## Sprache und Qualität

- **Muttersprachliche Prüfung** der Thai-Sätze und der sieben neueren Oberflächensprachen (siehe [MUTTERSPRACHLER.md](MUTTERSPRACHLER.md)). Das ist die wichtigste Lücke. Status: PR [dc-task:0129302192] – Prüfbogen auch für die `.strings`-Dateien (`tools/review_strings_export.py`). Offen: die Prüfung selbst durch Muttersprachler; die Texte in `L10n*.swift` sind noch nicht im Bogen.
- **Test mit echten Sprechern** für die neuen Sprachen: Die Erkennungsschwellen sind für sie noch nicht kalibriert (README, Abschnitt Sprachen). Status: PR [dc-task:0004804734] – Ablauf in `bench/README.md` (Abschnitt „Echte Stimmen aufnehmen“). Offen: die Aufnahmen und die Kalibrierung; für die neuen Sprachen gibt es noch keine Fälle in `bench/cases.json`.
- **Benchmark mit echten Stimmen** statt synthetischer (bisher nur synthetische Stimmen, siehe `bench/README.md`). Status: PR [dc-task:3020975164] – `bench/recording_sheet.py` zeigt, was vorzulesen ist und was in `bench/audio/real/` fehlt. Offen: die Aufnahmen und eine Baseline mit echten Stimmen.
- **Stimmprofile** auch für weitere Sprachen. Status: PR [dc-task:0058147885] – jetzt auf Englisch, Thai, Deutsch, Spanisch, Französisch, Italienisch, Portugiesisch und Niederländisch; für die übrigen Sprachen fehlen noch die Sätze (Muttersprachler-Prüfung der neuen Sätze offen).

## Mac

- **Systemaudio mitschneiden** (z. B. die Stimme der Partnerin im Video-Anruf): `avhelper.py list` und `prep` erkennen seit Runde 24 virtuelle Loopback-Geräte (BlackHole und ähnliche). Die Auswahl in der App gibt es (Einstellungen, Aufnahmequelle). Status: PR [dc-task:2586089410] – Anleitung [SYSTEMAUDIO.md](SYSTEMAUDIO.md) und Echo-Schutz (`system_audio_echo`, meldet ein Ausgabegerät auf einem Loopback-Gerät). Offen: nicht auf einem Mac mit Loopback-Gerät erprobt.
- ~~**Mehr als zwei Sprecher** ohne Profil~~ [x] erledigt (Status: PR, [dc-task:0538921970]): Gruppenmodus (`group_speakers`, `online_speakers.py`) ist an die Engine angebunden; `utt.speaker` trägt „Sprecher N“ und `utt.group_speaker` die Nummer, die App zeigt sie im Verlauf (`GroupSpeakerLogic.swift`). Siehe `docs/PROTOKOLL.md`.
- **Verlauf und Stimmprofile verschlüsselt ablegen**: Status: PR [dc-task:0369976335]. Der Verlauf liegt mit Passwort feldweise verschlüsselt in `history-enc.sqlite` (kein SQLCipher nötig), Exportdateien ebenfalls (`history_store.encrypt_bytes`); die Profildateien werden jetzt mit demselben Passwort verschlüsselt geschrieben (`profiles.set_password`, alte Klartext-Dateien bleiben lesbar und werden beim nächsten Speichern umgestellt). Offen: Mac-App übergibt das Passwort noch nicht an Profil-Aufrufe ohne `--history`, und `.bak`-Sicherungen alter Klartext-Profile bleiben bis zum Löschen unverschlüsselt.
- Wake-Word und Sprachbefehle auch ohne Englisch im Paar (bisher nur mit Englisch). Status: PR [dc-task:3450411651] – die Engine prüft in Paaren ohne Englisch kurze (≤ 4 s), englisch klingende Äußerungen einmal auf Englisch auf das Weckwort (`Engine._outside_pair_command`); das Weckwort bleibt Englisch. Offen: nicht mit echten Stimmen erprobt; Weckwort und Befehle in der Sprache des Paars (z. B. „Übersetzer, Pause“) gibt es nicht.
- ~~Konversationsmodus, Antwortkarten und Lernmodus wie auf dem iPhone.~~ Status: PR [dc-task:2744422220] – Gesprächsfenster (⇧⌘D) und Karteikarten im Lern-Fenster. Offen: in der laufenden Mac-App erproben.
- Intel-Macs: Die App ist bisher nur für Apple Silicon gebaut. Status: PR [dc-task:0617318242] – `DOLMETSCHER_ARCH=x86_64 ./build.sh` baut die App für Intel (Swift-Ziel, Info.plist, Stempel; `setup-env.sh` lässt x86_64 zu; Whisper läuft dort auf der CPU, `hwprofile` empfiehlt „small“). Offen: nicht auf einem Intel-Mac erprobt; Wheels des Locks für macOS x86_64 prüfen; kein fertiges Release für Intel.

## iPhone und iPad

- Claude-Übersetzung als Option (bisher nur Mac). Status: PR [dc-task:2249903191] – `ClaudeTranslation.swift` (Anfrage, Antwort, Entschärfung) und ein Hook in `Translator`: mit Schlüssel geht ein online übersetzter Satz zuerst an Claude (nur nach Apple, nur mit „Online“ an, nie im Modus „Nur offline“), bei Fehler weiter an Google/MyMemory; ohne Schlüssel unverändert. Offen: Eingabefeld und Keychain-Ablage für den Schlüssel in den Einstellungen, Texte in allen Oberflächensprachen, Datenschutztext und App-Store-Angaben (Gesprächstext geht dann an Anthropic), Kostenanzeige; nicht mit Xcode gebaut oder auf einem iPhone erprobt.
- Sprachbefehle und Wake-Word jenseits von Englisch. Status: PR [dc-task:3450411651] – auf dem Mac für Paare ohne Englisch (siehe Abschnitt Mac). Offen: iPhone (dort braucht es weiter Englisch im Paar) und Befehle in anderen Sprachen als Englisch.
- Mehr Widgets und Steuerelemente auf Basis der vorhandenen Schnellsatz-Widgets und Live-Aktivität. Status: PR [dc-task:1327381283] – Schnellzugriff-Widget, Steuerelement „Satz sagen“, Knopf „Noch einmal vorlesen“ in der Live-Aktivität. Offen: auf einem iPhone erproben.

## Browser (Web Lite)

- Automatische Erkennung des Sprechers (bisher tippt man die Seite an).
- Konversationsmodus wie auf dem iPhone. Status: PR [dc-task:0337641917] – Mikrofon je Hälfte und Antwortkarten; offen: Erprobung in Safari auf dem iPhone. Vorher da: Notrufnummern (`tel:`) für über 40 Themen, Allergie- und Notfallkarte, Ja/Nein und weitere Kurzantworten (bei Thai im Paar).
- ~~Aussprachehilfe (Umschrift): die Pakete haben noch keine geprüfte Umschrift; eine maschinelle wäre bei Thai oft falsch.~~ [rejected: nicht baubar, solange keine Muttersprachler die Umschrift prüfen; eine maschinelle Umschrift wäre bei Thai (Töne, Vokallänge) oft falsch und würde die Lücke aus [MUTTERSPRACHLER.md](MUTTERSPRACHLER.md) vergrößern] [dc-task:2521872518]
- Browser-Test mit Playwright und axe in der CI (läuft bei Änderungen an der Seite). Status: PR [dc-task:4013541121] – WebKit-Job emuliert ein iPhone (`DEVICE`). Offen: der Job muss in der CI laufen; echtes Safari auf dem iPhone.
- Smoke-Test der veröffentlichten Seite: läuft seit Runde 23 (`tools/pages_smoke.py`, seit Runde 24 auch mit Abgleich der Paketliste im Service Worker). Status: PR [dc-task:3379092453] – `_headers` (CSP als Header plus `frame-ancestors`, für Netlify/Cloudflare Pages; GitHub Pages kann keine Header setzen), `pages_smoke.py --require-header` prüft den Header, und die Browser-Tests laufen mit `BROWSER=webkit` als eigener, nicht blockierender Job. Offen: Der WebKit-Job lief noch nicht in der CI; ein Host, der `_headers` liest, und echtes Safari auf dem iPhone.

## Phrasenpakete

- Weitere Szenarien nach Bedarf der Reisenden; jedes Paket mit Kulturhinweis und markierten wichtigen Sätzen. Status: PR [dc-task:1425796411] – zwei neue Pakete (`supermarket-grocery`, `public-toilet-hygiene`, 253 insgesamt), beide mit Kulturhinweis und kritischen Sätzen zuerst. Das Thema bleibt offen: weitere Szenarien kommen nach Wunsch der Reisenden (Issue *Funktion vorschlagen*).
- Weitere Sprachen für die Pakete, sobald sich Muttersprachler für die Prüfung finden. [rejected: nicht baubar, solange sich keine Muttersprachler für die Prüfung gefunden haben; ungeprüfte Maschinenübersetzungen in weiteren Sprachen würden die Lücke aus [MUTTERSPRACHLER.md](MUTTERSPRACHLER.md) vergrößern] [dc-task:3500758666]

## Projekt

- Thai-Qualität messbar machen: Prüfstand und offene Punkte stehen in [TH-QUALITAET.md](TH-QUALITAET.md). Status: PR [dc-task:1634504176] – `tools/th_quality.py` fasst die messbaren Zahlen auf einer Seite zusammen (harte Thai-Regeln mit `--check`, Lautschrift-Anteil, geprüfte Pakete, Thai-Fälle im Benchmark). Offen: Natürlichkeit und Höflichkeit lassen sich nur durch Muttersprachler beurteilen, echte Stimmen fehlen weiter.
- ~~Zeitbudget für den Benchmark (`bench/latency_budget.py`, Runde 24): als Hinweis im manuellen Benchmark-Lauf; als feste Prüfung erst, wenn es einen Runner mit gleichbleibender Leistung gibt.~~ [x] [dc-task:1840324671] Status: gebaut – `bench/latency_budget.py` und `bench/latency_budget.json` laufen als Hinweis (ohne Abbruch, `--scale`) im manuellen Benchmark-Workflow (`.github/workflows/bench.yml`, Schritt „Latency budget“), Tests in `tests/test_r24_modules_a.py`. Offen: die feste Prüfung, sobald es einen Runner mit gleichbleibender Leistung gibt.
- Benchmark-Baseline für die neuen Zahlen-, Uhrzeit- und Telefonnummern-Fälle auf `main` neu messen (siehe `bench/README.md`).
- Veröffentlichte Releases mit Signatur und Notarisierung für die Mac-App, regelmäßig statt als „Unreleased“-Stand. Status: PR [dc-task:0082519198] – `tools/release_signed.py` hängt signierte, notarisierte Builds an den Release-Entwurf, `release-due.yml` erinnert, wenn ein Release fällig ist. Offen: Developer-ID-Zertifikat und Notarisierungsprofil auf dem Mac der Maintainer, der erste signierte Release.
- ~~Gemeinsame Prüfliste für Muttersprachler als einfaches Formular, damit auch Menschen ohne GitHub mitmachen können.~~ [x] Status: PR [dc-task:3042873422] – `pruefbogen.html` (Paket wählen, je Satz passt / so besser / unklar, CSV speichern; kein Server, nichts wird gesendet). Offen: Rücklauf per Mail oder Issue-Anhang von Hand (`tools/review_import.py`); die `.strings`- und `L10n*.swift`-Texte sind noch nicht im Formular.
