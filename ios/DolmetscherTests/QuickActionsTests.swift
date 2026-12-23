import WidgetKit
import XCTest
@testable import Dolmetscher

/// Schnellzugriff-Widget und „Noch einmal vorlesen“ in der Live-Aktivität.
final class QuickActionsTests: XCTestCase {
    func testSmallWidgetShowsFourActionsMediumAll() {
        XCTAssertEqual(QuickAction.shown(for: .systemSmall), [.listen, .again, .swap, .emergency])
        XCTAssertEqual(QuickAction.shown(for: .systemMedium), QuickAction.allCases)
    }

    func testEveryActionHasTextInAllLanguages() {
        for action in QuickAction.allCases {
            for lang in WidgetTexts.languages {
                XCTAssertFalse((WidgetTexts.table[action.textKey]?[lang] ?? "").isEmpty, "\(action.textKey) \(lang)")
            }
        }
    }

    func testRepeatButtonOnlyWithVisibleSentence() {
        var state = ListeningActivityAttributes.ContentState(
            status: .listening, statusText: "", source: "Hello", translation: "สวัสดี", srcFlag: "", dstFlag: "")
        XCTAssertTrue(RepeatButton.isShown(state))
        state.hidden = true
        XCTAssertFalse(RepeatButton.isShown(state))
        state.hidden = nil
        state.translation = ""
        XCTAssertFalse(RepeatButton.isShown(state))
    }
}
