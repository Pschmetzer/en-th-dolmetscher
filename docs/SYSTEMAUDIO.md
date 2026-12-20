# Systemton aufnehmen (z. B. Video-Anruf der Partnerin)

Mit der Quelle **Systemton** hört die App nicht das Mikrofon, sondern das, was der Mac abspielt, etwa die Stimme der Partnerin im Video-Anruf. macOS erlaubt das nur über ein virtuelles Loopback-Gerät. Die App richtet es nicht ein und installiert nichts.

## Einrichten

1. **Loopback-Gerät installieren**, zum Beispiel BlackHole (2 Kanäle). Ähnliche Geräte werden auch erkannt: Loopback Audio, Soundflower, iShowU, Background Music, VB-Cable.
2. In **Audio-MIDI-Setup** ein **Multi-Output-Gerät** anlegen (Plus-Zeichen unten links) und darin die Lautsprecher (oder Kopfhörer) und das Loopback-Gerät ankreuzen. So hörst du den Anruf weiter selbst.
3. In der Anruf-App (oder in den Systemeinstellungen unter Ton) als **Ausgabe das Multi-Output-Gerät** wählen.
4. In der Dolmetscher-App in den Einstellungen (Reiter „Experimentell“) die **Aufnahmequelle** auf *Systemton (Loopback-Gerät)* stellen. Mit der Quelle *Mikrofon* nimmt die App wieder nur dich auf.
5. Das **Ausgabegerät der App** (Einstellungen, Ausgabe) auf Lautsprecher oder Kopfhörer lassen, **nicht** auf das Loopback- oder Multi-Output-Gerät.

## Echo-Schutz

Liegt die Wiedergabe der App auf dem Loopback-Gerät, hört die Aufnahme sich selbst, und die Übersetzung wird wieder übersetzt. Darum prüft die Engine beim Start im Systemton-Modus die gewählten Ausgabegeräte (allgemein, „meine Sprache“, „Partnersprache“). Liegt eines auf einem Loopback-Gerät, meldet sie `system_audio_echo` mit der Bitte, ein anderes Ausgabegerät zu wählen. Sie leitet nichts um. Ist kein Ausgabegerät gewählt, gilt der Systemstandard, und der wird nicht geprüft: Steht das Multi-Output-Gerät als Systemausgabe, die App-Ausgabe aber auf „Standard“, wähle für die App ausdrücklich Lautsprecher oder Kopfhörer.

## Prüfen

- `python3 avhelper.py prep` zeigt, ob ein Loopback-Gerät gefunden wurde (`ready`), und nennt es.
- `python3 dolmetscher.py --source system` startet die Engine mit dieser Quelle (Protokoll: [PROTOKOLL.md](PROTOKOLL.md), `--source`).
- Ohne Gerät meldet die App „Kein Loopback-Gerät gefunden“; die Quelle Mikrofon bleibt möglich.

Englisch: [en/SYSTEM-AUDIO.md](en/SYSTEM-AUDIO.md)
