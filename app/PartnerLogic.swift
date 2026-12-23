// PartnerLogic.swift – reine Logik der Partner-Ansicht (ohne UI): Schriftgröße nach Satzlänge, Zahlen finden.
import Foundation

enum PartnerLogic {
    static let minFont = 28.0, maxFont = 160.0
    static let zoomRange = 0.5...2.0

    /// Schriftgröße (pt) für `length` Zeichen in einer Fläche; je länger der Satz, desto kleiner.
    /// Ergebnis liegt immer zwischen minFont und maxFont (vor dem Zoom), Zoom wird danach angewendet.
    static func fontSize(length: Int, width: Double, height: Double, zoom: Double = 1.0) -> Double {
        let n = Double(max(length, 1))
        let w = max(width - 96, 100), h = max(height * 0.6, 100)
        let byArea = (w * h / (n * 0.9)).squareRoot()
        let base = min(max(byArea, minFont), min(h, maxFont))
        return base * min(max(zoom, zoomRange.lowerBound), zoomRange.upperBound)
    }

    private static func isDigit(_ c: Character) -> Bool {
        // lateinische (0-9), Thai- (๐-๙) und arabisch-indische Ziffern
        c.isNumber && c.wholeNumberValue != nil
    }

    /// Bereiche (Zeichen-Offsets) aller Zahlen im Text: Ziffernfolgen inkl. innerer Trenner . , : / zwischen Ziffern.
    static func numberRanges(in text: String) -> [Range<Int>] {
        let chars = Array(text)
        var out: [Range<Int>] = []
        var i = 0
        while i < chars.count {
            guard isDigit(chars[i]) else { i += 1; continue }
            var j = i + 1
            while j < chars.count {
                if isDigit(chars[j]) { j += 1; continue }
                if ".,:/".contains(chars[j]), j + 1 < chars.count, isDigit(chars[j + 1]) { j += 2; continue }
                break
            }
            out.append(i..<j)
            i = j
        }
        return out
    }

    /// Text in Teile zerlegen: (Teil, ist Zahl). Die Teile ergeben zusammengesetzt wieder den Originaltext.
    static func segments(_ text: String) -> [(text: String, isNumber: Bool)] {
        let chars = Array(text)
        var out: [(text: String, isNumber: Bool)] = []
        var pos = 0
        for r in numberRanges(in: text) {
            if r.lowerBound > pos { out.append((String(chars[pos..<r.lowerBound]), false)) }
            out.append((String(chars[r]), true))
            pos = r.upperBound
        }
        if pos < chars.count { out.append((String(chars[pos...]), false)) }
        return out
    }
}

enum ConversationMode {
    /// Gemerkte Sprachrichtung von vor dem Gesprächsmodus (überlebt ⌘Q bei offenem Fenster).
    static let savedDirectionKey = "convoSavedDirection"

    enum Answer: Int, CaseIterable { case yes = 1, no, dontKnow, number }

    /// [Sie sind dran, Ja, Nein, Weiß nicht, Zahl] – gleiche Texte wie ios/Dolmetscher/PartnerPhrases.swift.
    static let rows: [String: [String]] = [
        "en": ["Your turn – please speak now", "Yes", "No", "I don't know", "Number"],
        "th": ["ถึงตาคุณแล้ว เชิญพูดได้เลย", "ใช่", "ไม่ใช่", "ไม่ทราบ", "ตัวเลข"],
        "de": ["Sie sind dran – bitte jetzt sprechen", "Ja", "Nein", "Weiß nicht", "Zahl"],
        "es": ["Su turno – hable ahora, por favor", "Sí", "No", "No lo sé", "Número"],
        "fr": ["À vous – parlez maintenant, s'il vous plaît", "Oui", "Non", "Je ne sais pas", "Nombre"],
        "it": ["Tocca a lei – parli pure", "Sì", "No", "Non lo so", "Numero"],
        "pt": ["Sua vez – fale agora, por favor", "Sim", "Não", "Não sei", "Número"],
        "nl": ["U bent aan de beurt – spreek nu", "Ja", "Nee", "Weet ik niet", "Getal"],
        "ru": ["Ваша очередь – говорите, пожалуйста", "Да", "Нет", "Не знаю", "Число"],
        "zh": ["轮到您了，请说话", "是", "不是", "不知道", "数字"],
        "ja": ["あなたの番です。どうぞ話してください", "はい", "いいえ", "わかりません", "数字"],
        "ko": ["말씀하실 차례입니다. 지금 말씀하세요", "네", "아니요", "모르겠어요", "숫자"],
        "vi": ["Đến lượt bạn – xin mời nói", "Có", "Không", "Tôi không biết", "Số"],
        "id": ["Giliran Anda – silakan bicara", "Ya", "Tidak", "Saya tidak tahu", "Angka"],
        "ar": ["دورك – تفضل بالكلام", "نعم", "لا", "لا أعرف", "رقم"],
        "hi": ["आपकी बारी – कृपया अब बोलिए", "हाँ", "नहीं", "मुझे नहीं पता", "संख्या"],
        "tr": ["Sıra sizde – lütfen konuşun", "Evet", "Hayır", "Bilmiyorum", "Sayı"],
        "pl": ["Teraz Pan/Pani – proszę mówić", "Tak", "Nie", "Nie wiem", "Liczba"],
        "uk": ["Ваша черга – говоріть, будь ласка", "Так", "Ні", "Не знаю", "Число"],
        "lo": ["ຮອດຄິວຂອງທ່ານແລ້ວ – ກະລຸນາເວົ້າ", "ແມ່ນ", "ບໍ່ແມ່ນ", "ບໍ່ຮູ້", "ຕົວເລກ"],
    ]

    private static func row(_ lang: String) -> [String] { rows[lang] ?? rows["en"]! }
    static func yourTurn(_ lang: String) -> String { row(lang)[0] }
    static func text(_ a: Answer, _ lang: String) -> String { row(lang)[a.rawValue] }

    /// Eingetippte Zahl für die Zahl-Karte: getrimmt, mindestens eine Ziffer, höchstens 15 Zeichen.
    static func number(_ raw: String) -> String? {
        let s = String(raw.trimmingCharacters(in: .whitespacesAndNewlines).prefix(15))
        return s.contains(where: \.isNumber) ? s : nil
    }

    struct Line: Equatable { var lang: String; var to: String; var text: String; var out: String; var translated: Bool }

    /// Die letzten `limit` Sätze in der Sprache `lang`, älteste zuerst: Übersetzung nach `lang` oder das in `lang` Gesprochene.
    static func halfLines(_ items: [Line], lang: String, limit: Int = 4) -> [String] {
        var out: [String] = []
        for u in items.reversed() {
            let s = u.translated && u.to == lang ? u.out : (u.lang == lang ? u.text : "")
            if !s.isEmpty { out.append(s) }
            if out.count == limit { break }
        }
        return out.reversed()
    }
}
