# System Architecture: SDN Fault Detection & Automated Self-Healing Recovery

## 1. Architectural Overview

The system implements a resilient multi-tier closed-loop control architecture for Software-Defined Networks running on OpenFlow 1.3, Open vSwitch (OVS), Mininet, and the Ryu SDN Controller.

```mermaid
flowchart TD
    subgraph DataPlane ["Data Plane (Mininet & Open vSwitch)"]
        H["Hosts: h1 ... h8"] --- SW["Switches: s1 ... s5"]
        SW --- L["Mesh Datapath Links"]
        H2S["h2:8080 Service"] --- H
        H3W["h3:sleep-worker"] --- H
    end

    subgraph ControlPlane ["Control Plane"]
        RYU["Ryu SDN Controller (Port 6633)"]
        OVSDB["OVSDB / OpenFlow 1.3 Channel"]
        RYU <--> OVSDB
        OVSDB <--> SW
    end

    subgraph Telemetry ["Monitoring & Fault Detection"]
        API["Mininet Control API (Port 8765)"]
        DET["Detection Service (detect_service.py)"]
        CLASS["Classification Engine (classify_fault.py)"]
        API <--> DET
        DET --> CLASS
    end

    subgraph HealingEngine ["Self-Healing & Recovery Core"]
        POWER["Main Power / Auto Gate (power_control.py)"]
        ENG["Recovery Engine (recovery_engine.py)"]
        DIJK["Dijkstra Rerouting Engine (dijkstra_recovery.py)"]
        HIST["Durable SQLite Incident Store (recovery_history.py)"]
        EXEC["Recovery Executor (recovery_executor.py)"]
        VERIF["Independent Verification (recovery_verification.py)"]

        CLASS --> HIST
        POWER --> EXEC
        HIST --> EXEC
        EXEC --> ENG
        ENG --> DIJK
        DIJK --> API
        API --> VERIF
        VERIF --> HIST
    end

    subgraph UserInterface ["Operator Interface"]
        DASH["Flask Dashboard (Port 5000)"]
        HIST --> DASH
        POWER <--> DASH
    end
```

The system is partitioned into five distinct subsystems:
1. **Data Plane:** A 5-switch OpenFlow mesh-ring topology (`s1`, `s2`, `s3`, `s4`, `s5`) interconnecting 8 hosts (`h1` through `h8`), hosting application services (`h2:8080` health service, `h3` worker).
2. **Control Plane:** Ryu SDN Controller operating over TCP port 6633, maintaining OpenFlow 1.3 flow-table state across all 5 switches.
3. **Telemetry & Detection:** Polling service continuously auditing switch ports, OVS interfaces, processes, and service endpoints, debouncing signals to avoid flapping false positives.
4. **Self-Healing Recovery Core:** Transactional SQLite state engine enforcing safety gates, Dijkstra-based dynamic detour calculation, OpenFlow flow generation under isolated cookie namespaces (`0xAC4E...`), and empirical post-recovery verification.
5. **Dashboard & Operator Controls:** Web frontend providing visual topology status, telemetry streams, and privileged safety gate switches (Main Power / Automatic Recovery).

---

## 2. Key Components and Responsibilities

| Module | Location | Primary Responsibilities |
|---|---|---|
| `dijkstra_recovery.py` | Core | Dynamic Dijkstra shortest path computation, topology subgraph filtering, OpenFlow rule generation with cookie namespaces, failure impact root-cause analysis. |
| `link_recovery.py` | Core | OpenFlow flow installation on OVS switches, link reroute execution, cookie cleanup upon physical restoration. |
| `classified_recovery.py` | Core | Component-level recovery for switch configuration, path segment detachment, process worker revival, and service configuration files. |
| `recovery_engine.py` | Core | Policy allowlisting, confidence gate enforcement ($80\%\text{--}100\%$), recovery action planning. |
| `recovery_executor.py` | Core | Cross-process serialization locks, durable incident claims, safety gate validation, dispatching recovery actions. |
| `recovery_history.py` | Core | SQLite-backed transactional incident lifecycle tracking (`BEGIN IMMEDIATE`), deduplication, event logging. |
| `recovery_verification.py` | Core | Independent verification: full $8 \times 7 = 56$ directed host-pair ping sweeps, HTTP probes, STP convergence allowance without mocking. |
| `classify_fault.py` | Telemetry | Translates observable physical and service signals into standardized fault categories with confidence scoring. |
| `detect_service.py` | Telemetry | Background daemon auditing `/api/observe` and `/api/health-probe`, debouncing failures, synchronizing incidents. |
| `power_control.py` | Safety | Persistent dual-gate safety authority (Main Power & Automatic Recovery) with cryptographic CSRF protection and monotonic revisions. |
| `dashboard.py` | UI | Flask web service rendering real-time network health, incident tables, recovery progress, and manual/automatic controls. |
