// Menu bar app that runs assistant.py in the background. Built and installed by install.sh.
import AppKit
import AVFoundation
import ServiceManagement

let home = FileManager.default.homeDirectoryForCurrentUser
let engine = home.appendingPathComponent("Library/Application Support/Hey Claude")
let logFile = home.appendingPathComponent("Library/Logs/Hey Claude.log")

func setting<T>(_ name: String, _ fallback: T) -> T {      // assistant.py holds the same defaults
    guard let d = try? Data(contentsOf: engine.appendingPathComponent("settings.json")),
          let all = try? JSONSerialization.jsonObject(with: d) as? [String: Any] else { return fallback }
    return all[name] as? T ?? fallback
}

final class App: NSObject, NSApplicationDelegate, NSMenuDelegate {
    let bar = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)
    let status = NSMenuItem(title: "", action: nil, keyEquivalent: "")
    let note = NSMenuItem(title: "", action: #selector(fixNote), keyEquivalent: "")
    let toggle = NSMenuItem(title: "", action: #selector(startOrStop), keyEquivalent: "s")
    let usage = NSMenuItem(title: "", action: nil, keyEquivalent: "")
    let phrase = NSMenuItem(title: "Change Wake Phrase…", action: #selector(changePhrase), keyEquivalent: "")
    let login = NSMenuItem(title: "Start at Login", action: #selector(toggleLogin), keyEquivalent: "")

    var child: Process?
    var childInput: Pipe?
    var log: FileHandle?
    var wanted = false          // the user wants it running
    var failures = 0
    var launched = Date()
    var learning = false        // a new wake phrase is being tried out
    var state = "stopped" { didSet { show() } }
    var warning: String? { didSet { show() } }

    func applicationDidFinishLaunching(_ n: Notification) {
        let menu = NSMenu()
        menu.delegate = self
        menu.autoenablesItems = false
        status.isEnabled = false; usage.isEnabled = false
        let logItem = NSMenuItem(title: "Show What It Heard", action: #selector(openLog), keyEquivalent: "")
        let quit = NSMenuItem(title: "Quit Hey Claude", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        for i in [status, note, .separator(), toggle, .separator(), usage, logItem, phrase, login, .separator(), quit] { menu.addItem(i) }
        for i in [note, toggle, logItem, phrase, login] { i.target = self }
        bar.menu = menu
        NSWorkspace.shared.notificationCenter.addObserver(self, selector: #selector(wokeUp), name: NSWorkspace.didWakeNotification, object: nil)
        if !UserDefaults.standard.bool(forKey: "loginSetUp") {      // once, so switching it off sticks
            do { try SMAppService.mainApp.register(); UserDefaults.standard.set(true, forKey: "loginSetUp") }
            catch { NSLog("start at login failed: \(error)") }
        }
        start()
    }

    func applicationWillTerminate(_ n: Notification) { wanted = false; child?.terminate() }

    // MARK: running the assistant

    func start() {
        wanted = true; failures = 0; warning = nil; state = "starting"
        AVCaptureDevice.requestAccess(for: .audio) { ok in
            DispatchQueue.main.async {
                guard self.wanted else { return }
                if ok { self.launch() } else { self.wanted = false; self.state = "nomic" }
            }
        }
    }

    func stop() {
        wanted = false
        if let c = child { state = "stopping"; c.terminate() } else { state = "stopped" }
    }

    func launch() {
        guard wanted, child == nil else { return }
        let p = Process(), out = Pipe(), input = Pipe()
        // -s keeps the Mac awake only while it is plugged in, so it doesn't drain the battery
        p.executableURL = URL(fileURLWithPath: "/usr/bin/caffeinate")
        p.arguments = ["-s", engine.appendingPathComponent(".venv/bin/python").path, "-u", "assistant.py", "--app"]
        p.currentDirectoryURL = engine
        var env = ProcessInfo.processInfo.environment
        env["PATH"] = "\(home.path)/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
        p.environment = env
        p.standardOutput = out; p.standardError = out; p.standardInput = input
        FileManager.default.createFile(atPath: logFile.path, contents: nil, attributes: [.posixPermissions: 0o600])
        log = try? FileHandle(forWritingTo: logFile)
        var pending = Data()
        out.fileHandleForReading.readabilityHandler = { h in
            let d = h.availableData
            if d.isEmpty { h.readabilityHandler = nil; return }
            DispatchQueue.main.async {
                pending.append(d)
                while let end = pending.firstIndex(of: 10) {
                    self.heard(String(decoding: pending[pending.startIndex..<end], as: UTF8.self))
                    pending.removeSubrange(pending.startIndex...end)
                }
            }
        }
        p.terminationHandler = { p in DispatchQueue.main.async { self.ended(p.terminationStatus) } }
        do { try p.run(); child = p; childInput = input; launched = Date(); state = "starting" }
        catch { wanted = false; warning = error.localizedDescription; state = "failed" }
    }

    func heard(_ line: String) {
        if line.hasPrefix("@") {
            if wanted { state = String(line.dropFirst()) }
            return
        }
        if line.contains("[ctranslate2]") { return }
        if line.hasPrefix("! ") { warning = String(line.dropFirst(2)) }
        log?.write(Data((line + "\n").utf8))
    }

    func ended(_ code: Int32) {
        child = nil; childInput = nil
        if learning { return }
        guard wanted else { state = "stopped"; return }
        if code == 4 { wanted = false; state = "failed"; return }       // another copy is running
        failures = Date().timeIntervalSince(launched) < 60 ? failures + 1 : 1
        if failures > 3 { wanted = false; state = "failed"; return }
        state = "starting"
        DispatchQueue.main.asyncAfter(deadline: .now() + 2) { self.warning = nil; self.launch() }
    }

    @objc func wokeUp() { if wanted, !learning { failures = 0; child?.terminate() } }    // ended() starts it again

    // MARK: menu

    func show() {
        let titles = ["listening": "Listening for “\(setting("wake_phrase", "Hey Claude"))”", "searching": "Searching the web…", "learning": "Learning your phrase…", "awake": "Yes? Ask your question", "thinking": "Asking Claude…",
                      "speaking": "Speaking…", "starting": "Starting…", "stopping": "Stopping…", "stopped": "Stopped",
                      "nomic": "Needs microphone access", "failed": "Couldn’t start"]
        status.title = titles[state] ?? state
        let busy = ["awake", "thinking", "searching", "speaking"].contains(state)
        let on = busy || state == "listening" || state == "starting"
        toggle.title = wanted ? "Stop" : "Start"
        toggle.isEnabled = !learning; phrase.isEnabled = !learning
        note.title = state == "nomic" ? "Open Microphone Settings…" : (warning ?? "")
        note.isHidden = note.title.isEmpty
        let image = NSImage(systemSymbolName: on ? "waveform" : "waveform.slash", accessibilityDescription: "Hey Claude: \(status.title)")
            ?? NSImage(systemSymbolName: "waveform", accessibilityDescription: "Hey Claude")
        if busy {       // Claude's orange while it is dealing with you
            let orange = image?.withSymbolConfiguration(.init(paletteColors: [NSColor(red: 0.85, green: 0.47, blue: 0.34, alpha: 1)]))
            orange?.isTemplate = false
            bar.button?.image = orange
        } else { image?.isTemplate = true; bar.button?.image = image }
        bar.button?.appearsDisabled = !on
        bar.button?.toolTip = "Hey Claude: \(status.title)"
    }

    func menuNeedsUpdate(_ menu: NSMenu) {
        let day = DateFormatter(); day.locale = Locale(identifier: "en_US_POSIX"); day.dateFormat = "yyyy-MM-dd"
        let today = day.string(from: Date())
        let rows = (try? String(contentsOf: engine.appendingPathComponent("usage.csv"), encoding: .utf8)) ?? ""
        let asked = rows.split(whereSeparator: \.isNewline).filter { $0.hasPrefix(today) }.count
        usage.title = "Questions Today: \(asked) of \(setting("daily_limit", 150))"
        login.state = SMAppService.mainApp.status == .enabled ? .on : .off
        show()
    }

    @objc func changePhrase() {
        let ask = NSAlert(), field = NSTextField(frame: NSRect(x: 0, y: 0, width: 240, height: 24))
        ask.messageText = "What should wake Claude?"
        ask.informativeText = "Two or three words work best, such as “Hey Nova”. “Hey Claude” responds fastest. It takes about half a minute to learn a new phrase."
        field.stringValue = setting("wake_phrase", "Hey Claude")
        ask.accessoryView = field
        ask.addButton(withTitle: "Change"); ask.addButton(withTitle: "Cancel")
        ask.window.initialFirstResponder = field
        NSApp.activate(ignoringOtherApps: true)
        guard ask.runModal() == .alertFirstButtonReturn, !field.stringValue.trimmingCharacters(in: .whitespaces).isEmpty else { return }
        learn(field.stringValue)
    }

    func learn(_ words: String) {
        learning = true; warning = nil; state = "learning"
        child?.terminate()
        let p = Process(), out = Pipe()
        p.executableURL = engine.appendingPathComponent(".venv/bin/python")
        p.arguments = ["-u", "assistant.py", "--set-wake=\(words)"]
        p.currentDirectoryURL = engine
        p.standardOutput = out; p.standardError = out
        DispatchQueue.global().async {
            var said = "Couldn’t start"
            if (try? p.run()) != nil {
                let text = String(decoding: out.fileHandleForReading.readDataToEndOfFile(), as: UTF8.self)
                p.waitUntilExit()
                said = text.split(separator: "\n").last(where: { $0.hasPrefix("! ") || $0.hasPrefix("Wake phrase set") }).map(String.init) ?? "Something went wrong"
            }
            DispatchQueue.main.async { self.learned(p.terminationStatus == 0, said) }
        }
    }

    func learned(_ ok: Bool, _ said: String) {
        learning = false
        if wanted { start() } else { state = "stopped" }
        let done = NSAlert()
        done.messageText = ok ? "Wake phrase changed" : "Wake phrase not changed"
        done.informativeText = said.hasPrefix("! ") ? String(said.dropFirst(2)) : said
        NSApp.activate(ignoringOtherApps: true)
        done.runModal()
    }

    @objc func startOrStop() { wanted ? stop() : start() }
    @objc func openLog() { NSWorkspace.shared.open(logFile) }
    @objc func fixNote() {
        if state == "nomic" { NSWorkspace.shared.open(URL(string: "x-apple.systempreferences:com.apple.preference.security?Privacy_Microphone")!) }
        else { openLog() }
    }
    @objc func toggleLogin() {
        do {
            if SMAppService.mainApp.status == .enabled { try SMAppService.mainApp.unregister() } else { try SMAppService.mainApp.register() }
        } catch { SMAppService.openSystemSettingsLoginItems() }
    }
}

if CommandLine.arguments.contains("--forget") {     // used by install.sh --uninstall
    try? SMAppService.mainApp.unregister()
    exit(0)
}
let app = NSApplication.shared
let delegate = App()
app.delegate = delegate
app.setActivationPolicy(.accessory)
app.run()
