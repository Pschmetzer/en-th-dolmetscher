// ShortcutCatalog.swift – Daten für das Tastaturkürzel-Fenster (suchbar, nach Gruppen), Benachrichtigungs-Aktionen und
// die Nutzlast für Kurzbefehle (URL `dolmetscher://say`). Nur Foundation; getestet in swift-tests.
import Foundation

struct ShortcutEntry: Equatable {
    var keys: String
    var labelKey: String   // L10n-Schlüssel (L.t)
    var group: String      // Gruppenschlüssel: conversation, view, window
}

enum ShortcutCatalog {
    static let all: [ShortcutEntry] = [
        .init(keys: "⌘↩", labelKey: "shortcut_startstop", group: "conversation"),
        .init(keys: "⌘P", labelKey: "pause", group: "conversation"),
        .init(keys: "⌘.", labelKey: "stop_speaking", group: "conversation"),
        .init(keys: "⌘R", labelKey: "replay_last", group: "conversation"),
        .init(keys: "⇧⌘C", labelKey: "copy_last", group: "conversation"),
        .init(keys: "⌘L", labelKey: "focus_typing", group: "conversation"),
        .init(keys: "⌥⌘S", labelKey: "speak_toggle", group: "conversation"),
        .init(keys: "⌥⌘L", labelKey: "direction_cycle", group: "conversation"),
        .init(keys: "⌥⌘K", labelKey: "menu_swap_pair", group: "conversation"),
        .init(keys: "⌘1–⌘9", labelKey: "quick_phrases", group: "conversation"),
        .init(keys: "⌘F", labelKey: "find", group: "view"),
        .init(keys: "⌘+ ⌘- ⌘0", labelKey: "font_bigger", group: "view"),
        .init(keys: "⇧⌘P", labelKey: "partner_view", group: "window"),
        .init(keys: "⇧⌘D", labelKey: "convo_title", group: "window"),
        .init(keys: "⌥⌘M", labelKey: "mini_title", group: "window"),
        .init(keys: "⇧⌘N", labelKey: "numbers_title", group: "window"),
        .init(keys: "⇧⌘U", labelKey: "summary_title", group: "window"),
        .init(keys: "⇧⌘L", labelKey: "learn_title", group: "window"),
        .init(keys: "⇧⌘Y", labelKey: "card_title", group: "window"),
        .init(keys: "⌥⌘T", labelKey: "always_on_top", group: "window"),
        .init(keys: "⇧⌘E", labelKey: "export", group: "window"),
        .init(keys: "⌘/", labelKey: "show_shortcuts", group: "window"),
    ]

    /// Filtert nach Suchtext in Kürzel oder beschrifteter Aktion (`label` löst den Schlüssel auf); leer = alle.
    static func filter(_ entries: [ShortcutEntry], query: String, label: (String) -> String) -> [ShortcutEntry] {
        let q = query.trimmingCharacters(in: .whitespacesAndNewlines).lowercased()
        guard !q.isEmpty else { return entries }
        return entries.filter { $0.keys.lowercased().contains(q) || label($0.labelKey).lowercased().contains(q) }
    }

    /// Nach Gruppen in fester Reihenfolge; leere Gruppen entfallen.
    static func grouped(_ entries: [ShortcutEntry]) -> [(group: String, entries: [ShortcutEntry])] {
        ["conversation", "view", "window"].compactMap { g in
            let e = entries.filter { $0.group == g }
            return e.isEmpty ? nil : (g, e)
        }
    }

    /// Kürzel, die mehr als einer Aktion zugeordnet sind (Pflege-Check).
    static func duplicates(_ entries: [ShortcutEntry]) -> [String] {
        var seen = Set<String>(), dup = Set<String>()
        for e in entries where !seen.insert(e.keys).inserted { dup.insert(e.keys) }
        return dup.sorted()
    }
}

// MARK: Benachrichtigungen mit Aktionen

enum NoticeKind: Equatable { case engineStopped, summaryReady }

struct NoticeAction: Equatable {
    var id: String
    var labelKey: String
    var foreground: Bool
}

enum NoticeLogic {
    /// Aktionen je Benachrichtigung (Kennung → Beschriftung, R24T-Schlüssel); die Kennung kommt beim Klick zurück.
    static func actions(for kind: NoticeKind) -> [NoticeAction] {
        switch kind {
        case .engineStopped: return [NoticeAction(id: "restart", labelKey: "n_restart", foreground: true)]
        case .summaryReady: return [NoticeAction(id: "copy-summary", labelKey: "n_copy", foreground: false),
                                    NoticeAction(id: "open-summary", labelKey: "n_open", foreground: true)]
        }
    }

    /// Benachrichtigung nur, wenn die App nicht im Vordergrund ist, und höchstens einmal je `minGap` Sekunden je Art.
    static func shouldDeliver(appActive: Bool, lastDelivered: Date?, now: Date, minGap: TimeInterval = 300) -> Bool {
        guard !appActive else { return false }
        guard let last = lastDelivered else { return true }
        return now.timeIntervalSince(last) >= minGap
    }
}

// MARK: Handoff / Kurzbefehle

/// Zustand für Kurzbefehle und spätere Übergabe zwischen Geräten: nur Text und Sprachen, nie Schlüssel.
struct HandoffPayload: Equatable {
    static let activityType = "de.dolmetscher.conversation"
    var lastText: String
    var lastOut: String
    var from: String
    var to: String

    var userInfo: [String: String] { ["text": lastText, "out": lastOut, "from": from, "to": to] }

    /// Einstellung „Letzten Satz per Handoff übergeben“ (Standard aus: nichts verlässt den Mac ungefragt).
    static let prefKey = "handoffEnabled"

    /// Nur anbieten, wenn der Nutzer es eingeschaltet hat, keine sensible Sitzung läuft und es etwas zu übergeben gibt.
    static func shouldAdvertise(enabled: Bool, sensitive: Bool, text: String, out: String) -> Bool {
        enabled && !sensitive && !(text.isEmpty && out.isEmpty)
    }

    /// Nutzlast aus der letzten Äußerung; Sprachcodes, die nicht gültig wären, ergeben nil statt eines kaputten Handoffs.
    static func make(text: String, out: String, from: String, to: String) -> HandoffPayload? {
        parse(["text": text, "out": out, "from": from, "to": to])
    }

    /// Was beim Empfang groß gezeigt wird: die Übersetzung, sonst der Originalsatz.
    var cardText: String { lastOut.isEmpty ? lastText : lastOut }

    /// Nutzlast aus userInfo; Texte auf 1000 Zeichen begrenzt, Sprachcodes nur a-z/-, sonst nil.
    static func parse(_ info: [AnyHashable: Any]?) -> HandoffPayload? {
        guard let info, let from = info["from"] as? String, let to = info["to"] as? String,
              valid(from), valid(to) else { return nil }
        let cut = { (s: String?) in String((s ?? "").prefix(1000)) }
        return HandoffPayload(lastText: cut(info["text"] as? String), lastOut: cut(info["out"] as? String), from: from, to: to)
    }

    private static func valid(_ c: String) -> Bool {
        (2...8).contains(c.count) && c.allSatisfy { $0.isASCII && ($0.isLowercase || $0 == "-") }   // nur ASCII: „b\u{0301}“ (b + Akzent) lag im Zeichenbereich a…z
    }

    /// `dolmetscher://say?text=…&lang=…` für Kurzbefehle („Satz sagen“). nil bei leerem oder zu langem Text.
    static func sayURL(text: String, lang: String?) -> URL? {
        let t = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !t.isEmpty, t.count <= 1000 else { return nil }
        var c = URLComponents()
        c.scheme = "dolmetscher"; c.host = "say"
        c.queryItems = [URLQueryItem(name: "text", value: t)] + (lang.map { valid($0) ? [URLQueryItem(name: "lang", value: $0)] : [] } ?? [])
        return c.url
    }
}
