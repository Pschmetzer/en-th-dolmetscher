// QuickPhrases.swift – Widget mit bis zu vier Satzbuch-Sätzen: Antippen öffnet die App, die den Satz vorliest.
// Die Auswahl kommt aus dem eingebauten Satzbuch (phrases.json liegt auch in der Erweiterung), eingestellt über
// App Intents – ohne App Group, daher weder Favoriten noch Verlauf der App (Datenschutz: keine Gesprächsinhalte).
import AppIntents
import SwiftUI
import WidgetKit

struct PhraseEntity: AppEntity {
    static let typeDisplayRepresentation: TypeDisplayRepresentation = "Phrase"
    static let defaultQuery = PhraseQuery()

    var id: String
    var gloss: String
    var thai: String

    init(_ r: PhraseRecord) {
        id = r.en
        gloss = PhraseData.gloss(r, ui: WidgetTexts.lang)
        thai = PhraseData.fill(r.th, female: false)
    }

    var displayRepresentation: DisplayRepresentation {
        DisplayRepresentation(title: "\(gloss)", subtitle: "\(thai)")
    }
}

struct PhraseQuery: EntityStringQuery {
    func entities(for identifiers: [String]) async throws -> [PhraseEntity] {
        identifiers.compactMap { id in PhraseData.all.first { $0.en == id }.map(PhraseEntity.init) }
    }

    func entities(matching string: String) async throws -> [PhraseEntity] {
        PhraseData.all.filter {
            $0.en.localizedCaseInsensitiveContains(string) || ($0.de ?? "").localizedCaseInsensitiveContains(string) || $0.th.contains(string)
        }.map(PhraseEntity.init)
    }

    func suggestedEntities() async throws -> [PhraseEntity] { PhraseData.all.map(PhraseEntity.init) }
}

/// Woher die Sätze kommen: selbst gewählte oder eine Kategorie des eingebauten Satzbuchs (rotiert stündlich).
/// Bewusst nie die Favoriten oder der Verlauf der App: das Widget liegt auf dem Sperr- und Home-Bildschirm und es
/// gibt keine App Group, also gelangen keine Gesprächsinhalte dorthin.
enum PhraseSource: String, AppEnum {
    case chosen, basics, food, transport, shopping, numbers, money, hotel, health, temple

    static let typeDisplayRepresentation: TypeDisplayRepresentation = "Source"
    static let caseDisplayRepresentations: [PhraseSource: DisplayRepresentation] = [
        .chosen: "My choice",
        .basics: "Basics",
        .food: "Food",
        .transport: "Transport",
        .shopping: "Shopping",
        .numbers: "Numbers and time",
        .money: "Money",
        .hotel: "Hotel",
        .health: "Health",
        .temple: "Temple",
    ]

    var category: String? { self == .chosen ? nil : rawValue }
}

struct QuickPhrasesConfig: WidgetConfigurationIntent {
    static let title: LocalizedStringResource = "Quick phrases"

    @Parameter(title: "Source", default: .chosen)
    var source: PhraseSource

    @Parameter(title: "Phrases", size: [.systemSmall: 2, .systemMedium: 4, .systemLarge: 6])
    var phrases: [PhraseEntity]?

    @Parameter(title: "Female polite form (ค่ะ)", default: false)
    var female: Bool
}

struct QuickPhrasesProvider: AppIntentTimelineProvider {
    func placeholder(in context: Context) -> QuickPhrasesEntry { .make(ids: [], female: false) }

    func snapshot(for config: QuickPhrasesConfig, in context: Context) async -> QuickPhrasesEntry {
        .make(ids: config.phrases?.map(\.id) ?? [], category: config.source.category, female: config.female)
    }

    func timeline(for config: QuickPhrasesConfig, in context: Context) async -> Timeline<QuickPhrasesEntry> {
        QuickPhrasesEntry.timeline(ids: config.phrases?.map(\.id) ?? [], category: config.source.category, female: config.female)
    }
}

struct QuickPhrasesWidget: Widget {
    var body: some WidgetConfiguration {
        AppIntentConfiguration(kind: "QuickPhrases", intent: QuickPhrasesConfig.self, provider: QuickPhrasesProvider()) { entry in
            QuickPhrasesFamilyView(entry: entry)
                .containerBackground(.fill.tertiary, for: .widget)
        }
        .configurationDisplayName(WidgetTexts.text("w_phrases"))
        .description(WidgetTexts.text("w_phrases_d"))
        .supportedFamilies([.systemSmall, .systemMedium, .systemLarge, .accessoryRectangular, .accessoryInline, .accessoryCircular])
    }
}


/// Liest die Widget-Größe aus der Umgebung (die geteilte Ansicht bekommt sie als Wert – so lässt sie sich
/// auch in der App für Screenshots zeigen).
struct QuickPhrasesFamilyView: View {
    @Environment(\.widgetFamily) private var family
    let entry: QuickPhrasesEntry
    var body: some View { QuickPhrasesView(entry: entry, family: family) }
}

/// Steuerelement „Satz sagen“: ein selbst gewählter Satz des Satzbuchs auf Kontrollzentrum, Sperrbildschirm oder
/// Aktionstaste.
struct SayPhraseControlConfig: ControlConfigurationIntent {
    static let title: LocalizedStringResource = "Say phrase"

    @Parameter(title: "Phrase")
    var phrase: PhraseEntity?
}

struct SayPhraseControl: ControlWidget {
    struct Provider: AppIntentControlValueProvider {
        func previewValue(configuration: SayPhraseControlConfig) -> PhraseItem { Self.item(configuration) }
        func currentValue(configuration: SayPhraseControlConfig) async throws -> PhraseItem { Self.item(configuration) }

        /// Ohne Auswahl (oder mit veralteter Kennung) gilt der erste Standardsatz.
        private static func item(_ config: SayPhraseControlConfig) -> PhraseItem {
            let ids = config.phrase.map { [$0.id] } ?? []
            return QuickPhrasesEntry.make(ids: ids, female: false).items.first
                ?? PhraseItem(id: "", gloss: WidgetTexts.text("w_empty"), thai: "")
        }
    }

    var body: some ControlWidgetConfiguration {
        AppIntentControlConfiguration(kind: "io.github.dolmetscher.phrase", provider: Provider()) { item in
            ControlWidgetButton(action: SayPhraseIntent(phraseID: item.id)) {
                Label(item.gloss, systemImage: "text.bubble")
            }
        }
        .displayName(LocalizedStringResource(stringLiteral: WidgetTexts.text("w_say")))
        .description(LocalizedStringResource(stringLiteral: WidgetTexts.text("w_say_d")))
    }
}

/// Widget „Schnellzugriff“: die Aktionen der Steuerelemente als Knöpfe auf dem Home-Bildschirm.
struct QuickActionsWidget: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "QuickActions", provider: QuickActionsProvider()) { _ in
            QuickActionsFamilyView()
                .containerBackground(.fill.tertiary, for: .widget)
        }
        .configurationDisplayName(WidgetTexts.text("w_actions"))
        .description(WidgetTexts.text("w_actions_d"))
        .supportedFamilies([.systemSmall, .systemMedium])
    }
}

struct QuickActionsEntry: TimelineEntry { var date = Date() }

/// Die Knöpfe ändern sich nie: ein einziger Eintrag genügt.
struct QuickActionsProvider: TimelineProvider {
    func placeholder(in context: Context) -> QuickActionsEntry { QuickActionsEntry() }
    func getSnapshot(in context: Context, completion: @escaping (QuickActionsEntry) -> Void) { completion(QuickActionsEntry()) }
    func getTimeline(in context: Context, completion: @escaping (Timeline<QuickActionsEntry>) -> Void) {
        completion(Timeline(entries: [QuickActionsEntry()], policy: .never))
    }
}

struct QuickActionsFamilyView: View {
    @Environment(\.widgetFamily) private var family
    var body: some View { QuickActionsView(family: family) }
}
