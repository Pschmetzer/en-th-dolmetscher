import XCTest
@testable import DolmetscherLogic

final class ConversationModeTests: XCTestCase {
    typealias Line = ConversationMode.Line

    private let talk = [
        Line(lang: "en", to: "th", text: "Where is it?", out: "อยู่ที่ไหน", translated: true),
        Line(lang: "th", to: "en", text: "ตรงนั้น", out: "Over there", translated: true),
        Line(lang: "en", to: "th", text: "no translation", out: "", translated: false),
    ]

    func testEachHalfShowsItsOwnLanguage() {
        XCTAssertEqual(ConversationMode.halfLines(talk, lang: "th"), ["อยู่ที่ไหน", "ตรงนั้น"])
        XCTAssertEqual(ConversationMode.halfLines(talk, lang: "en"), ["Where is it?", "Over there", "no translation"])
        XCTAssertEqual(ConversationMode.halfLines(talk, lang: "en", limit: 1), ["no translation"])
    }

    func testAnswerCardsMatchTheIPhoneTexts() throws {
        let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent().appendingPathComponent("../../..")
        let ios = try String(contentsOf: root.appendingPathComponent("ios/Dolmetscher/PartnerPhrases.swift"), encoding: .utf8)
        XCTAssertEqual(ConversationMode.rows.count, 20)
        for (lang, row) in ConversationMode.rows {
            let expected = "\"\(lang)\": [" + row.map { "\"\($0)\"" }.joined(separator: ", ")
            XCTAssertTrue(ios.contains(expected), lang)
        }
    }

    func testUnknownLanguageFallsBackToEnglishAndNumberNeedsADigit() {
        XCTAssertEqual(ConversationMode.text(.dontKnow, "xx"), "I don't know")
        XCTAssertEqual(ConversationMode.number("  250 "), "250")
        XCTAssertNil(ConversationMode.number("abc"))
        XCTAssertNil(ConversationMode.number(""))
    }

    func testLeitnerAddsBothDirectionsOnceAndSchedules() {
        var d = LeitnerDeck()
        let now = Date(timeIntervalSince1970: 1_000_000)
        XCTAssertEqual(d.add(talk, mine: "en", partner: "th", now: now), 2)
        XCTAssertEqual(d.add(talk, mine: "en", partner: "th", now: now), 0)
        XCTAssertEqual(d.cards.map(\.front), ["Where is it?", "Over there"])
        XCTAssertEqual(d.cards.map(\.back), ["อยู่ที่ไหน", "ตรงนั้น"])

        let first = d.cards[0].id
        d.answer(first, knew: true, now: now)
        XCTAssertEqual(d.counts, [1, 1, 0, 0, 0])
        XCTAssertEqual(d.due(now: now).map(\.id), [d.cards[1].id])
        d.answer(first, knew: false, now: now)
        XCTAssertEqual(d.counts, [2, 0, 0, 0, 0])
        d.remove(first)
        XCTAssertEqual(d.cards.count, 1)
    }

    func testLeitnerFileRoundTripAndBrokenFileThrows() throws {
        let dir = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? FileManager.default.removeItem(at: dir) }
        let url = dir.appendingPathComponent("learn.json")
        XCTAssertEqual(try LeitnerDeck.load(url), LeitnerDeck())
        var d = LeitnerDeck()
        d.add(talk, mine: "en", partner: "th", now: Date(timeIntervalSince1970: 1))
        try d.save(url)
        XCTAssertEqual(try LeitnerDeck.load(url), d)
        try Data("{".utf8).write(to: url)
        XCTAssertThrowsError(try LeitnerDeck.load(url))
    }
}
