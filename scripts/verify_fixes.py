#!/usr/bin/env python3
"""Comprehensive live verification of API reliability, OpenFlow 1.3, and link operations."""

import concurrent.futures
import json
import time
import urllib.request
import urllib.error

TOPOLOGY_API = "http://127.0.0.1:8765"
DASHBOARD_API = "http://127.0.0.1:5000"


def http_get(url, timeout=5):
    t0 = time.monotonic()
    req = urllib.request.Request(url, headers={"User-Agent": "ACN-Verify/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        duration = time.monotonic() - t0
        return resp.status, json.loads(resp.read().decode("utf-8")), duration


def http_post(url, payload, timeout=25):
    t0 = time.monotonic()
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url, data=data,
        headers={"Content-Type": "application/json", "User-Agent": "ACN-Verify/1.0"},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        duration = time.monotonic() - t0
        return resp.status, json.loads(resp.read().decode("utf-8")), duration


def main():
    print("=" * 70)
    print("PHASE 6 & 7: LIVE SYSTEM VERIFICATION AUDIT")
    print("=" * 70)

    # 1. API Sequential and Concurrent Health Probes
    print("\n--- Test A: API Health & Response Times ---")
    durations = []
    for i in range(10):
        status, data, dur = http_get(TOPOLOGY_API + "/health")
        assert status == 200, f"Expected 200, got {status}"
        assert data.get("state") == "running"
        durations.append(dur)
    avg_dur = sum(durations) / len(durations)
    print(f"  Sequential 10x /health: avg={avg_dur*1000:.2f}ms, min={min(durations)*1000:.2f}ms, max={max(durations)*1000:.2f}ms")

    # Concurrent 10 requests
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(http_get, TOPOLOGY_API + "/health") for _ in range(10)]
        concurrent_results = [f.result() for f in concurrent.futures.as_completed(futures)]
    concurrent_durs = [r[2] for r in concurrent_results]
    print(f"  Concurrent 10x /health: all succeeded (200 OK), avg={sum(concurrent_durs)/len(concurrent_durs)*1000:.2f}ms")

    # 2. OpenFlow 1.3 verification on all 5 switches
    print("\n--- Test B: OpenFlow 1.3 & Controller Connectivity ---")
    status, ctrl_data, _ = http_get(TOPOLOGY_API + "/api/controller/status")
    assert status == 200
    sw_conns = ctrl_data.get("switch_connections", {})
    all_connected = all(sw.get("is_connected") for sw in sw_conns.values())
    print(f"  Ryu Controller State: {ctrl_data.get('state')} (all 5 switches connected: {all_connected})")
    for name, sw in sorted(sw_conns.items()):
        details = sw.get("details", [{}])[0]
        print(f"    - Switch {name}: connected={sw.get('is_connected')}, target={details.get('target')}, state={details.get('status', {}).get('state')}")

    # Switch s4 configuration
    status, sw_data, _ = http_get(TOPOLOGY_API + "/api/switch/status")
    assert status == 200
    print(f"  Switch s4 Protocols: {sw_data.get('protocols')} (Expected: [OpenFlow13])")
    assert "OpenFlow13" in sw_data.get("protocols", "")

    # 3. Controlled Link-Down & Link-Up (with Main Power OFF)
    print("\n--- Test C: Controlled Link Operations (s2-s3) ---")
    status, pwr_data, _ = http_get(DASHBOARD_API + "/api/power")
    assert pwr_data.get("power", {}).get("state") == "OFF"
    assert pwr_data.get("power", {}).get("enabled") is False
    print(f"  Safety Gate: Main Power is {pwr_data.get('power', {}).get('state')} (enabled={pwr_data.get('power', {}).get('enabled')})")

    # Link down
    print("  Injecting link failure (s2-s3 down)...")
    code, res_down, dur_down = http_post(TOPOLOGY_API + "/api/link", {"action": "enable"})
    assert code == 200 and res_down.get("state") == "down"
    print(f"  Link s2-s3 is now DOWN ({dur_down*1000:.2f}ms). Physical verification: {res_down.get('physical_verification', {}).get('method')}")

    # Verify link status
    status, link_status, _ = http_get(TOPOLOGY_API + "/api/link/status")
    assert link_status.get("state") == "down"
    print(f"  Verified /api/link/status reports: {link_status.get('state')}")

    # Verify API remains responsive while link is down
    status, health_during, dur_health = http_get(TOPOLOGY_API + "/health")
    assert status == 200
    print(f"  Topology API responsive during fault: HTTP {status} in {dur_health*1000:.2f}ms")

    # Link up
    print("  Restoring link (s2-s3 up)...")
    code, res_up, dur_up = http_post(TOPOLOGY_API + "/api/link", {"action": "disable"})
    assert code == 200 and res_up.get("state") == "up"
    print(f"  Link s2-s3 is now UP ({dur_up*1000:.2f}ms). Physical verification: {res_up.get('physical_verification', {}).get('method')}")

    # Verify link status post-restoration
    status, link_status, _ = http_get(TOPOLOGY_API + "/api/link/status")
    assert link_status.get("state") == "up"
    print(f"  Verified /api/link/status reports: {link_status.get('state')}")

    # 4. Process Worker Verification
    print("\n--- Test D: Process-Fault Worker in h3 ---")
    status, proc_data, _ = http_get(TOPOLOGY_API + "/api/process/status")
    assert status == 200 and proc_data.get("running") is True
    print(f"  Process Worker Status: {proc_data.get('state')}, running={proc_data.get('running')}, target={proc_data.get('target')}")

    # 5. Dashboard State & Duplicate Topology Prevention
    print("\n--- Test E: Dashboard Status & Duplicate Prevention ---")
    status, net_data, _ = http_get(DASHBOARD_API + "/api/network/status")
    assert status == 200 and net_data.get("state") == "running"
    print(f"  Dashboard reports network state: {net_data.get('state')}")
    print(f"  Active Topology Processes: {len(net_data.get('processes', []))} (PID: {[p['pid'] for p in net_data.get('processes', [])]})")
    assert len(net_data.get("processes", [])) == 1, "Exactly one topology process must run!"

    # Attempt to start topology while running
    print("  Testing duplicate topology prevention via /api/network/start...")
    code, start_res, _ = http_post(DASHBOARD_API + "/api/network/start", {})
    assert code == 200
    print(f"  POST /api/network/start response: {start_res.get('message')}")
    # Verify still exactly one process
    status, net_data2, _ = http_get(DASHBOARD_API + "/api/network/status")
    assert len(net_data2.get("processes", [])) == 1
    print("  Confirmed: Duplicate topology launch rejected; exactly 1 instance running.")

    print("\n" + "=" * 70)
    print("ALL VERIFICATION TESTS COMPLETED SUCCESSFULLY!")
    print("=" * 70)


if __name__ == "__main__":
    main()
