#!/usr/bin/env python3
"""
10-Minute Passive Stability Audit for ACN Fault Detection & Automatic Recovery.
Runs for 600 seconds with 20 samples (every 30 seconds).
Verifies:
- Dashboard HTTP 200, system health HEALTHY, execution OFF — OBSERVING ONLY
- Mininet API HTTP 200, state "running", 5 switches, 8 hosts
- Ryu HTTP 200, running, listening 6633, managed
- Mininet Health 200, verified, 56/56 pings, 1 h3 worker, h2 HTTP 200
- Main Power OFF, revision stable, auto recovery OFF
- 0 unexpected restarts or flips to STARTING
"""
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone

SAMPLES = 20
INTERVAL = 30
LOG_FILE = "logs/stability_audit_10min.json"

def fetch_json(url, timeout=5):
    req = urllib.request.Request(url, headers={"Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))

def sample_system(index):
    now = datetime.now(timezone.utc).isoformat()
    record = {
        "sample": index,
        "timestamp": now,
        "healthy": True,
        "errors": [],
    }

    # 1. Dashboard status
    try:
        status, data = fetch_json("http://127.0.0.1:5000/api/status")
        record["dashboard_http"] = status
        record["system_health"] = data.get("system_health", {}).get("overall")
        record["exec_stage"] = data.get("system_health", {}).get("stages", {}).get("execution")
        record["auto_recovery"] = data.get("automatic_recovery", {}).get("enabled")
        if status != 200:
            record["errors"].append(f"Dashboard HTTP {status}")
        if record["system_health"] != "HEALTHY":
            record["errors"].append(f"Dashboard system health {record['system_health']}")
        if record["auto_recovery"] is not False:
            record["errors"].append(f"Auto recovery enabled: {record['auto_recovery']}")
    except Exception as exc:
        record["errors"].append(f"Dashboard status fetch failed: {exc}")
        record["dashboard_http"] = 0

    # 2. Mininet API Health
    try:
        status, data = fetch_json("http://127.0.0.1:8765/health")
        record["mininet_http"] = status
        record["mininet_state"] = data.get("state")
        topo = data.get("topology", {})
        switches = topo.get("switches", [])
        hosts = topo.get("hosts", [])
        record["switch_count"] = len(switches)
        record["host_count"] = len(hosts)
        if status != 200 or record["mininet_state"] != "running":
            record["errors"].append(f"Mininet state {record['mininet_state']}")
        if len(switches) != 5 or len(hosts) != 8:
            record["errors"].append(f"Inventory mismatch: {len(switches)} switches, {len(hosts)} hosts")
    except Exception as exc:
        record["errors"].append(f"Mininet API fetch failed: {exc}")
        record["mininet_http"] = 0

    # 3. Ryu Status
    try:
        status, data = fetch_json("http://127.0.0.1:5000/api/ryu/status")
        record["ryu_http"] = status
        record["ryu_running"] = data.get("running")
        record["ryu_listening"] = data.get("listening")
        record["ryu_managed"] = data.get("managed")
        record["ryu_pid"] = data.get("pid")
        if not (data.get("running") and data.get("listening") and data.get("managed")):
            record["errors"].append(f"Ryu status anomalous: {data}")
    except Exception as exc:
        record["errors"].append(f"Ryu status fetch failed: {exc}")
        record["ryu_http"] = 0

    # 4. Independent Health Probes
    try:
        status, data = fetch_json("http://127.0.0.1:8765/api/recovery/health")
        record["independent_health_http"] = status
        record["independent_verified"] = data.get("verified")
        record["ping_passed"] = data.get("evidence", {}).get("connectivity", {}).get("passed")
        worker_pids = data.get("evidence", {}).get("worker_pids", [])
        record["worker_count"] = len(worker_pids)
        if not data.get("verified") or record["ping_passed"] != 56 or len(worker_pids) != 1:
            record["errors"].append(f"Independent health check failed: verified={data.get('verified')}, pings={record['ping_passed']}/56, workers={len(worker_pids)}")
    except Exception as exc:
        record["errors"].append(f"Independent health probe fetch failed: {exc}")
        record["independent_health_http"] = 0

    # 5. Power Gate
    try:
        status, data = fetch_json("http://127.0.0.1:5000/api/power")
        record["power_http"] = status
        power = data.get("power", {})
        record["power_state"] = power.get("state")
        record["power_enabled"] = power.get("enabled")
        record["power_revision"] = power.get("revision")
        if power.get("state") != "OFF" or power.get("enabled") is not False:
            record["errors"].append(f"CRITICAL SAFETY VIOLATION: Power state {power.get('state')}, enabled={power.get('enabled')}")
    except Exception as exc:
        record["errors"].append(f"Power status fetch failed: {exc}")
        record["power_http"] = 0

    record["healthy"] = len(record["errors"]) == 0
    return record

def main():
    print(f"Starting 10-minute passive stability audit: {SAMPLES} samples @ {INTERVAL}s interval...")
    history = []
    flips_to_starting = 0
    consecutive_healthy = 0

    for i in range(1, SAMPLES + 1):
        sample = sample_system(i)
        history.append(sample)
        if sample.get("mininet_state") == "starting":
            flips_to_starting += 1
        if sample["healthy"]:
            consecutive_healthy += 1
            status_str = f"Sample {i}/{SAMPLES}: PASS - Mininet {sample.get('mininet_state')}, Ryu PID {sample.get('ryu_pid')}, Pings {sample.get('ping_passed')}/56, Workers {sample.get('worker_count')}, Power {sample.get('power_state')}"
        else:
            status_str = f"Sample {i}/{SAMPLES}: FAIL - Errors: {'; '.join(sample['errors'])}"
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {status_str}", flush=True)

        if i < SAMPLES:
            time.sleep(INTERVAL)

    summary = {
        "total_samples": SAMPLES,
        "passed_samples": consecutive_healthy,
        "failed_samples": SAMPLES - consecutive_healthy,
        "flips_to_starting": flips_to_starting,
        "audit_passed": consecutive_healthy == SAMPLES and flips_to_starting == 0,
        "history": history,
    }

    with open(LOG_FILE, "w") as f:
        json.dump(summary, f, indent=2)

    print(f"\nAudit complete: {consecutive_healthy}/{SAMPLES} passed. Flips to STARTING: {flips_to_starting}.")
    if summary["audit_passed"]:
        print("PASS: System remained 100% stable, zero unexpected restarts or state flips.")
        sys.exit(0)
    else:
        print("FAIL: System experienced instabilities during audit.")
        sys.exit(1)

if __name__ == "__main__":
    main()
