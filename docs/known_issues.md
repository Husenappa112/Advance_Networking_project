# Known Issues, Environmental Constraints & Operational Boundaries

This document catalogs technical limitations, operational boundaries, environmental constraints, and edge cases for the SDN-Based Automatic Fault Detection and Recovery System.

---

## 1. Operating Environment & Process Boundaries

### Dual Python Virtual Environment Topology
- **Dashboard & General Test Environment:** Python 3.13 (`.venv-dashboard`) with Flask 3.1.2.
- **Ryu SDN Controller Environment:** Python 3.9 (`.venv-ryu39`) with Ryu 4.34 and Eventlet 0.30.2.
- **Root Cause & Rationale:** Ryu 4.34 relies on legacy syntax and deprecated network primitives incompatible with Python 3.10+. Decoupling the Ryu controller process into an isolated Python 3.9 runtime avoids dependency conflicts while allowing modern tooling for the dashboard and test harnesses.

### Root Privilege & Mininet Namespace Boundary
- Mininet requires Linux root privileges (`CAP_NET_ADMIN`, `CAP_SYS_ADMIN`) to create network namespaces (`veth` pairs) and manage Open vSwitch bridges.
- Recovery actions involving datapath reconfiguration (e.g., `ovs-vsctl`, `ovs-ofctl`, Mininet process controls) execute via the authenticated Mininet Control API on `http://127.0.0.1:8765`, which runs under appropriate system capabilities behind token and claim validation.

---

## 2. Timing and Convergence Constraints

### Spanning Tree Protocol (STP) & Controller Convergence
- When links transition from DOWN to UP, OpenFlow switches and kernel bridge interfaces experience a transient STP convergence delay ($2\text{--}4\,\text{seconds}$).
- Immediate ping sweeps dispatched instantaneously upon interface up can experience packet loss prior to STP stabilization.
- **Mitigation:** The verification module (`recovery_verification.py`) implements bounded convergence sweeps, tolerating initial STP warmup while requiring a complete, unfragmented 56/56 pass before confirming recovery.

### Telemetry Debouncing vs. Fast Detection Latency
- To avoid false positive flapping on transient network blips, `detect_service.py` requires two consecutive failure observations (`FAILURES_REQUIRED = 2`) with a 1-second polling interval.
- Consequently, fault detection latency averages $\approx 800\,\text{ms}$, which prioritizes stability and false-positive immunity over microsecond detection.

---

## 3. Topology & Physical Edge Constraints

### Unrecoverable Single-Homed Host Cuts
- If an intermediate switch hosting edge nodes (such as switch $s4$ hosting $h4$, or switch $s5$ hosting $h5$) is completely severed or powered down, traffic between surviving switches can be detoured, but directly attached hosts have no redundant physical uplink.
- **Behavior:** The system identifies isolated nodes, restores all surviving inter-switch traffic, and records `PARTIALLY_RECOVERED` rather than falsely claiming 100% full recovery.

### OpenFlow Port Enumeration
- Interface naming conventions in Mininet/OVS (e.g., `s1-eth1`, `s2-eth3`) may not always map to sequential OpenFlow port integers if ports were dynamically detached and re-attached.
- **Mitigation:** `link_recovery.py` and `dijkstra_recovery.py` query actual OpenFlow port numbers directly via `ovs-vsctl get Interface <name> ofport` rather than making static numeric assumptions.
