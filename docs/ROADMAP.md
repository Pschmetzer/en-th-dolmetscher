# Roadmap (Ideen)

> **Das sind Ideen, keine Zusagen.** Sie stammen aus den bekannten Grenzen im README, dem [CHANGELOG](../CHANGELOG.md)
> und dem Aufbau des Codes. Es gibt keine Termine. Was gebaut wird, entscheidet sich im Issue.
> Neue Ideen bitte mit der Vorlage *Funktion vorschlagen* einreichen.

## Sprache und Qualität

- **Muttersprachliche Prüfung** der Thai-Sätze und der sieben neueren Oberflächensprachen (siehe [MUTTERSPRACHLER.md](MUTTERSPRACHLER.md)). Das ist die wichtigste Lücke.
- **Test mit echten Sprechern** für die neuen Sprachen: Die Erkennungsschwellen sind für sie noch nicht kalibriert (README, Abschnitt Sprachen).
- **Benchmark mit echten Stimmen** statt synthetischer (bisher nur synthetische Stimmen, siehe `bench/README.md`).
- **Stimmprofile** auch für weitere Sprachen. Status: PR [dc-task:0058147885] – jetzt auf Englisch, Thai, Deutsch, Spanisch, Französisch, Italienisch, Portugiesisch und Niederländisch; für die übrigen Sprachen fehlen noch die Sätze (Muttersprachler-Prüfung der neuen Sätze offen).

## Mac

- **Systemaudio mitschneiden** (z. B. die Stimme der Partnerin im Video-Anruf): `avhelper.py list` und `prep` erkennen seit Runde 24 virtuelle Loopback-Geräte (BlackHole und ähnliche). Die Auswahl in der App gibt es (Einstellungen, Aufnahmequelle). Status: PR [dc-task:2586089410] – Anleitung [SYSTEMAUDIO.md](SYSTEMAUDIO.md) und Echo-Schutz (`system_audio_echo`, meldet ein Ausgabegerät auf einem Loopback-Gerät). Offen: nicht auf einem Mac mit Loopback-Gerät erprobt.
- ~~**Mehr als zwei Sprecher** ohne Profil~~ [x] erledigt (Status: PR, [dc-task:0538921970]): Gruppenmodus (`group_speakers`, `online_speakers.py`) ist an die Engine angebunden; `utt.speaker` trägt „Sprecher N“ und `utt.group_speaker` die Nummer, die App zeigt sie im Verlauf (`GroupSpeakerLogic.swift`). Siehe `docs/PROTOKOLL.md`.
- **Verlauf und Stimmprofile verschlüsselt ablegen**: Status: PR [dc-task:0369976335]. Der Verlauf liegt mit Passwort feldweise verschlüsselt in `history-enc.sqlite` (kein SQLCipher nötig), Exportdateien ebenfalls (`history_store.encrypt_bytes`); die Profildateien werden jetzt mit demselben Passwort verschlüsselt geschrieben (`profiles.set_password`, alte Klartext-Dateien bleiben lesbar und werden beim nächsten Speichern umgestellt). Offen: Mac-App übergibt das Passwort noch nicht an Profil-Aufrufe ohne `--history`, und `.bak`-Sicherungen alter Klartext-Profile bleiben bis zum Löschen unverschlüsselt.
- Wake-Word und Sprachbefehle auch ohne Englisch im Paar (bisher nur mit Englisch).
- Konversationsmodus, Antwortkarten und Lernmodus wie auf dem iPhone (in der Funktionstabelle des README mit „–“ markiert).
- Intel-Macs: Die App ist bisher nur für Apple Silicon gebaut.

## iPhone und iPad

- Claude-Übersetzung als Option (bisher nur Mac).
- Sprachbefehle und Wake-Word jenseits von Englisch.
- Mehr Widgets und Steuerelemente auf Basis der vorhandenen Schnellsatz-Widgets und Live-Aktivität.

## Browser (Web Lite)

- Automatische Erkennung des Sprechers (bisher tippt man die Seite an).
- Konversationsmodus wie auf dem iPhone. Schon da: Notrufnummern (`tel:`) für über 40 Themen, Allergie- und Notfallkarte, Ja/Nein und weitere Kurzantworten (bei Thai im Paar).
- Aussprachehilfe (Umschrift): die Pakete haben noch keine geprüfte Umschrift; eine maschinelle wäre bei Thai oft falsch.
- Browser-Test mit Playwright und axe in der CI (läuft bei Änderungen an der Seite; fehlt noch für Safari/WebKit auf dem iPhone).
- Smoke-Test der veröffentlichten Seite: läuft seit Runde 23 (`tools/pages_smoke.py`, seit Runde 24 auch mit Abgleich der Paketliste im Service Worker). Offen: HTTP-Header (CSP als Header statt Meta-Tag) und Safari/WebKit.

## Phrasenpakete

- Weitere Szenarien nach Bedarf der Reisenden; jedes Paket mit Kulturhinweis und markierten wichtigen Sätzen.
- Weitere Sprachen für die Pakete, sobald sich Muttersprachler für die Prüfung finden.

## Projekt

- Thai-Qualität messbar machen: Prüfstand und offene Punkte stehen in [TH-QUALITAET.md](TH-QUALITAET.md).
- Zeitbudget für den Benchmark (`bench/latency_budget.py`, Runde 24): als Hinweis im manuellen Benchmark-Lauf; als feste Prüfung erst, wenn es einen Runner mit gleichbleibender Leistung gibt.
- Benchmark-Baseline für die neuen Zahlen-, Uhrzeit- und Telefonnummern-Fälle auf `main` neu messen (siehe `bench/README.md`).
- Veröffentlichte Releases mit Signatur und Notarisierung für die Mac-App, regelmäßig statt als „Unreleased“-Stand.
- Gemeinsame Prüfliste für Muttersprachler als einfaches Formular, damit auch Menschen ohne GitHub mitmachen können.
