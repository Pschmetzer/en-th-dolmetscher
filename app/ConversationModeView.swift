// ConversationModeView.swift – Gesprächsmodus wie auf dem iPhone: geteiltes Fenster, die obere Hälfte für das Gegenüber
// um 180° gedreht, jede Hälfte in ihrer Sprache; „Sie sind dran“ je Seite und Antwortkarten zum Antippen.
import SwiftUI

extension EngineModel {
    var conversationLines: [ConversationMode.Line] {
        items.filter { !$0.pending }.map { .init(lang: $0.lang, to: $0.to, text: $0.text, out: $0.out, translated: $0.translated) }
    }

    /// Sprachrichtung von vor dem Gesprächsmodus wiederherstellen.
    func restoreConversationDirection() {
        guard let old = UserDefaults.standard.string(forKey: ConversationMode.savedDirectionKey) else { return }
        UserDefaults.standard.removeObject(forKey: ConversationMode.savedDirectionKey)
        lang = old
    }

    /// Antwortkarte: feste Sätze ohne Übersetzer; die Antwort erscheint in beiden Hälften und wird in meiner Sprache vorgelesen.
    func answerCard(theirs: String, mine: String) {
        let u = Utterance(lang: partnerLang, to: mineLang, text: theirs, out: mine, source: "card")
        items.append(u)
        if speak { replay(u) }
        Announcer.post(mine)
    }
}

struct ConversationModeView: View {
    @EnvironmentObject var m: EngineModel
    @AppStorage(L.key) private var uiLang = L.defaultCode
    /// Sprache der Seite, die gerade spricht.
    @State private var talking: String?
    @State private var number = ""
    @State private var showPad = false

    var body: some View {
        let _ = L.sync(uiLang)
        VStack(spacing: 0) {
            half(m.partnerLang, answers: true)
                .rotationEffect(.degrees(180))
            Divider().overlay(Color.secondary)
            half(m.mineLang, answers: false)
        }
        .frame(minWidth: 520, minHeight: 640)
        .background(WindowAccessor { R24Window.prepare($0, name: "ConversationMode") })
        .onAppear {
            if UserDefaults.standard.string(forKey: ConversationMode.savedDirectionKey) == nil {
                UserDefaults.standard.set(m.lang, forKey: ConversationMode.savedDirectionKey)
            }
        }
        .onDisappear {
            if talking != nil { m.stopListening(); talking = nil }
            m.restoreConversationDirection()
        }
        // Stopp oder Paarwechsel von aussen: keine Seite ist mehr dran
        .onChange(of: m.active) { _, on in if !on { talking = nil } }
        .onChange(of: m.mineLang) { talking = nil }
        .onChange(of: m.partnerLang) { talking = nil }
    }

    private func isTalking(_ code: String) -> Bool { talking == code && m.active && !m.paused }

    private func turn(_ code: String) {
        if isTalking(code) {
            m.stopListening()
            talking = nil
            return
        }
        talking = code
        m.lang = code                       // nur diese Sprache erkennen
        if m.paused { m.setPaused(false) }
        if !m.active { m.startListening() }
    }

    // Die obere Hälfte ist gedreht: nur Text und schlichte Knöpfe wie in der Partner-Ansicht. AppKit-Steuerelemente
    // (Textfeld, Rollbereich, Rahmen-Knöpfe) drehen auf dem Mac nicht zuverlässig mit.
    @ViewBuilder private func half(_ code: String, answers: Bool) -> some View {
        let lines = ConversationMode.halfLines(m.conversationLines, lang: code, limit: 3)
        let on = isTalking(code)
        VStack(spacing: 8) {
            Text(Langs.label(code)).font(.headline).foregroundStyle(.secondary)
                .accessibilityAddTraits(.isHeader)
            VStack(spacing: 6) {
                if lines.isEmpty {
                    Text(CvT.t("empty")).font(.title3).foregroundStyle(.secondary)
                }
                ForEach(Array(lines.enumerated()), id: \.offset) { i, s in
                    let newest = i == lines.count - 1
                    Text(s)
                        .font(.system(size: newest ? 34 : 17, weight: newest ? Font.Weight.bold : Font.Weight.regular))
                        .foregroundStyle(newest ? Color.primary : Color.secondary)
                        .multilineTextAlignment(.center)
                        .lineLimit(newest ? 6 : 2)
                        .minimumScaleFactor(0.4)
                        .frame(maxWidth: .infinity)
                        .layoutPriority(newest ? 1 : 0)
                }
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottom)
            .clipped()
            if on {
                Text(m.engineReady ? ConversationMode.yourTurn(code) : CvT.t("loading"))
                    .font(.title3.weight(.semibold)).foregroundStyle(LangStyle.warning)
                    .multilineTextAlignment(.center)
            }
            if answers { answerCards }
            key(on ? CvT.t("stop") : CvT.t("talk"), icon: on ? "stop.circle.fill" : "mic.circle.fill",
                fill: on ? Color.red : Color.accentColor, text: Color.white) { turn(code) }
                .accessibilityLabel(Langs.name(code) + ": " + (on ? CvT.t("stop") : CvT.t("talk")))
        }
        .padding(14)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
    }

    private func key(_ title: String, icon: String? = nil, fill: Color = Color.secondary.opacity(0.18),
                     text: Color = Color.primary, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            HStack(spacing: 6) {
                if let icon { Image(systemName: icon) }
                Text(title).lineLimit(2).minimumScaleFactor(0.6)
            }
            .font(.title3.weight(.semibold))
            .foregroundStyle(text)
            .frame(maxWidth: .infinity, minHeight: 36)
            .background(fill, in: RoundedRectangle(cornerRadius: 10))
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
    }

    private var answerCards: some View {
        VStack(spacing: 6) {
            HStack(spacing: 8) {
                ForEach([ConversationMode.Answer.yes, .no, .dontKnow], id: \.rawValue) { a in
                    key(ConversationMode.text(a, m.partnerLang)) {
                        m.answerCard(theirs: ConversationMode.text(a, m.partnerLang), mine: ConversationMode.text(a, m.mineLang))
                    }
                }
                key(ConversationMode.text(.number, m.partnerLang), icon: "number") { showPad.toggle(); number = "" }
            }
            if showPad { numberPad }
        }
    }

    private var numberPad: some View {
        VStack(spacing: 4) {
            Text(number.isEmpty ? " " : number).font(.title.monospacedDigit().weight(.bold))
                .accessibilityLabel(CvT.t("number_field") + " " + number)
            ForEach([["1", "2", "3", "4", "5", "6"], ["7", "8", "9", "0", ".", "⌫"]], id: \.self) { row in
                HStack(spacing: 4) {
                    ForEach(row, id: \.self) { c in
                        key(c) {
                            if c == "⌫" { number = String(number.dropLast()) } else if number.count < 15 { number += c }
                        }
                    }
                }
            }
            key(CvT.t("number_say"), icon: "arrow.up.circle.fill", action: sendNumber)
                .disabled(ConversationMode.number(number) == nil)
        }
    }

    private func sendNumber() {
        guard let n = ConversationMode.number(number) else { return }
        number = ""
        showPad = false
        m.answerCard(theirs: n, mine: n)
    }
}
