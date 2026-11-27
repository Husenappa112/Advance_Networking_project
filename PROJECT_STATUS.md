# Project Status — ACN SDN Fault Recovery

**Last Updated:** 2026-11-23  
**Status:** Verified Operational & Research/Technical Submission Ready  

---

## 1. Verified Live Application & Infrastructure Status

- **Web Dashboard**: `http://127.0.0.1:5000` — **RUNNING** (PID 13673, Python 3.13)
  - HTTP Status: **200 OK**
  - Layout & Design Verification:
    - **LEFT Pane:** `Automatic Recovery · MAIN POWER` heading, operational description, and power disclaimer.
    - **NO redundant buttons:** The unwanted `AUTOMATIC RECOVERY: ON` and `AUTOMATIC RECOVERY: OFF` toggle buttons underneath Main Power have been permanently excised from `dashboard.py` and rendered HTML.
    - **RIGHT Pane:** Authoritative status indicator badge `<span id="mainPower" class="main-power">AUTOMATIC RECOVERY · OFF</span>` is preserved, styled, and fully visible.
  - API Health: `GET /api/status` returns HTTP 200:
    - `system_health.overall`: `HEALTHY`
    - `service.healthy`: `true`
    - `stages.detection`: `LIVE`
    - `stages.classification`: `CLEAR`
    - `stages.execution`: `OFF — OBSERVING ONLY`
    - `stages.verification`: `VERIFIED`

- **Topology API**: `http://127.0.0.1:8765` — **RUNNING** (PID 13850, Python 3.13)
  - HTTP Status: **200 OK** on `/health` (Response: `{"state": "running", "inventory": {"switches": 5, "hosts": 8}}`)
  - Inventory: **5 switches** (`s1`, `s2`, `s3`, `s4`, `s5`) and **8 hosts** (`h1`–`h8`).
  - Connectivity: 56 directed host pairs reachable (0% packet loss during baseline).
  - Process Worker: Exactly **one** verified `sleep-worker` running inside `h3` network namespace (`/run/acn-process-worker.pid`).
  - Read Serialization & Health Cache: Lock contention decoupled; API `/health` responds in ~1.15ms on sequential and ~1.75ms on concurrent probes.

- **SDN Controller**: Ryu 4.34 (`ryu.app.simple_switch_stp_13`) — **RUNNING** (PID 11159, Python 3.9)
  - Bound to: `127.0.0.1:6633`
  - Active Switch Connections: All 5 switches (`s1`, `s2`, `s3`, `s4`, `s5`) connected with OpenFlow 1.3 in `ACTIVE` state.

- **Detection Service**: `detect_service.py` — **RUNNING** (PID 13680, Python 3.13)
  - Probing `http://127.0.0.1:8765/api/health-probe` continuously and publishing to `/api/status`.

- **Safety Gate**:
  - MAIN POWER is strictly **OFF** (`enabled=false`, revision 9 in `logs/recovery_power.json`).
  - Automatic Recovery remains strictly **OFF**.

---

## 2. Permanent Bug Fixes Completed

### Issue 1: Mininet Control API Unresponsiveness / Timeouts
- **Root Cause:** In `topo_large.py`, background health verification sweeps (`HealthCache.run`) held `NETWORK_LOCK` across full ping sweeps (up to 12s). Concurrently, `dashboard.py` had a rigid `timeout=4` for all operations, and `topology_api_probe(timeout=1)` had a 1-second timeout. Any queued request timed out, causing the dashboard to mistakenly mark the topology as `failed` and prompt to restart Mininet.
- **Permanent Solution:**
  1. In `topo_large.py`, bounded lock acquisitions (`timeout=0.5` for observe, `timeout=25` for serialization) were added to prevent deadlocks.
  2. In `dashboard.py`, `proxy_mininet` timeout was updated to `timeout=25` for mutating operations, and health probe timeout was increased to `timeout=3`.
  3. Added comprehensive 6-state classification (`running`, `starting`, `failed`, `unhealthy`, `busy`, `stopped`) in `dashboard.py`, preventing transient busy states from being reported as dead topology.
  4. In `dashboard.py:network_start`, duplicate topology launches are strictly blocked when a topology process is already alive and running.

### Issue 2: OpenFlow Version Negotiation Failure (`s4.mgmt` version mismatch)
- **Root Cause:** When `switch_config_failure` domain ran, switch `s4` was downgraded to `protocols=OpenFlow10`. When link restoration executed (`POST /api/link` with `action="disable"`), `remove_link_recovery_flows` unconditionally iterated through all bridges running `ovs-ofctl -O OpenFlow13 del-flows s4`. Because `s4.mgmt` supported version `0x01` while `ovs-ofctl` sent `0x04`, it crashed with `version negotiation failed (Broken pipe)`.
- **Permanent Solution:**
  1. In `link_recovery.py`, wrapped each switch's `ovs-ofctl` invocation in isolated `try...except` handling so individual switch protocol downgrades do not cascade into link operation failures.
  2. In `topo_large.py`, added startup switch protocol enforcement across all 5 switches to guarantee `OpenFlow13` configuration on boot.
  3. In `link_recovery.py:recover_link`, added explicit candidate path validation and clean rollback for protocol discrepancies.

---

## 3. Test Suite & Verification Summary

- **Isolated Test Runner (`safe_test_runner.py`):**
  - **271 Passed**, **0 Failed**, **2 Skipped** (Node.js syntax checks safely skipped due to environment).
- **Live Verification (`scripts/verify_fixes.py`):**
  - Sequential `/health` probe: 10x passed, avg = 1.15 ms.
  - Concurrent `/health` probe: 10x passed, avg = 1.75 ms.
  - Ryu controller state: all 5 switches connected in ACTIVE state.
  - Switch `s4` protocols: `[OpenFlow13]`.
  - Link `s2-s3` detach/restore: executed and physically verified.
  - Process worker: verified running in `h3`.
  - Duplicate start prevention: verified rejected.
- **Empirical Experiments (`scripts/run_experiments.py`):**
  - 20 controlled trials completed across Link, Service, Process, and Controller domains.
  - 100% classification accuracy, 100% trial success, 100% safety gate block rate.
