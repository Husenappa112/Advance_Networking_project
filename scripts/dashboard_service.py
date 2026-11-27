#!/usr/bin/env python3
import fcntl
import json
import os
from pathlib import Path
import select
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
PYTHON = ROOT / ".venv-dashboard" / "bin" / "python"
SCRIPT = ROOT / "dashboard.py"
LOG_DIR = ROOT / "logs"
PID_FILE = LOG_DIR / "dashboard.pid"
LOCK_FILE = LOG_DIR / "dashboard-service.lock"
LOG_FILE = LOG_DIR / "dashboard.log"
PORT = 5000


def _lock():
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    stream = LOCK_FILE.open("a")
    os.chmod(LOCK_FILE, 0o600)
    fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
    return stream


def _start_time(pid):
    stat = Path("/proc") / str(pid) / "stat"
    text = stat.read_text()
    fields = text[text.rfind(")") + 2:].split()
    return fields[19]


def _matches(record):
    pid = record.get("pid")
    if type(pid) is not int or pid < 1:
        return False
    proc = Path("/proc") / str(pid)
    try:
        arguments = [os.fsdecode(value) for value in (proc / "cmdline").read_bytes().split(b"\0") if value]
        return (
            proc.stat().st_uid == os.getuid()
            and Path(os.readlink(proc / "cwd")).resolve() == ROOT
            and Path(os.readlink(proc / "exe")).resolve() == PYTHON.resolve()
            and arguments == [str(PYTHON), str(SCRIPT)]
            and _start_time(pid) == record.get("start_time")
        )
    except (FileNotFoundError, ProcessLookupError, PermissionError, OSError):
        return False


def _read_record():
    try:
        record = json.loads(PID_FILE.read_text())
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"Cannot read dashboard PID file: {exc}") from exc
    if not isinstance(record, dict):
        raise RuntimeError("Dashboard PID file has an invalid format")
    return record


def _port_open():
    with socket.socket() as sock:
        sock.settimeout(0.3)
        return sock.connect_ex(("127.0.0.1", PORT)) == 0


def _stop_managed_ryu():
    request = urllib.request.Request("http://127.0.0.1:5000/api/ryu/stop", method="POST")
    with urllib.request.urlopen(request, timeout=8) as response:
        result = json.loads(response.read())
    if result.get("ok") is not True:
        raise RuntimeError(f"Dashboard refused to stop its managed Ryu controller: {result.get('error', 'unknown error')}")


def _remove_record(record):
    if _read_record() == record:
        PID_FILE.unlink(missing_ok=True)


def _send_signal(record, sig):
    if not hasattr(os, "pidfd_open") or not hasattr(signal, "pidfd_send_signal"):
        raise RuntimeError("Safe PID-file lifecycle requires Linux pidfd support")
    pidfd = os.pidfd_open(record["pid"])
    try:
        if not _matches(record):
            raise RuntimeError("Dashboard process identity changed; refusing to signal")
        signal.pidfd_send_signal(pidfd, sig)
        return pidfd
    except Exception:
        os.close(pidfd)
        raise


def start():
    with _lock():
        if not PYTHON.is_file() or not os.access(PYTHON, os.X_OK):
            raise RuntimeError(f"Dashboard Python environment is missing: {PYTHON}")
        record = _read_record()
        if record and _matches(record):
            print(f"Dashboard already running (PID {record['pid']}).")
            return
        if record:
            PID_FILE.unlink(missing_ok=True)
        if _port_open():
            raise RuntimeError("Port 5000 is already occupied; refusing to start a duplicate dashboard")

        with LOG_FILE.open("a", buffering=1) as log:
            process = subprocess.Popen(
                [str(PYTHON), str(SCRIPT)],
                cwd=ROOT,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
        record = {"pid": process.pid, "start_time": _start_time(process.pid)}
        temporary = PID_FILE.with_suffix(".pid.tmp")
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as stream:
            json.dump(record, stream)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, PID_FILE)

        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if process.poll() is not None:
                _remove_record(record)
                raise RuntimeError(f"Dashboard exited during startup; inspect {LOG_FILE}")
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/status", timeout=1) as response:
                    if response.status == 200:
                        print(f"Dashboard started (PID {process.pid}) at http://127.0.0.1:{PORT}")
                        return
            except (urllib.error.URLError, TimeoutError, OSError):
                time.sleep(0.2)
        raise RuntimeError(f"Dashboard did not become healthy; inspect {LOG_FILE}")


def status():
    record = _read_record()
    if record and _matches(record):
        print(f"Dashboard running (PID {record['pid']}) at http://127.0.0.1:{PORT}")
    elif _port_open():
        raise RuntimeError("Port 5000 is occupied by a dashboard this project did not start")
    else:
        print("Dashboard stopped")


def stop():
    with _lock():
        record = _read_record()
        if record is None:
            if _port_open():
                raise RuntimeError("Port 5000 is occupied, but no owned dashboard PID is recorded; refusing to signal it")
            print("Dashboard already stopped")
            return
        if not _matches(record):
            if _port_open():
                raise RuntimeError("Recorded PID does not match this project dashboard; refusing to signal any process")
            PID_FILE.unlink(missing_ok=True)
            print("Removed stale dashboard PID file; no process was signalled")
            return

        _stop_managed_ryu()
        pidfd = _send_signal(record, signal.SIGTERM)
        try:
            poller = select.poll()
            poller.register(pidfd, select.POLLIN)
            if not poller.poll(5000):
                raise RuntimeError("Dashboard did not stop after SIGTERM; no force-kill was attempted")
        finally:
            os.close(pidfd)
        _remove_record(record)
        print("Dashboard stopped")


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in {"start", "stop", "status"}:
        print(f"Usage: {sys.argv[0]} start|stop|status", file=sys.stderr)
        return 2
    try:
        {"start": start, "stop": stop, "status": status}[sys.argv[1]]()
    except (OSError, RuntimeError) as exc:
        print(f"Dashboard {sys.argv[1]} failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
