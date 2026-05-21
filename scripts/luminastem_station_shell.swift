import Darwin
import Dispatch
import Foundation

struct Options {
    var reload: Bool = false
    var frontendPort: Int = 3000
    var healthTimeout: TimeInterval = 30.0
    var backendURL: String? = nil
}

func printUsageAndExit(code: Int32) -> Never {
    let msg = """
Usage:
  swift scripts/luminastem_station_shell.swift [--reload] [--frontend-port <port>] [--health-timeout <seconds>] [--backend-url <url>]

Notes:
  - Streams backend/frontend logs to this terminal.
  - Press Ctrl-C to stop both.
"""
    FileHandle.standardError.write((msg + "\n").data(using: .utf8)!)
    exit(code)
}

func parseOptions(_ args: [String]) -> Options {
    var opt = Options()
    var i = 0
    while i < args.count {
        let a = args[i]
        switch a {
        case "--reload":
            opt.reload = true
        case "--frontend-port":
            guard i + 1 < args.count, let v = Int(args[i + 1]) else {
                printUsageAndExit(code: 2)
            }
            opt.frontendPort = v
            i += 1
        case "--health-timeout":
            guard i + 1 < args.count, let v = Double(args[i + 1]) else {
                printUsageAndExit(code: 2)
            }
            opt.healthTimeout = v
            i += 1
        case "--backend-url":
            guard i + 1 < args.count else {
                printUsageAndExit(code: 2)
            }
            opt.backendURL = args[i + 1]
            i += 1
        case "--help", "-h":
            printUsageAndExit(code: 0)
        default:
            FileHandle.standardError.write(("Unknown arg: \(a)\n").data(using: .utf8)!)
            printUsageAndExit(code: 2)
        }
        i += 1
    }
    return opt
}

func trimTrailingSlashes(_ s: String) -> String {
    var out = s.trimmingCharacters(in: .whitespacesAndNewlines)
    while out.hasSuffix("/") {
        out.removeLast()
    }
    return out
}

func repoRoot() -> URL {
    let scriptURL = URL(fileURLWithPath: #filePath).standardizedFileURL
    return scriptURL.deletingLastPathComponent().deletingLastPathComponent()
}

func resolvePythonExecutable(root: URL) -> String {
    let venv = root.appendingPathComponent(".venv/bin/python").path
    if FileManager.default.isExecutableFile(atPath: venv) {
        return venv
    }
    return "python3"
}

func resolveBackendURL(options: Options) -> String {
    if let explicit = options.backendURL, !explicit.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
        return trimTrailingSlashes(explicit)
    }

    let env = ProcessInfo.processInfo.environment
    if let explicit = env["HAPA_LUMINASTEM_NODE_URL"], !explicit.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
        return trimTrailingSlashes(explicit)
    }

    var host = (env["HAPA_LUMINASTEM_NODE_HOST"] ?? "127.0.0.1").trimmingCharacters(in: .whitespacesAndNewlines)
    if host.isEmpty {
        host = "127.0.0.1"
    }
    if host == "0.0.0.0" || host == "::" {
        host = "127.0.0.1"
    }

    let port = Int(env["HAPA_LUMINASTEM_NODE_PORT"] ?? "8732") ?? 8732
    return "http://\(host):\(port)"
}

func isPIDAlive(_ pid: pid_t) -> Bool {
    if pid <= 1 {
        return false
    }
    return kill(pid, 0) == 0
}

func terminatePID(_ pid: pid_t, graceSeconds: TimeInterval) {
    if pid <= 1 {
        return
    }

    _ = kill(-pid, SIGTERM)
    _ = kill(pid, SIGTERM)

    let deadline = Date().addingTimeInterval(graceSeconds)
    while Date() < deadline {
        if !isPIDAlive(pid) {
            return
        }
        usleep(200_000)
    }

    _ = kill(-pid, SIGKILL)
    _ = kill(pid, SIGKILL)
}

func setProcessGroup(pid: pid_t) {
    if pid > 1 {
        _ = setpgid(pid, pid)
    }
}

func runEnvProcess(argv: [String], cwd: URL, env: [String: String]) throws -> Process {
    let p = Process()
    p.executableURL = URL(fileURLWithPath: "/usr/bin/env")
    p.arguments = argv
    p.currentDirectoryURL = cwd
    p.environment = env
    p.standardOutput = FileHandle.standardOutput
    p.standardError = FileHandle.standardError
    try p.run()
    setProcessGroup(pid: p.processIdentifier)
    return p
}

func httpGetJSON(url: URL, timeoutSeconds: TimeInterval) -> [String: Any]? {
    var request = URLRequest(url: url)
    request.httpMethod = "GET"
    request.timeoutInterval = timeoutSeconds

    let sem = DispatchSemaphore(value: 0)
    var out: [String: Any]? = nil

    let task = URLSession.shared.dataTask(with: request) { data, _, error in
        defer { sem.signal() }
        if error != nil {
            return
        }
        guard let data = data else {
            return
        }
        guard let obj = try? JSONSerialization.jsonObject(with: data, options: []) else {
            return
        }
        out = obj as? [String: Any]
    }
    task.resume()

    if sem.wait(timeout: .now() + timeoutSeconds + 1.0) == .timedOut {
        task.cancel()
        return nil
    }

    return out
}

func waitForHealth(baseURL: String, timeoutSeconds: TimeInterval, backend: Process) -> Bool {
    let base = trimTrailingSlashes(baseURL)
    let deadline = Date().addingTimeInterval(timeoutSeconds)
    while Date() < deadline {
        if shutdownRequested {
            return false
        }
        if !backend.isRunning {
            return false
        }
        if let url = URL(string: base + "/health"),
           let data = httpGetJSON(url: url, timeoutSeconds: 2.0),
           let ok = data["ok"] as? Bool,
           ok == true {
            return true
        }
        usleep(250_000)
    }
    return false
}

var shutdownRequested = false

func handleSignal(_ sig: Int32) {
    shutdownRequested = true
}

func fail(_ msg: String) -> Never {
    FileHandle.standardError.write((msg + "\n").data(using: .utf8)!)
    exit(1)
}

let options = parseOptions(Array(CommandLine.arguments.dropFirst()))
let root = repoRoot()
let backendURL = resolveBackendURL(options: options)

signal(SIGINT, handleSignal)
signal(SIGTERM, handleSignal)

let python = resolvePythonExecutable(root: root)

var backendEnv = ProcessInfo.processInfo.environment
backendEnv["PYTHONUNBUFFERED"] = "1"
if options.reload {
    backendEnv["HAPA_LUMINASTEM_NODE_RELOAD"] = "1"
}

let backendProc: Process

do {
    backendProc = try runEnvProcess(argv: [python, "-m", "hapa_luminastem_node"], cwd: root, env: backendEnv)
} catch {
    fail("Failed to start backend: \(error)")
}

if !waitForHealth(baseURL: backendURL, timeoutSeconds: options.healthTimeout, backend: backendProc) {
    if shutdownRequested {
        terminatePID(backendProc.processIdentifier, graceSeconds: 2.0)
        exit(0)
    }
    terminatePID(backendProc.processIdentifier, graceSeconds: 2.0)
    fail("Backend did not become healthy in time: \(backendURL)/health")
}

let frontendCwd = root.appendingPathComponent("luminastem-3d")
var frontendEnv = ProcessInfo.processInfo.environment
frontendEnv["BROWSER"] = "none"

let frontendProc: Process

do {
    frontendProc = try runEnvProcess(
        argv: ["npm", "run", "dev", "--", "--host", "127.0.0.1", "--port", String(options.frontendPort)],
        cwd: frontendCwd,
        env: frontendEnv
    )
} catch {
    terminatePID(backendProc.processIdentifier, graceSeconds: 2.0)
    fail("Failed to start frontend: \(error)")
}

let frontendURL = "http://127.0.0.1:\(options.frontendPort)"
let tokenPath = root.appendingPathComponent(".node_token").path
FileHandle.standardError.write(("Frontend: \(frontendURL)\nBackend: \(backendURL)\nToken: \(tokenPath)\n\n").data(using: .utf8)!)

while true {
    if shutdownRequested {
        terminatePID(frontendProc.processIdentifier, graceSeconds: 2.0)
        terminatePID(backendProc.processIdentifier, graceSeconds: 2.0)
        exit(0)
    }

    if !backendProc.isRunning || !frontendProc.isRunning {
        terminatePID(frontendProc.processIdentifier, graceSeconds: 2.0)
        terminatePID(backendProc.processIdentifier, graceSeconds: 2.0)
        exit(1)
    }

    sleep(1)
}
