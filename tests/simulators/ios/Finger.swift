import XCTest

// Asks run.mjs what to touch, touches it, and asks again. Points are screen points.
final class Finger: XCTestCase {
    func ask(_ said: String) -> [String: Any]? {
        var r = URLRequest(url: URL(string: "http://localhost:8082/")!)
        r.httpMethod = "POST"; r.httpBody = said.data(using: .utf8); r.timeoutInterval = 30
        var out: [String: Any]?
        let done = DispatchSemaphore(value: 0)
        URLSession.shared.dataTask(with: r) { d, _, _ in
            if let d { out = (try? JSONSerialization.jsonObject(with: d)) as? [String: Any] }
            done.signal()
        }.resume()
        done.wait()
        return out
    }

    func testControl() {
        let app = XCUIApplication(bundleIdentifier: "dev.owlgrove.Host"); app.launch(); Thread.sleep(forTimeInterval: 4)
        let glass = XCUIApplication(bundleIdentifier: "com.apple.springboard").coordinate(withNormalizedOffset: .zero)
        var n = app.staticTexts["native"].label, w = app.staticTexts["web"].label
        for (name, y) in [("native", 120.0), ("web", 300.0)] {
            for gap in [-1.0, 0.03, 0.08, 0.12, 0.2, 0.3] { for dx in [0.0, 12.0] {
                if gap < 0 { glass.withOffset(CGVector(dx: 180 + dx, dy: y)).doubleTap() } else { TwoTaps.at(CGPoint(x: 180, y: y), gap: gap, dx: dx) }
                Thread.sleep(forTimeInterval: 1.2)
                let n2 = app.staticTexts["native"].label, w2 = app.staticTexts["web"].label
                print("CONTROL", name, gap < 0 ? "doubleTap()" : "gap \(gap)", "dx \(dx)", "| native:", n2.dropFirst(n.count), "| web:", w2.dropFirst(w.count))
                n = n2; w = w2
            } }
        }
    }

    func testTouch() {
        // the glass belongs to the system, so a point there is a point on the screen, whatever app is in front
        let glass = XCUIApplication(bundleIdentifier: "com.apple.springboard").coordinate(withNormalizedOffset: .zero)
        XCUIApplication(bundleIdentifier: "com.apple.mobilesafari").activate()
        var said = "ready", misses = 0
        while misses < 20 {
            guard let m = ask(said) else { misses += 1; Thread.sleep(forTimeInterval: 1); continue }
            misses = 0
            if m["stop"] != nil { return }
            said = "waiting"
            guard let x = m["x"] as? Double, let y = m["y"] as? Double else { continue }
            let p = glass.withOffset(CGVector(dx: x, dy: y))
            if let hold = m["hold"] as? Double { p.press(forDuration: hold) } else if m["times"] as? Double == 2 { TwoTaps.at(CGPoint(x: x, y: y), gap: m["gap"] as? Double ?? 0.12, dx: 0) } else { p.tap() }
            said = "done"
        }
    }
}
