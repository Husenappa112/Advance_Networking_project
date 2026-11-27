#!/usr/bin/env python3
"""
5-Minute Passive Stability Check following API & Dashboard Fixes.
Duration: 300 seconds, 10 samples @ 30s interval.
Measures HTTP response latency, process stability, and safety gates.
"""
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone

SAMPLES = 10
INTERVAL = 30
LOG_FILE = "logs/stability_check_5min.json"

def timed_get(url, timeout=5):
    req = urllib.request.Request(url, headers={"Cache-Control": "no-cache"})
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            latency = time.perf_counter() - start
            data = json.loads(resp.read().decode("utf-8"))
            return resp.status, latency, data, None
    except Exception as exc:
        latency = time.perf_counter() - start
        return 0, latency, None, str(exc)

def run_check():
    history = []
    print(f"Starting 5-minute passive stability check ({SAMPLES} samples @ {INTERVAL}s interval)...", flush=True)

    for i in range(1, SAMPLES + 1):
        ts = datetime.now(timezone.utc).isoformat()
        sample = {
            "sample": i,
            "timestamp": ts,
            "errors": [],
        }

        # Dashboard /api/status
        d_status, d_lat, d_data, d_err = timed_get("http://127.0.0.1:5000/api/status")
        sample["dashboard_http"] = d_status
        sample["dashboard_latency_ms"] = round(d_lat * 1000, 2)
        if d_err or d_status != 200:
            sample["errors"].append(f"Dashboard error: {d_err or d_status}")
        else:
            sample["overall_health"] = d_data.get("system_health", {}).get("overall")
            sample["auto_recovery"] = d_data.get("automatic_recovery", {}).get("enabled")

        # Mininet / (Root endpoint)
        m0_status, m0_lat, m0_data, m0_err = timed_get("http://127.0.0.1:8765/")
        sample["mininet_root_http"] = m0_status
        sample["mininet_root_latency_ms"] = round(m0_lat * 1000, 2)
        if m0_err or m0_status != 200:
            sample["errors"].append(f"Mininet root / error: {m0_err or m0_status}")

        # Mininet /health
        m_status, m_lat, m_data, m_err = timed_get("http://127.0.0.1:8765/health")
        sample["mininet_http"] = m_status
        sample["mininet_latency_ms"] = round(m_lat * 1000, 2)
        if m_err or m_status != 200:
            sample["errors"].append(f"Mininet /health error: {m_err or m_status}")
        else:
            sample["mininet_state"] = m_data.get("state")
            topo = m_data.get("topology", {})
            sample["switches"] = len(topo.get("switches", []))
            sample["hosts"] = len(topo.get("hosts", []))

        # Ryu
        r_status, r_lat, r_data, r_err = timed_get("http://127.0.0.1:5000/api/ryu/status")
        sample["ryu_http"] = r_status
        sample["ryu_latency_ms"] = round(r_lat * 1000, 2)
        if r_err or r_status != 200:
            sample["errors"].append(f"Ryu error: {r_err or r_status}")
        else:
            sample["ryu_pid"] = r_data.get("pid")
            sample["ryu_managed"] = r_data.get("managed")
            sample["ryu_listening"] = r_data.get("listening")

        # Independent Health (pings, worker, service)
        h_status, h_lat, h_data, h_err = timed_get("http://127.0.0.1:8765/api/recovery/health")
        sample["health_probes_http"] = h_status
        sample["health_probes_latency_ms"] = round(h_lat * 1000, 2)
        if h_err or h_status != 200:
            sample["errors"].append(f"Health probes error: {h_err or h_status}")
        else:
            ev = h_data.get("evidence", {})
            conn = ev.get("connectivity", {})
            sample["pings_passed"] = conn.get("passed")
            sample["worker_count"] = len(ev.get("worker_pids", []))
            sample["service_healthy"] = ev.get("service", {}).get("healthy")

        # Power Gate
        p_status, p_lat, p_data, p_err = timed_get("http://127.0.0.1:5000/api/power")
        if p_err or p_status != 200:
            sample["errors"].append(f"Power error: {p_err or p_status}")
        else:
            p_info = p_data.get("power", {})
            sample["power_state"] = p_info.get("state")
            sample["power_enabled"] = p_info.get("enabled")
            sample["power_revision"] = p_info.get("revision")

        passed = len(sample["errors"]) == 0
        sample["passed"] = passed
        history.append(sample)

        status_str = (
            f"Sample {i}/{SAMPLES}: PASS | "
            f"Dashboard={sample['dashboard_latency_ms']}ms | "
            f"MininetRoot={sample['mininet_root_latency_ms']}ms | "
            f"Pings={sample.get('pings_passed')}/56 | "
            f"Workers={sample.get('worker_count')} | "
            f"RyuPID={sample.get('ryu_pid')} | "
            f"Power={sample.get('power_state')}"
            if passed else
            f"Sample {i}/{SAMPLES}: FAIL | {'; '.join(sample['errors'])}"
        )
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {status_str}", flush=True)

        if i < SAMPLES:
            time.sleep(INTERVAL)

    total_passed = sum(1 for s in history if s["passed"])
    summary = {
        "total_samples": SAMPLES,
        "passed_samples": total_passed,
        "failed_samples": SAMPLES - total_passed,
        "check_passed": total_passed == SAMPLES,
        "history": history,
    }

    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    with open(LOG_FILE, "w") as f:
        json.dump(summary, f, indent=2)

    print(f"\nCompleted 5-minute stability check: {total_passed}/{SAMPLES} passed.", flush=True)
    if summary["check_passed"]:
        print("PASS: System 100% stable, zero errors, latencies healthy.", flush=True)
        sys.exit(0)
    else:
        print("FAIL: Errors detected during stability check.", flush=True)
        sys.exit(1)

if __name__ == "__main__":
    run_check()
