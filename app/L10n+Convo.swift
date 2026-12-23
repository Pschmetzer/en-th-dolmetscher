// L10n+Convo.swift – Texte für Gesprächsmodus, Antwortkarten und Karteikarten (de/en/th). Zugriff: CvT.t / CvT.f.
import Foundation

enum CvT {
    static func t(_ key: String) -> String {
        guard let row = table[key] else { return key }
        return row[L.lang.rawValue] ?? row["en"] ?? key
    }

    static func f(_ key: String, _ args: CVarArg...) -> String {
        String(format: t(key), locale: Locale(identifier: L.lang == .de ? "de_DE" : "en_US"), arguments: args)
    }

    static let table: [String: [String: String]] = [
        "talk": ["de": "Sprechen", "en": "Speak", "th": "พูด"],
        "stop": ["de": "Fertig", "en": "Done", "th": "เสร็จแล้ว"],
        "listening": ["de": "Ich höre zu …", "en": "Listening …", "th": "กำลังฟัง …"],
        "loading": ["de": "Engine lädt …", "en": "Engine is loading …", "th": "กำลังโหลดเอนจิน …"],
        "empty": ["de": "Noch nichts gesagt", "en": "Nothing said yet", "th": "ยังไม่มีข้อความ"],
        "number_field": ["de": "Zahl", "en": "Number", "th": "ตัวเลข"],
        "number_say": ["de": "Zahl zeigen und vorlesen", "en": "Show and read the number", "th": "แสดงและอ่านตัวเลข"],
        "tab_cards": ["de": "Karteikarten", "en": "Flashcards", "th": "การ์ดคำ"],
        "tab_sentences": ["de": "Sätze üben", "en": "Practise sentences", "th": "ฝึกประโยค"],
        "add": ["de": "Sätze aus diesem Gespräch aufnehmen", "en": "Add sentences from this conversation", "th": "เพิ่มประโยคจากการสนทนานี้"],
        "added": ["de": "Neue Karten: %d", "en": "New cards: %d", "th": "การ์ดใหม่: %d"],
        "private": ["de": "Im privaten oder sensiblen Modus werden keine Karten gespeichert.", "en": "No cards are stored in private or sensitive mode.", "th": "โหมดส่วนตัวหรือโหมดอ่อนไหวจะไม่บันทึกการ์ด"],
        "none": ["de": "Noch keine Karten. Führe ein Gespräch und nimm dann die Sätze auf.", "en": "No cards yet. Have a conversation, then add its sentences.", "th": "ยังไม่มีการ์ด สนทนาก่อน แล้วเพิ่มประโยค"],
        "done": ["de": "Für jetzt alles gelernt.", "en": "All done for now.", "th": "ทบทวนครบแล้วสำหรับตอนนี้"],
        "boxes": ["de": "Fach 1–5: %d · %d · %d · %d · %d", "en": "Boxes 1–5: %d · %d · %d · %d · %d", "th": "กล่อง 1–5: %d · %d · %d · %d · %d"],
        "due": ["de": "Fällig: %d", "en": "Due: %d", "th": "ครบกำหนด: %d"],
        "show": ["de": "Aufdecken (Leertaste)", "en": "Show answer (space)", "th": "ดูคำตอบ (เว้นวรรค)"],
        "again": ["de": "Nochmal (1)", "en": "Again (1)", "th": "อีกครั้ง (1)"],
        "knew": ["de": "Gewusst (3)", "en": "Knew it (3)", "th": "จำได้ (3)"],
        "speak": ["de": "Vorlesen", "en": "Read aloud", "th": "อ่านออกเสียง"],
        "delete": ["de": "Diese Karte löschen", "en": "Delete this card", "th": "ลบการ์ดนี้"],
        "delete_all": ["de": "Alle Karten löschen …", "en": "Delete all cards …", "th": "ลบการ์ดทั้งหมด …"],
        "delete_all_ask": ["de": "Alle Karteikarten auf diesem Mac löschen?", "en": "Delete all flashcards on this Mac?", "th": "ลบการ์ดคำทั้งหมดใน Mac นี้หรือไม่"],
        "cancel": ["de": "Abbrechen", "en": "Cancel", "th": "ยกเลิก"],
        "broken": ["de": "Die Kartendatei ist nicht lesbar und wird nicht überschrieben: %@", "en": "The card file cannot be read and will not be overwritten: %@", "th": "อ่านไฟล์การ์ดไม่ได้ และจะไม่เขียนทับ: %@"],
        "save_failed": ["de": "Karten konnten nicht gespeichert werden.", "en": "The cards could not be saved.", "th": "บันทึกการ์ดไม่ได้"],
    ]
}
