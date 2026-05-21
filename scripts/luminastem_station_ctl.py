from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import time
import urllib.request
from pathlib import Path
from typing import Optional


ROOT = Path(__file__).resolve().parent.parent
RUNTIME_DIR = ROOT / "artifacts" / "runtime"
RUNTIME_PATH = RUNTIME_DIR / "luminastem_station_runtime.json"


def _utc_now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _read_runtime() -> Optional[dict]:
    try:
        return json.loads(RUNTIME_PATH.read_text(encoding="utf-8"))
    except Exception:
        return None


def _write_runtime(data: dict) -> None:
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    tmp = RUNTIME_PATH.with_suffix(RUNTIME_PATH.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
    tmp.replace(RUNTIME_PATH)


def _is_pid_alive(pid: int) -> bool:
    try:
        os.kill(int(pid), 0)
        return True
    except Exception:
        return False


def _get_ps_command(pid: int) -> str:
    try:
        out = subprocess.check_output(["ps", "-p", str(int(pid)), "-o", "command="], text=True)
        return out.strip()
    except Exception:
        return ""


def _terminate_pid(pid: int, *, grace_seconds: float) -> bool:
    pid = int(pid)
    if not _is_pid_alive(pid):
        return True

    try:
        os.killpg(pid, signal.SIGTERM)
    except Exception:
        try:
            os.kill(pid, signal.SIGTERM)
        except Exception:
            return False

    deadline = time.time() + float(grace_seconds)
    while time.time() < deadline:
        if not _is_pid_alive(pid):
            return True
        time.sleep(0.2)

    try:
        os.killpg(pid, signal.SIGKILL)
    except Exception:
        try:
            os.kill(pid, signal.SIGKILL)
        except Exception:
            pass

    deadline = time.time() + 2.0
    while time.time() < deadline:
        if not _is_pid_alive(pid):
            return True
        time.sleep(0.2)

    return not _is_pid_alive(pid)


def _http_get_json(url: str, *, timeout_seconds: float) -> Optional[dict]:
    req = urllib.request.Request(url=url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=float(timeout_seconds)) as res:
            body = res.read()
            return json.loads(body.decode("utf-8")) if body else {}
    except Exception:
        return None


def _wait_for_health(base_url: str, *, timeout_seconds: float) -> Optional[dict]:
    base_url = str(base_url or "").strip().rstrip("/")
    deadline = time.time() + float(timeout_seconds)
    while time.time() < deadline:
        data = _http_get_json(base_url + "/health", timeout_seconds=2.0)
        if isinstance(data, dict) and data.get("ok") is True:
            return data
        time.sleep(0.25)
    return None


def _resolve_backend_url() -> str:
    explicit = str(os.environ.get("HAPA_LUMINASTEM_NODE_URL") or "").strip()
    if explicit:
        return explicit.rstrip("/")

    host = str(os.environ.get("HAPA_LUMINASTEM_NODE_HOST") or "127.0.0.1").strip() or "127.0.0.1"
    if host in {"0.0.0.0", "::"}:
        host = "127.0.0.1"
    port = int(os.environ.get("HAPA_LUMINASTEM_NODE_PORT") or "8732")
    return f"http://{host}:{port}".rstrip("/")


def _resolve_python_exe() -> str:
    candidate = ROOT / ".venv" / "bin" / "python"
    if candidate.exists():
        return str(candidate)
    return "python3"


def _start_backend(*, reload_flag: bool) -> subprocess.Popen:
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    log_path = RUNTIME_DIR / "luminastem_backend.log"

    env = os.environ.copy()
    env.setdefault("PYTHONUNBUFFERED", "1")
    if reload_flag:
        env["HAPA_LUMINASTEM_NODE_RELOAD"] = "1"

    py = _resolve_python_exe()
    with open(log_path, "ab") as log:
        return subprocess.Popen(
            [py, "-m", "hapa_luminastem_node"],
            cwd=str(ROOT),
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )


def _start_frontend(*, port: int) -> subprocess.Popen:
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    log_path = RUNTIME_DIR / "luminastem_frontend.log"

    env = os.environ.copy()
    env.setdefault("BROWSER", "none")

    cwd = ROOT / "luminastem-3d"
    with open(log_path, "ab") as log:
        return subprocess.Popen(
            ["npm", "run", "dev", "--", "--host", "127.0.0.1", "--port", str(int(port))],
            cwd=str(cwd),
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )


def cmd_start(args: argparse.Namespace) -> int:
    existing = _read_runtime()
    if existing:
        backend_pid = existing.get("backend_pid")
        frontend_pid = existing.get("frontend_pid")
        backend_alive = isinstance(backend_pid, int) and _is_pid_alive(backend_pid)
        frontend_alive = isinstance(frontend_pid, int) and _is_pid_alive(frontend_pid)
        if backend_alive and frontend_alive:
            print(json.dumps({"ok": True, "status": "already_running", "runtime": existing}, indent=2))
            return 0

        # If we have a stale/partial runtime, terminate any still-running child so start
        # always results in a consistent (backend+frontend) stack.
        for pid in [frontend_pid, backend_pid]:
            if isinstance(pid, int) and pid > 1 and _is_pid_alive(pid):
                _terminate_pid(pid, grace_seconds=2.0)

        try:
            RUNTIME_PATH.unlink()
        except Exception:
            pass

    backend_url = _resolve_backend_url()
    frontend_url = f"http://127.0.0.1:{int(args.frontend_port)}"
    token_file = str((ROOT / ".node_token").resolve())
    backend_log = str((RUNTIME_DIR / "luminastem_backend.log").resolve())
    frontend_log = str((RUNTIME_DIR / "luminastem_frontend.log").resolve())

    backend_proc = _start_backend(reload_flag=bool(args.reload))
    health = _wait_for_health(backend_url, timeout_seconds=float(args.health_timeout))
    if not health:
        _terminate_pid(backend_proc.pid, grace_seconds=2.0)
        payload = {
            "ok": False,
            "error": "backend_not_healthy",
            "backend_pid": backend_proc.pid,
            "backend_alive": _is_pid_alive(backend_proc.pid),
            "backend_url": backend_url,
            "backend_log": backend_log,
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 1

    frontend_proc = _start_frontend(port=int(args.frontend_port))

    # Quick sanity: fail fast if the dev server exits immediately (missing deps, port conflict, etc.).
    time.sleep(1.0)
    if not _is_pid_alive(frontend_proc.pid):
        _terminate_pid(backend_proc.pid, grace_seconds=2.0)
        payload = {
            "ok": False,
            "error": "frontend_failed_to_start",
            "backend_pid": backend_proc.pid,
            "backend_log": backend_log,
            "frontend_pid": frontend_proc.pid,
            "frontend_log": frontend_log,
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 1

    runtime = {
        "ok": True,
        "service": "hapa-luminastem-station",
        "started_at": _utc_now_iso(),
        "backend_url": backend_url,
        "frontend_url": frontend_url,
        "token_file": token_file,
        "backend_log": backend_log,
        "frontend_log": frontend_log,
        "backend_pid": backend_proc.pid,
        "frontend_pid": frontend_proc.pid,
    }
    _write_runtime(runtime)
    print(json.dumps(runtime, indent=2, sort_keys=True))
    return 0


def cmd_shell(args: argparse.Namespace) -> int:
    existing = _read_runtime()
    if existing:
        backend_pid = existing.get("backend_pid")
        frontend_pid = existing.get("frontend_pid")
        backend_alive = isinstance(backend_pid, int) and _is_pid_alive(backend_pid)
        frontend_alive = isinstance(frontend_pid, int) and _is_pid_alive(frontend_pid)
        if backend_alive or frontend_alive:
            print(json.dumps({"ok": False, "error": "already_running", "runtime": existing}, indent=2))
            return 1

        try:
            RUNTIME_PATH.unlink()
        except Exception:
            pass

    swift_script = ROOT / "scripts" / "luminastem_station_shell.swift"
    if not swift_script.exists():
        print(json.dumps({"ok": False, "error": "swift_script_missing", "path": str(swift_script)}, indent=2))
        return 1

    cmd = ["swift", str(swift_script)]
    if bool(args.reload):
        cmd.append("--reload")
    cmd += ["--frontend-port", str(int(args.frontend_port))]
    cmd += ["--health-timeout", str(float(args.health_timeout))]
    backend_url = str(args.backend_url or "").strip()
    if backend_url:
        cmd += ["--backend-url", backend_url]

    try:
        os.execvp(cmd[0], cmd)
    except FileNotFoundError:
        print(json.dumps({"ok": False, "error": "swift_not_found", "command": cmd[0]}, indent=2))
        return 1


def cmd_stop(args: argparse.Namespace) -> int:
    runtime = _read_runtime()
    if not runtime:
        print(json.dumps({"ok": True, "status": "not_running"}, indent=2))
        return 0

    stopped: dict[str, dict] = {}
    for key in ["frontend_pid", "backend_pid"]:
        pid = runtime.get(key)
        if isinstance(pid, int) and pid > 1:
            stopped[key] = {
                "pid": pid,
                "was_alive": _is_pid_alive(pid),
                "command": _get_ps_command(pid),
                "terminated": _terminate_pid(pid, grace_seconds=float(args.grace)),
            }

    try:
        RUNTIME_PATH.unlink()
    except Exception:
        pass

    payload = {"ok": True, "status": "stopped", "runtime": runtime, "stopped": stopped}
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    runtime = _read_runtime()
    if not runtime:
        print(json.dumps({"ok": True, "status": "not_running"}, indent=2))
        return 0

    backend_pid = runtime.get("backend_pid")
    frontend_pid = runtime.get("frontend_pid")
    backend_alive = _is_pid_alive(backend_pid) if isinstance(backend_pid, int) else False
    frontend_alive = _is_pid_alive(frontend_pid) if isinstance(frontend_pid, int) else False

    backend_url = str(runtime.get("backend_url") or "").strip().rstrip("/")
    health = None
    if backend_alive and backend_url:
        health = _http_get_json(backend_url + "/health", timeout_seconds=2.0)

    payload = {
        "ok": True,
        "status": "running" if backend_alive or frontend_alive else "stale",
        "runtime": runtime,
        "backend": {"alive": backend_alive, "pid": backend_pid, "health": health},
        "frontend": {"alive": frontend_alive, "pid": frontend_pid},
    }
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


def cmd_restart(args: argparse.Namespace) -> int:
    cmd_stop(argparse.Namespace(grace=float(args.grace)))
    return cmd_start(args)


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_start = sub.add_parser("start")
    p_start.add_argument("--reload", action="store_true")
    p_start.add_argument("--frontend-port", type=int, default=3000)
    p_start.add_argument("--health-timeout", type=float, default=30.0)
    p_start.set_defaults(func=cmd_start)

    p_stop = sub.add_parser("stop")
    p_stop.add_argument("--grace", type=float, default=6.0)
    p_stop.set_defaults(func=cmd_stop)

    p_status = sub.add_parser("status")
    p_status.set_defaults(func=cmd_status)

    p_shell = sub.add_parser("shell")
    p_shell.add_argument("--reload", action="store_true")
    p_shell.add_argument("--frontend-port", type=int, default=3000)
    p_shell.add_argument("--health-timeout", type=float, default=30.0)
    p_shell.add_argument("--backend-url", type=str, default="")
    p_shell.set_defaults(func=cmd_shell)

    p_restart = sub.add_parser("restart")
    p_restart.add_argument("--reload", action="store_true")
    p_restart.add_argument("--frontend-port", type=int, default=3000)
    p_restart.add_argument("--health-timeout", type=float, default=30.0)
    p_restart.add_argument("--grace", type=float, default=6.0)
    p_restart.set_defaults(func=cmd_restart)

    args = parser.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
