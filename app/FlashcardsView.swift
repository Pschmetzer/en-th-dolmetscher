// FlashcardsView.swift – Karteikarten im Lern-Fenster (Leitner wie auf dem iPhone). Karten entstehen nur auf Knopfdruck
// und liegen in learn.json im Ordner der App.
import SwiftUI

struct FlashcardsView: View {
    @EnvironmentObject var m: EngineModel
    @ObservedObject private var sensitive = SensitiveSession.shared
    @State private var deck = LeitnerDeck()
    @State private var broken: String?
    @State private var message = ""
    @State private var revealed = false
    @State private var confirmDelete = false
    @State private var now = Date()

    private static let url = Paths.support.appendingPathComponent("learn.json")
    private var blocked: Bool { m.privateMode || sensitive.active }
    private var card: LeitnerCard? { deck.due(now: now).first }

    var body: some View {
        VStack(spacing: 10) {
            if let broken {
                Text(CvT.f("broken", broken)).foregroundStyle(LangStyle.warning).textSelection(.enabled)
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
            } else {
                let c = deck.counts
                Text(CvT.f("boxes", c[0], c[1], c[2], c[3], c[4])).font(.caption).foregroundStyle(.secondary)
                if let card { face(card) } else {
                    Text(CvT.t(deck.cards.isEmpty ? "none" : "done"))
                        .foregroundStyle(.secondary).multilineTextAlignment(.center)
                        .frame(maxWidth: .infinity, maxHeight: .infinity)
                }
                if blocked { Text(CvT.t("private")).font(.caption).foregroundStyle(.secondary) }
                if !message.isEmpty { Text(message).font(.caption).foregroundStyle(.secondary) }
                HStack {
                    Button(CvT.t("add")) { add() }.disabled(blocked || m.items.isEmpty)
                    Spacer()
                    Button(CvT.t("delete_all"), role: .destructive) { confirmDelete = true }.disabled(deck.cards.isEmpty)
                }
            }
        }
        .onAppear(perform: load)
        .confirmationDialog(CvT.t("delete_all_ask"), isPresented: $confirmDelete) {
            Button(CvT.t("delete_all"), role: .destructive) { deck = LeitnerDeck(); revealed = false; message = ""; save() }
            Button(CvT.t("cancel"), role: .cancel) {}
        }
    }

    private func face(_ card: LeitnerCard) -> some View {
        VStack(spacing: 12) {
            Text(CvT.f("due", deck.due(now: now).count)).font(.caption).foregroundStyle(.secondary)
            ScrollView {
                VStack(spacing: 14) {
                    Text(card.front).font(.title2.weight(.semibold)).multilineTextAlignment(.center)
                    if revealed {
                        Divider()
                        Text(card.back).font(.largeTitle.bold()).multilineTextAlignment(.center).textSelection(.enabled)
                            .accessibilityLabel(Text(a11yAttributed([(card.back, card.backLang)])))
                    }
                }
                .frame(maxWidth: .infinity).padding(16)
            }
            .background(Color.secondary.opacity(0.1), in: RoundedRectangle(cornerRadius: 12))
            HStack {
                if revealed {
                    Button(CvT.t("again")) { grade(card, false) }.keyboardShortcut("1", modifiers: [])
                    Button(CvT.t("knew")) { grade(card, true) }.keyboardShortcut("3", modifiers: []).buttonStyle(.borderedProminent)
                    Button { m.replay(Utterance(lang: card.frontLang, to: card.backLang, text: card.front, out: card.back)) } label: {
                        Image(systemName: "speaker.wave.2.fill")
                    }
                    .help(CvT.t("speak")).accessibilityLabel(CvT.t("speak"))
                } else {
                    Button(CvT.t("show")) { revealed = true }.keyboardShortcut(.space, modifiers: []).buttonStyle(.borderedProminent)
                }
                Spacer()
                Button(role: .destructive) { deck.remove(card.id); revealed = false; save() } label: { Image(systemName: "trash") }
                    .help(CvT.t("delete")).accessibilityLabel(CvT.t("delete"))
            }
        }
    }

    private func load() {
        now = Date(); revealed = false
        do { deck = try LeitnerDeck.load(Self.url); broken = nil }
        catch { broken = Self.url.path }
    }

    private func save() {
        guard broken == nil else { return }
        do { try deck.save(Self.url) } catch { message = CvT.t("save_failed") }
    }

    private func add() {
        guard !blocked, broken == nil else { return }
        now = Date()
        let lines = m.items.filter { !$0.pending && $0.source != "card" }
            .map { ConversationMode.Line(lang: $0.lang, to: $0.to, text: $0.text, out: $0.out, translated: $0.translated) }
        message = CvT.f("added", deck.add(lines, mine: m.mineLang, partner: m.partnerLang, now: now))
        save()
    }

    private func grade(_ card: LeitnerCard, _ knew: Bool) {
        now = Date()
        deck.answer(card.id, knew: knew, now: now)
        revealed = false
        save()
    }
}
