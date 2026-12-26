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

    func testTouch() {
        // the glass belongs to the system, so a point there is a point on the screen, whatever app is in front
        let glass = XCUIApplication(bundleIdentifier: "com.apple.springboard").coordinate(withNormalizedOffset: .zero)
        let inApp = ProcessInfo.processInfo.environment["PLAY_IN"] == "app"
        let app = XCUIApplication(bundleIdentifier: inApp ? "dev.owlgrove.Host" : "com.apple.mobilesafari")
        if inApp { app.launch() } else { app.activate() }
        var said = "ready", misses = 0
        while misses < 20 {
            guard let m = ask(said) else { misses += 1; Thread.sleep(forTimeInterval: 1); continue }
            misses = 0
            if m["stop"] != nil { return }
            said = "waiting"
            guard let x = m["x"] as? Double, let y = m["y"] as? Double else { continue }
            let p = glass.withOffset(CGVector(dx: x, dy: y))
            if let hold = m["hold"] as? Double { p.press(forDuration: hold) } else if m["times"] as? Double == 2 {
                if let gap = m["how"] as? Double { TwoTaps.at(CGPoint(x: x, y: y), gap: gap); said = "done"; continue } // PROBE
                switch m["how"] as? String {
                case "app": app.coordinate(withNormalizedOffset: .zero).withOffset(CGVector(dx: x, dy: y)).doubleTap()
                case "web": let w = app.webViews.firstMatch; w.coordinate(withNormalizedOffset: .zero).withOffset(CGVector(dx: x - w.frame.minX, dy: y - w.frame.minY)).doubleTap()
                default: p.doubleTap()
                }
            } else { p.tap() }
            said = "done"
        }
    }
}
