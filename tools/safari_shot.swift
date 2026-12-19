// Screenshot of a local HTML page as the Safari engine draws it in a window on the screen.
//
// A headless browser and an off-screen WebKit snapshot do not show every Safari defect. Safari leaves out thin
// vertical lines of an SVG picture that is shown through a mask, and it does so only in a window on the screen.
// This tool opens the page in such a window for about three seconds and saves what the screen shows.
//
// Build and run from the repository root, on macOS with the Xcode command line tools:
//   swiftc -O tools/safari_shot.swift -o output/build/safari_shot
//   output/build/safari_shot <page.html> <out.png> [hash] [width] [height]
// hash opens one step of a step-by-step page, such as single-13. The window is 1240 x 700 by default.
// The page may load the files of its own folder.
import Cocoa
import WebKit

let args = CommandLine.arguments
guard args.count >= 3 else {
    print("usage: safari_shot <page.html> <out.png> [hash] [width] [height]")
    exit(2)
}
let page = URL(fileURLWithPath: args[1]).absoluteURL, out = URL(fileURLWithPath: args[2]).absoluteURL
guard FileManager.default.fileExists(atPath: page.path) else {
    print("there is no page at \(page.path)")
    exit(1)
}
let step = args.count > 3 ? args[3] : ""                // not named hash, which every NSObject already has
let width = args.count > 4 ? Double(args[4]) ?? 1240 : 1240
let height = args.count > 5 ? Double(args[5]) ?? 700 : 700

final class Shot: NSObject, WKNavigationDelegate {
    let window = NSWindow(contentRect: NSRect(x: 40, y: 40, width: width, height: height),
                          styleMask: [.borderless], backing: .buffered, defer: false)
    let view = WKWebView(frame: NSRect(x: 0, y: 0, width: width, height: height))

    func open() {
        window.contentView = view
        window.orderFrontRegardless()
        view.navigationDelegate = self
        var url = URLComponents(url: page, resolvingAgainstBaseURL: false)!
        if !step.isEmpty { url.fragment = step }
        view.loadFileURL(url.url!, allowingReadAccessTo: page.deletingLastPathComponent())
        DispatchQueue.main.asyncAfter(deadline: .now() + 20) {                  // never leave a window on the screen
            print("the page did not finish loading within 20 s")
            exit(1)
        }
    }

    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        DispatchQueue.main.asyncAfter(deadline: .now() + 2.5) { self.save() }   // time for the page to draw
    }

    func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
        print("the page did not load: \(error.localizedDescription)")
        exit(1)
    }

    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        print("the page did not load: \(error.localizedDescription)")
        exit(1)
    }

    /// Saves this window as the screen shows it. The current SDK marks CGWindowListCreateImage as unavailable, so it
    /// is looked up by name. A program may capture its own window without the screen recording permission.
    func save() {
        typealias Capture = @convention(c) (CGRect, UInt32, UInt32, UInt32) -> Unmanaged<CGImage>?
        guard let symbol = dlsym(UnsafeMutableRawPointer(bitPattern: -2), "CGWindowListCreateImage") else {
            print("CGWindowListCreateImage is not in this system")
            exit(1)
        }
        let capture = unsafeBitCast(symbol, to: Capture.self)
        // only this window (1 << 3), without its shadow (1) and at the resolution of the screen (8)
        guard let image = capture(.null, 1 << 3, UInt32(window.windowNumber), 1 | 8)?.takeRetainedValue(),
              let png = NSBitmapImageRep(cgImage: image).representation(using: .png, properties: [:]) else {
            print("the window could not be captured")
            exit(1)
        }
        do { try png.write(to: out) } catch {
            print("could not write \(out.path): \(error.localizedDescription)")
            exit(1)
        }
        exit(0)
    }
}

let app = NSApplication.shared
app.setActivationPolicy(.accessory)                     // no Dock icon, and the window does not take the keyboard
let shot = Shot()
shot.open()
app.run()
