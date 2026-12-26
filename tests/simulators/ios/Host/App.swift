import SwiftUI
import WebKit
// temporary control: counts touches in a plain view (top) and in a plain web view (bottom)
final class Log: ObservableObject { static let it = Log(); @Published var native = ""; @Published var web = "" }
final class Pad: UIView {
  override func touchesBegan(_ t: Set<UITouch>, with e: UIEvent?) { for x in t { Log.it.native += "down\(Int(x.timestamp * 1000) % 100000)/\(x.tapCount) " } }
  override func touchesEnded(_ t: Set<UITouch>, with e: UIEvent?) { for x in t { Log.it.native += "up\(Int(x.timestamp * 1000) % 100000) " } }
  override func touchesCancelled(_ t: Set<UITouch>, with e: UIEvent?) { Log.it.native += "cancel " }
}
struct PadView: UIViewRepresentable { func makeUIView(context: Context) -> Pad { let p = Pad(); p.backgroundColor = .orange; return p }; func updateUIView(_ v: Pad, context: Context) {} }
final class Hear: NSObject, WKScriptMessageHandler { func userContentController(_ c: WKUserContentController, didReceive m: WKScriptMessage) { Log.it.web += "\(m.body) " } }
struct Web: UIViewRepresentable {
  func makeUIView(context: Context) -> WKWebView {
    let c = WKWebViewConfiguration(); c.userContentController.add(Hear(), name: "log")
    let w = WKWebView(frame: .zero, configuration: c)
    w.loadHTMLString("<meta name=viewport content='width=device-width,initial-scale=1'><body style='margin:0;background:#8cf;height:200px;touch-action:none'><script>for(const t of ['touchstart','touchend','pointerdown','pointerup','click','dblclick'])addEventListener(t,e=>{webkit.messageHandlers.log.postMessage(t+Math.round(e.timeStamp)%100000);if(t.startsWith('touch'))e.preventDefault()},{passive:false})</script>", baseURL: nil)
    return w
  }
  func updateUIView(_ v: WKWebView, context: Context) {}
}
struct Main: View { @ObservedObject var log = Log.it
  var body: some View { VStack(spacing: 0) { PadView().frame(height: 200); Web().frame(height: 200); Text("n:" + log.native).accessibilityIdentifier("native").font(.caption2); Text("w:" + log.web).accessibilityIdentifier("web").font(.caption2); Spacer() }.ignoresSafeArea() } }
@main struct HostApp: App { var body: some Scene { WindowGroup { Main() } } }
