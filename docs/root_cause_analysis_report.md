# Root-Cause Analysis Report: SDN Fault Detection vs. Recovery Disparity

## Executive Summary
This report analyzes why the SDN-Based Automatic Fault Detection and Recovery System consistently detects and classifies faults but previously exhibited limitations and reliability issues during automated recovery.

---

## 1. Why Fault Detection Works Reliably
The detection and classification subsystem in `detect_service.py` and `classify_fault.py` functions as designed due to:
1. **Decoupled Telemetry Ingestion:** `detect_service.py` executes a continuous polling loop fetching physical port state, OVS bridge configurations, controller socket status, and application HTTP probes from Mininet API endpoints (`/api/observe`, `/api/health-probe`).
2. **Deterministic Rule Engine:** `classify_fault.py` isolates observable telemetry from user injection flags, mapping raw physical evidence to discrete fault categories (`link_failure`, `switch_config_failure`, `service_stopped`, `process_failure`, `controller_disconnection`).
3. **Debounced Failure Counting:** Transient network blips are filtered through failure thresholding (`FAILURES_REQUIRED = 2`) before declaring incidents, avoiding flapping false positives.
4. **Persistent JSON/SQLite Observation:** Detected incidents are recorded into `logs/detection_status.json` and `logs/recovery_history.sqlite3` with stable event IDs.

---

## 2. Root Cause of Recovery Deficiencies

### Issue A: Hardcoded Targets and Topology Assumptions
- In `recovery_engine.py`, recovery policies were statically mapped to single predefined targets:
  - `link_failure` $\rightarrow$ statically targeted `"s2-s3"`.
  - `switch_config_failure` $\rightarrow$ statically targeted `"s4"`.
  - `path_failure` $\rightarrow$ statically targeted `"s3-s5"`.
- In `link_recovery.py`, the rerouting function strictly checked:
  `failed = [up for a, b, up in edges if {a, b} == {'s2', 's3'}]`
  If any other link in the network failed (e.g., `s1-s2`, `s3-s4`, `s4-s5`, or concurrent links), the handler aborted with `RuntimeError: s2-s3 is not observed down`.

### Issue B: Lack of Dynamic Multi-Hop Dijkstra Alternative Path Engine
- While a basic BFS path search existed in `link_recovery.py`, it was not generic:
  - It did not accept arbitrary lists of failed edges or failed switch nodes.
  - It did not compute loop-free forwarding tables across all 5 switches dynamically.
  - It did not support multi-link failure scenarios (TC-02) or unrecoverable topology partitioning (TC-07).

### Issue C: Absence of Switch Failure Recovery & Partial Recovery Handling
- Switch failure (TC-05, TC-06) was not implemented as an automated recovery strategy.
- When an intermediate switch fails:
  - Transit traffic traversing that switch must be detoured through surviving switches.
  - Hosts directly homed to the failed switch cannot be reached; the system previously lacked a `PARTIALLY_RECOVERED` state and either hung or falsely claimed failure.

### Issue D: Incomplete Recovery Lifecycle & Missing Telemetry Metrics
- The recovery lifecycle previously jumped from `CLASSIFIED` directly to `RECOVERING` and `RECOVERED/FAILED`.
- It omitted intermediate states:
  - `ANALYZED` (Root-cause analysis distinguishing application vs. transport).
  - `RECOVERY_SELECTED` (Alternative path vs. direct restoration).
  - `VERIFYING` (Post-execution empirical ping & HTTP audit).
  - `PARTIALLY_RECOVERED` (When surviving subsets are restored).
- Metrics such as detection duration, recovery execution duration, total recovery time, and packet delivery ratio were not systematically recorded in the incident record.

### Issue E: Lack of Structured Benchmark Test Suite
- Existing tests were scattered across root test files (`test_link_recovery.py`, `test_service_recovery.py`, etc.) without a unified test harness for the 18 required benchmark test cases (TC-01 through TC-18).

---

## 3. Required Architectural Fixes

1. **Generic Dynamic Dijkstra Engine (`dijkstra_recovery.py` / updated `link_recovery.py`):**
   - Dynamically identify all currently failed links and switches from live topology state.
   - Run Dijkstra's algorithm on the active topology graph excluding all failed elements.
   - Generate OpenFlow 1.3 rules with unique cookie namespace (`0xAC4E...`) and install via OVS/Ryu.
   - Detect topology partitions and fail gracefully without routing loops.

2. **Failed Link Restoration Mechanism:**
   - Provide explicit restoration verification that detects when a link is physically re-enabled, removes temporary override flow rules, and confirms standard baseline forwarding.

3. **Switch Failure & Partial Recovery Engine:**
   - Identify switch failures, reroute surviving host pairs, and accurately report `PARTIALLY_RECOVERED` with explicit lists of surviving vs. isolated hosts.

4. **Expanded Lifecycle in Recovery Engine & History:**
   - Support `DETECTED → CLASSIFIED → ANALYZED → RECOVERY_SELECTED → RECOVERY_EXECUTING → VERIFYING → RECOVERED / PARTIALLY_RECOVERED / FAILED`.
   - Record comprehensive timestamps, durations, root-cause notes, and verification evidence.

5. **Complete Modular Test Suite (`tests/`):**
   - Implement TC-01 through TC-18 with rigorous unit and integration tests.
