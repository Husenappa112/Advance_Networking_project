# Fault Recovery Workflow: Lifecycle, State Transitions & Verification

## 1. Complete Self-Healing Lifecycle

The NetRecover system enforces a strict 7-stage state-transition lifecycle from fault event detection through root-cause analysis, dynamic rerouting, and empirical verification.

```mermaid
stateDiagram-v2
    [*] --> DETECTED: Telemetry Anomaly Observed
    DETECTED --> CLASSIFIED: Deterministic Signature Match
    CLASSIFIED --> ANALYZED: Failure Impact & Root Cause Analysis
    ANALYZED --> RECOVERY_SELECTED: Strategy Determined (Dijkstra / Restore / Restart)
    RECOVERY_SELECTED --> RECOVERY_EXECUTING: Safety Gate Checked & Claim Acquired
    RECOVERY_EXECUTING --> VERIFYING: OpenFlow Rules Pushed / Action Dispatched
    VERIFYING --> RECOVERED: 56/56 Directed Pings & HTTP 200 Confirmed
    VERIFYING --> PARTIALLY_RECOVERED: Surviving Subset Restored (Direct Host Isolated)
    VERIFYING --> FAILED: Verification Check Fails or Timeout
    FAILED --> [*]
    PARTIALLY_RECOVERED --> [*]
    RECOVERED --> [*]
```

### Stage Descriptions

1. **DETECTED:** Anomaly observed via telemetry polling (`/api/observe`, `/api/health-probe`). Telemetry counters are debounced across consecutive failure intervals (`FAILURES_REQUIRED = 2`) to eliminate transient noise.
2. **CLASSIFIED:** The raw evidence is matched against deterministic rules in `classify_fault.py` and categorized (`link_failure`, `switch_config_failure`, `service_stopped`, `process_failure`, `controller_disconnection`). A confidence score ($0.80\text{--}1.0$) is calculated.
3. **ANALYZED:** The failure impact is evaluated against the active graph in `dijkstra_recovery.py`. Affected switches, links, and isolated host endpoints are mapped. The root cause is categorized as physical link disconnect, switch disconnection, host process failure, or configuration error.
4. **RECOVERY_SELECTED:** The recovery strategy is selected based on topology availability:
   - For link/switch failures with alternate paths: **Dijkstra Dynamic Detour Rerouting** installing prioritized OpenFlow 1.3 rules under cookie namespace `0xAC4E...`.
   - For cleared physical links: **Failed Link Restoration** removing temporary override cookies.
   - For stopped processes/services: **Targeted Safe Process/Config Restoration**.
5. **RECOVERY_EXECUTING:** The recovery executor checks the persistent safety gates (Main Power and Automatic Recovery). An exclusive transactional lock (`BEGIN IMMEDIATE`) is acquired on SQLite, and actions are dispatched to the Mininet/OVS control API.
6. **VERIFYING:** Bounded active verification is conducted using empirical tests:
   - Full-mesh directed ping sweeps across all $8 \times 7 = 56$ host pairs.
   - Flow-table dumps checking rule presence and packet counters (`n_packets > 0`).
   - HTTP status code checks (`200 OK`) across network namespaces.
7. **TERMINAL STATES:**
   - **RECOVERED:** Full communication restored ($56/56$ ping checks passed, services responding).
   - **PARTIALLY_RECOVERED:** Surviving hosts restored, while directly disconnected hosts are documented.
   - **FAILED:** Action failed, timed out, or post-check pings failed. No false success is ever reported.

---

## 2. Comparison of Functional Concepts

| Phase | Definition | Scope in NetRecover |
|---|---|---|
| **Fault Injection** | Deliberate introduction of controlled failure conditions (disabling interface, stopping daemon, modifying config). | Triggered via dashboard buttons or automated test harnesses. |
| **Fault Detection** | Continuous passive and active observation detecting state changes without human input. | Executed by `detect_service.py` polling `/api/observe` every second. |
| **Fault Classification** | Categorizing the detected condition into standard taxonomy with confidence metrics. | Performed by `classify_fault.py` using physical evidence (ports, PIDs, HTTP codes). |
| **Fault Diagnosis (RCA)** | Determining the underlying root cause and evaluating network impact. | Analyzes topological reachability, isolates affected pairs, and determines whether alternate paths exist. |
| **Fault Recovery** | Mitigating the impact of the fault to restore traffic flow (e.g. dynamic alternate routing). | Computes Dijkstra detour and installs prioritized OpenFlow rules while the failed link remains down. |
| **Network Restoration** | Returning the primary network components to their original baseline configuration. | Re-enables the physical link, verifies port readiness, and cleans up emergency detour flow rules. |
| **Recovery Verification** | Empirical end-to-end testing confirming that actual communication is functional. | Executes all-pairs pings (56 paths) and HTTP probes; rejects recovery if checks fail. |
