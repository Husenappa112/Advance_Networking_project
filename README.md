# ACN SDN Fault Detection & Automatic Recovery

A production-grade Software-Defined Networking (SDN) framework designed for high-availability fault detection, classification, and controlled automatic recovery. Built on OpenFlow 1.3, Open vSwitch (OVS), Mininet, and the Ryu SDN Controller framework.

---

## 1. System Overview

The system implements an evidence-based, four-stage fault lifecycle:
1. **Observation & Health Probing:** Continuous telemetry collection across datapath ports, OpenFlow controller sessions, host namespaces, and HTTP service endpoints.
2. **Classification:** Rule- and signature-based classification distinguishing between physical link disconnections, switch protocol mismatches, process failures, service outages, and SDN controller detachments.
3. **Fail-Closed Safety Gate:** A central authorization gate requiring verified **MAIN POWER: ON** before automated recovery actions can execute. When MAIN POWER is OFF, the system operates strictly in an **OBSERVING ONLY** state.
4. **Targeted Recovery & Verification:** Idempotent, bounded recovery procedures (e.g. dynamic OpenFlow flow rewriting, port re-attachment, namespace daemon restart) followed by independent post-recovery health sweeps.

---

## 2. Network Topology & Components

- **Core Topology:** 5 Open vSwitch bridges (`s1`, `s2`, `s3`, `s4`, `s5`) forming a meshed network with physical loops.
- **Hosts:** 8 Mininet hosts (`h1` through `h8`), providing 56 directed communication paths (\(8 \times 7 = 56\)).
- **Controller:** Ryu 4.34 executing the Spanning Tree Protocol application (`ryu.app.simple_switch_stp_13`) on OpenFlow 1.3 (`127.0.0.1:6633`).
- **Topology API:** REST control plane listening on `http://127.0.0.1:8765`.
- **Web Dashboard:** Interactive Flask interface listening on `http://127.0.0.1:5000`.
- **Fault Domains:**
  - Physical datapath edge detachment (`s2-s3`).
  - Web service outage (`h2:8080`).
  - Namespace background worker outage (`h3:sleep-worker`).
  - Switch OpenFlow protocol downgrade (`s4`).
  - Ryu controller disconnection (`s1`..`s5`).

---

## 3. Quickstart & Service Execution

### Python Environments
- Dashboard & Network Controls: `.venv-dashboard` (Python 3.13)
- Ryu Controller: `.venv-ryu39` (Python 3.9)

### Starting the Core Stack

1. **Start Ryu Controller:**
   ```bash
   .venv-ryu39/bin/ryu-manager --ofp-listen-host 127.0.0.1 --ofp-tcp-listen-port 6633 ryu.app.simple_switch_stp_13
   ```

2. **Start Dashboard:**
   ```bash
   .venv-dashboard/bin/python dashboard.py
   ```

3. **Start Mininet Topology:**
   ```bash
   sudo /usr/local/sbin/acn-network-control start
   ```

4. **Start Continuous Detection Service:**
   ```bash
   .venv-dashboard/bin/python detect_service.py
   ```

---

## 4. Operational Endpoints

| Component | Endpoint | Method | Purpose |
| :--- | :--- | :---: | :--- |
| **Dashboard** | `http://127.0.0.1:5000/` | GET | Operational web interface |
| **Dashboard Status** | `http://127.0.0.1:5000/api/status` | GET | Aggregated health & stage status |
| **Power Control** | `http://127.0.0.1:5000/api/power` | GET/POST | Query or toggle recovery power gate |
| **Topology Health** | `http://127.0.0.1:8765/health` | GET | Topology liveliness & inventory check |
| **Recovery Health** | `http://127.0.0.1:8765/api/recovery/health` | GET | Full connectivity & service evidence |
| **Link Control** | `http://127.0.0.1:8765/api/link` | POST | Inject/clear link failure (`s2-s3`) |
| **Service Control** | `http://127.0.0.1:8765/api/service` | POST | Inject/clear HTTP service failure |
| **Process Control** | `http://127.0.0.1:8765/api/process` | POST | Inject/clear worker process failure |
| **Controller Control**| `http://127.0.0.1:8765/api/controller` | POST | Inject/clear controller disconnection |

---

## 5. Verification & Testing

### Running the Safe Unit & Regression Suite
```bash
.venv-dashboard/bin/python safe_test_runner.py
```
*Executes all 271 unit and regression tests without root privileges.*

### Running Live System Verification
```bash
.venv-dashboard/bin/python scripts/verify_fixes.py
```
*Verifies API latency, OpenFlow 1.3 protocol binding, controller connectivity, link detachment/restoration, and duplicate start prevention.*

### Running Experimental Trials
```bash
.venv-dashboard/bin/python scripts/run_experiments.py
```
*Executes 20 live trials across all 4 fault categories, generating raw data in `results/data/`.*

### Generating Graphs & Presentations
```bash
.venv-dashboard/bin/python scripts/generate_graphs.py
.venv-dashboard/bin/python scripts/build_presentation.py
```

---

## 6. Safety Policy & Authorization Architecture

- **Fail-Closed by Design:** Automatic recovery operations are permanently blocked unless `power.state == "ON"` and `power.enabled == True`.
- **Lock Hierarchy & Concurrency:** Background sweep loops acquire non-blocking or bounded locks (`NETWORK_LOCK`), guaranteeing that control API probes (`/health`, `/api/observe`) return within milliseconds even during high-traffic pings.
- **Namespace Isolation:** Process-level workers (`h3:sleep-worker`) run in strict Linux network namespaces and are managed via explicit PID file tracking to prevent orphaned or duplicate processes.
