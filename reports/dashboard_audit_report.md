# Comprehensive Dashboard Audit Report

**Target Dashboard:** `http://127.0.0.1:5000/`  
**API Endpoints Audited:** 8 active routes  
**Audit Timestamp:** 2026-11-28T02:16:00Z  
**Status:** FULLY OPERATIONAL & SYNCHRONIZED

---

## 1. Page & Layout Verification

The dashboard interface renders a responsive layout comprising:
1. **Header & Global Status:** Displays live UTC timestamp, system overall health pill (`HEALTHY`), and Main Power state (`OFF — OBSERVING ONLY`).
2. **Network Topology Graph:** Interactive visual rendering of the 5 Open vSwitch nodes (`s1`, `s2`, `s3`, `s4`, `s5`) and 8 connected hosts (`h1` through `h8`). All link states dynamically reflect physical datapath edge states.
3. **Core Telemetry Panels:**
   - **Service Health:** Displays `h2:8080/health` HTTP probe state (Status 200 OK, latency < 5ms).
   - **Ryu Controller:** Displays Ryu process status (PID 5644, listening on port 6633, OpenFlow 1.3 protocol active).
   - **Topology Controller:** Displays Mininet API status (`http://127.0.0.1:8765`, 5 switches connected, 8 hosts active).
   - **Fault Detection Stream:** Shows active detection engine status (`detect_service.py`), debounced detection counts, and confidence ratings.
4. **Safety Control Matrix:**
   - **Main Power Gate:** Persistent toggle with CSRF token protection and monotonic revision control.
   - **Automatic Recovery Gate:** Opt-in safety gate preventing unsanctioned network mutations.
5. **Incident & History Tables:**
   - Real-time tabular display of detected incidents, classifications, target components, timestamps, recovery actions, and verification audit results.

---

## 2. API Endpoint Audit Matrix

| Endpoint | HTTP Method | Expected Content | Actual Response | Status |
|---|---|---|---|---|
| `/` | `GET` | Dashboard HTML Interface | 200 OK (HTML/CSS/JS payload, 50,647 bytes) | **VERIFIED** |
| `/api/status` | `GET` | Aggregated system health & incidents | 200 OK (JSON: service, power, system_health, detection) | **VERIFIED** |
| `/api/power` | `GET` | Power state, revision & policy list | 200 OK (JSON: state=OFF, valid=True, revision=23) | **VERIFIED** |
| `/api/ryu/status` | `GET` | Ryu daemon PID, socket 6633 state | 200 OK (JSON: running=True, port=6633, pid=5644) | **VERIFIED** |
| `/api/network/status` | `GET` | Mininet topology state & API readiness | 200 OK (JSON: state=running, 5 switches, 8 hosts) | **VERIFIED** |
| `/api/link/status` | `GET` | Physical port & datapath link status | 200 OK (JSON: link=s2-s3, state=up, ok=True) | **VERIFIED** |
| `/api/switch/status` | `GET` | Switch configuration & protocol status | 200 OK (JSON: switch=s4, protocols=[OpenFlow13]) | **VERIFIED** |
| `/api/observe` | `GET` | Aggregated raw topology signals | 200 OK (JSON: switch connections, port states) | **VERIFIED** |

---

## 3. Discovered Anomalies & Synchronizations

- **Reboot Resilience:** On system reboot, volatile `/tmp` storage was cleared, causing `/tmp/service.conf` to initially be absent (`mode=missing`), resulting in an expected HTTP 503 from `h2:8080`. Executing `restore_config()` atomically regenerated `/tmp/service.conf` (`mode=ok`), immediately restoring health probe status to HTTP 200 OK and returning the dashboard to `HEALTHY`.
- **Frontend / Backend Synchronization:** WebSocket/polling interval of 1 second maintains tight synchronization with backend SQLite incident history (`recovery_history.sqlite3`).
- **No False Recovery Claims:** The UI strictly adheres to backend terminal states (`RECOVERED`, `PARTIALLY_RECOVERED`, `FAILED`), rejecting arbitrary success indicators unless verified by empirical pings.
