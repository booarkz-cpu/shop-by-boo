import XCTest

/// UI tests of the customer app in the demo mode of the debug build (fixed data, no network).
final class VpnShopUserUITests: XCTestCase {
    @MainActor
    private func launch(_ tab: String = "vpn") -> XCUIApplication {
        let app = XCUIApplication()
        app.launchArguments = ["-CorgiDemo", "-CorgiTab", tab, "-shop_lang", "ru"]
        app.launch()
        return app
    }

    override func setUp() { continueAfterFailure = false }

    @MainActor
    private func assertPowerButton(
        _ button: XCUIElement,
        label: String,
        file: StaticString = #filePath,
        line: UInt = #line
    ) {
        let predicate = NSPredicate(format: "exists == true AND hittable == true AND label == %@", label)
        let ready = XCTNSPredicateExpectation(predicate: predicate, object: button)
        XCTAssertEqual(
            XCTWaiter.wait(for: [ready], timeout: 15), .completed,
            "Expected the VPN power button to be hittable with label «\(label)»",
            file: file, line: line
        )
    }

    @MainActor
    func testVpnScreenShowsConnectAndPlan() {
        let app = launch()
        assertPowerButton(app.buttons["vpn-power-button"], label: "Подключить")
        XCTAssertTrue(
            app.staticTexts["Премиум · 12 месяцев"].waitForExistence(timeout: 10),
            "Expected the active demo plan on the VPN screen"
        )
    }

    @MainActor
    func testConnectTogglesTheStatus() {
        let app = launch()
        XCTAssertTrue(app.staticTexts["VPN отключён"].waitForExistence(timeout: 10))
        let power = app.buttons["vpn-power-button"]
        assertPowerButton(power, label: "Подключить")
        power.tap()
        XCTAssertTrue(app.staticTexts["VPN подключён"].waitForExistence(timeout: 15))
        assertPowerButton(power, label: "Отключить")
        power.tap()
        XCTAssertTrue(app.staticTexts["VPN отключён"].waitForExistence(timeout: 15))
        assertPowerButton(power, label: "Подключить")
    }

    @MainActor
    func testPremiumShowsPlans() {
        let app = launch("premium")
        XCTAssertTrue(app.staticTexts["12 месяцев"].waitForExistence(timeout: 10))
    }

    @MainActor
    func testGiveaways() {
        let app = launch("giveaways")
        XCTAssertTrue(app.staticTexts["Новогоднее колесо"].waitForExistence(timeout: 10))
    }
}
