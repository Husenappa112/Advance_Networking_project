# Final Project Live Demonstration & Operator Guide

**Project Title:** SDN-Based Automatic Fault Detection and Recovery System  
**Repository Directory:** `/home/huseni/Downloads/ACN/faultrecovery`  
**Dashboard UI:** `http://127.0.0.1:5000/`  
**Mininet Control API:** `http://127.0.0.1:8765/`  
**Ryu OpenFlow Controller:** `127.0.0.1:6633` (OpenFlow 1.3)  
**Host Application Service:** `http://10.0.0.2:8080/health`  

---

## 1. System Architecture & Live Baseline

The project implements a closed-loop SDN autonomic fault detection, diagnosis, and self-healing architecture:

```
+---------------------------------------------------------------------------------------+
|                                    Flask Dashboard                                    |
|                                 (http://127.0.0.1:5000)                               |
|        - Real-Time Topology Map         - Safety Gate Controls (Power/Auto)           |
|        - Incident History & Logs        - Fault Injection & Recovery Triggers         |
+---------------------------------------------------------------------------------------+
                                           |
                                           v
+---------------------------------------------------------------------------------------+
|                    Closed-Loop Recovery & Orchestration Engine                        |
|                                                                                       |
|   1. Telemetry Collector (detect_service.py) -> Multi-source polling (sysfs/OVS/HTTP)  |
|   2. Fault Classifier (classify_fault.py)    -> Root-Cause Analysis (Link/Switch/Svc) |
|   3. Dynamic Dijkstra (dijkstra_recovery.py) -> Shortest Detour Path Computation       |
|   4. Flow Compiler (dijkstra_recovery.py)    -> OpenFlow 1.3 Mod (Prio 41000, 0xAC4E) |
|   5. Verification Engine (recovery_verif.py) -> 56-pair Ping Sweep & Service Probes   |
+---------------------------------------------------------------------------------------+
                        |                                       |
                        v                                       v
+-----------------------------------+   +-----------------------------------------------+
|     Ryu Controller 4.34           |   |       Mininet & Open vSwitch Environment      |
|     (Port 6633 / OF 1.3)          |   |       (REST Control API: Port 8765)           |
|  - Switch Datapath Connections    |   |  - 5 OVS Bridges (s1, s2, s3, s4, s5)         |
|  - Flow Table Modification        |   |  - 8 Isolated Host Namespaces (h1 - h8)       |
|  - Packet-In / Topology Discovery |   |  - 56 Directed Communication Flows            |
+-----------------------------------+   +-----------------------------------------------+
```

---

## 2. Safety Gate Policy & Operator Toggle Commands

By university safety specification, **Main Power** and **Automatic Recovery** remain **OFF** by default to prevent unintentional network state changes.

### Current Safety Gate Status Check
```bash
curl -s http://127.0.0.1:5000/api/recovery/power | jq .
```
Expected output:
```json
{
  "main_power": false,
  "automatic_recovery": false,
  "state": "STANDBY"
}
```

### Enabling Safety Gates for Autonomous Demonstration
To authorize the closed-loop recovery engine to automatically repair injected faults without operator confirmation:
```bash
# Enable Main Power
curl -s -X POST http://127.0.0.1:5000/api/recovery/power \
  -H "Content-Type: application/json" \
  -d '{"action": "toggle_main_power", "state": true}'

# Enable Automatic Recovery
curl -s -X POST http://127.0.0.1:5000/api/recovery/power \
  -H "Content-Type: application/json" \
  -d '{"action": "toggle_automatic_recovery", "state": true}'
```

---

## 3. Step-by-Step Live Demonstration Scenarios

### Scenario 1: Baseline Network Health Verification
Inspect baseline connectivity across all 5 switches and 8 hosts ($8 \times 7 = 56$ directed pairs):

```bash
# 1. Verify Topology API status
curl -s http://127.0.0.1:8765/api/status | jq .

# 2. Verify all 56 host-to-host directed pairs
curl -s http://127.0.0.1:8765/api/pingall | jq .
# Result: 56/56 pairs reachable (100.0% connectivity, 0.0% packet loss)

# 3. Verify h2 HTTP service
curl -s http://127.0.0.1:8765/api/service/status | jq .
# Result: HTTP 200 OK from h2:8080/health
```

---

### Scenario 2: Single Link Failure Injection (`s2-s3`) & Dynamic Dijkstra Self-Healing

1. **Inject Link Failure:**
   Detach the primary datapath link between `s2` and `s3`:
   ```bash
   curl -s -X POST http://127.0.0.1:8765/api/link \
     -H "Content-Type: application/json" \
     -d '{"action": "enable", "link": "s2-s3"}'
   ```
2. **Observe Autonomous Closed-Loop Execution:**
   - **Detection:** `detect_service.py` detects loss of carrier on `s2-eth2` within $\approx 765\,\text{ms}$.
   - **Classification:** `classify_fault.py` correlates telemetry, assigning `LINK_FAILURE` with 100% confidence.
   - **Path Calculation:** `dijkstra_recovery.py` filters severed edge `('s2', 's3')` and computes alternate detour:
     $$\text{Detour Path: } s2 \longrightarrow s4 \longrightarrow s3$$
   - **Flow Installation:** Injects high-priority OpenFlow override rules:
     - Priority: `41000`
     - Cookie Namespace: `0xAC4E000000000001`
     - Actions: Forward via `s2-eth3` $\rightarrow$ `s4-eth3` $\rightarrow$ `s3-eth3`.
   - **Verification:** Runs independent ping sweep; confirms reachability restored to 100%.
   - **Dashboard Status:** Updates to `RECOVERED` at `http://127.0.0.1:5000/`.

3. **Verify OpenFlow Flows on Switch `s2`:**
   ```bash
   sudo ovs-ofctl dump-flows s2 -O OpenFlow13 | grep "cookie=0xac4e"
   ```

---

### Scenario 3: Primary Link Restoration & Emergency Flow Purge

1. **Restore Physical Link:**
   Re-attach link `s2-s3`:
   ```bash
   curl -s -X POST http://127.0.0.1:8765/api/link \
     -H "Content-Type: application/json" \
     -d '{"action": "disable", "link": "s2-s3"}'
   ```
2. **System Response:**
   - NetRecover detects interface up.
   - Executes atomic flow purge targeting cookie namespace `0xAC4E...`.
   - Default baseline proactive flows resume handling traffic directly across `s2-s3`.
   - All 56 communication paths remain 100% operational.

---

### Scenario 4: Intermediate Switch Failure & Partial Recovery Handling (`s4`)

1. **Simulate Switch Detachment:**
   Simulate transit switch `s4` taking down its controller channel or power:
   ```bash
   curl -s -X POST http://127.0.0.1:8765/api/switch/s4 \
     -H "Content-Type: application/json" \
     -d '{"action": "stop"}'
   ```
2. **System Response & Honest Classification:**
   - Detects `s4` unresponsiveness.
   - Transit traffic detour calculated: $s1 \rightarrow s2 \rightarrow s3 \rightarrow s5$.
   - Recognizes that host `h4` is single-homed directly to `s4`.
   - Installs transit bypass flows.
   - Verifies surviving host pairs: **42/42 surviving pairs reach 100% connectivity**.
   - Emits status: **`PARTIALLY_RECOVERED`** (Scientifically honest reporting: surviving hosts restored, isolated edge host explicitly documented).

---

### Scenario 5: Application Service Fault & Namespace Self-Healing

1. **Inject HTTP Configuration Corruption:**
   Corrupt configuration in host `h2`:
   ```bash
   curl -s -X POST http://127.0.0.1:8765/api/service/inject \
     -H "Content-Type: application/json" \
     -d '{"action": "corrupt_config"}'
   ```
2. **Probe Result:**
   Host `h2:8080/health` immediately begins returning HTTP 503 Service Unavailable.
3. **Autonomous Recovery:**
   - Classifier diagnoses: Service Failure (Network layers verified healthy, TCP connect succeeds, HTTP payload reports config syntax failure).
   - Recovery action executes `restore_config()`, atomically replacing `/tmp/service.conf` with validated `mode=ok`.
   - Probes `http://10.0.0.2:8080/health`; confirms HTTP 200 OK restored.

---

### Scenario 6: Unrecoverable Network Partition Handling (TC-08)

1. **Cut All Uplinks to Leaf Switch `s5`:**
   Simultaneously sever `s3-s5` and `s4-s5`.
2. **System Response:**
   - Dynamic Dijkstra graph evaluation checks for any alternative cycle-free route to `s5`.
   - Recognizes zero available paths exist.
   - Refuses to report false success.
   - Marks incident **`FAILED (UNRECOVERABLE PARTITION)`**, alerting operator for physical cable intervention.

---

## 4. REST API Endpoint Reference

| Endpoint | Method | Purpose | Typical Response |
|---|---|---|---|
| `http://127.0.0.1:5000/api/status` | GET | Comprehensive Dashboard Telemetry | HTTP 200 JSON (switches, hosts, links, recovery state) |
| `http://127.0.0.1:5000/api/recovery/power` | GET/POST | Query or toggle Safety Gates | HTTP 200 JSON (`main_power`, `automatic_recovery`) |
| `http://127.0.0.1:5000/api/recovery/history` | GET | Retrieve audited incident history | HTTP 200 JSON array of incidents |
| `http://127.0.0.1:8765/api/recovery/health` | GET | Mininet Control API & Network Health | HTTP 200 JSON (`switches: 5, hosts: 8, status: HEALTHY`) |
| `http://127.0.0.1:8765/api/pingall` | GET/POST | Execute 56-pair Directed Ping Sweep | HTTP 200 JSON (`reachability_pct: 100.0, pairs: 56`) |
| `http://127.0.0.1:8765/api/service/status` | GET | Probe host `h2` application health | HTTP 200 JSON (`http_code: 200, status: ok`) |

---

## 5. Rollback & Demonstration Reset Protocol

To return the entire environment to clean baseline standby:
1. Re-attach any severed links (`POST /api/link` with `action="disable"`).
2. Purge emergency OpenFlow cookies: `0xAC4E...`.
3. Set Safety Gates to default standby:
   ```bash
   curl -s -X POST http://127.0.0.1:5000/api/recovery/power \
     -H "Content-Type: application/json" \
     -d '{"action": "toggle_main_power", "state": false}'
   curl -s -X POST http://127.0.0.1:5000/api/recovery/power \
     -H "Content-Type: application/json" \
     -d '{"action": "toggle_automatic_recovery", "state": false}'
   ```
4. Verify baseline full reachability:
   ```bash
   curl -s http://127.0.0.1:8765/api/pingall | jq .
   ```
