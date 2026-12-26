import SwiftUI
import WebKit

struct Game: UIViewRepresentable {
    func makeUIView(context: Context) -> WKWebView {
        let w = WKWebView(); w.load(URLRequest(url: URL(string: "http://localhost:8080/")!)); return w
    }
    func updateUIView(_ v: WKWebView, context: Context) {}
}
@main struct HostApp: App { var body: some Scene { WindowGroup { Game().ignoresSafeArea() } } }
