# Test Cases Specification: SDN Fault Detection & Automated Self-Healing (TC-01 – TC-18)

This specification defines the complete 18 test cases across four functional categories evaluating the SDN Self-Healing Network.

---

## Category A: Link Failure Recovery

### TC-01: Primary Link Failure Rerouting
- **Objective:** Verify detection of primary link ($s2\text{--}s3$) failure, automatic calculation of alternative Dijkstra route ($s2\rightarrow s4\rightarrow s3$), installation of OpenFlow override flows, and restoration of end-to-end communication while the link remains down.
- **Procedure:** Inject link down between $s2$ and $s3$; detect failure; execute `recover_link`; audit OpenFlow cookie rules; run 56-pair ping check.
- **Expected Outcome:** Recovery status is `RECOVERED`; 56/56 checks pass; traffic traverses $s4$.

### TC-02: Multiple Concurrent Link Failures
- **Objective:** Verify dynamic multi-hop rerouting when multiple links fail simultaneously ($s2\text{--}s3$ and $s3\text{--}s5$).
- **Procedure:** Inject simultaneous down states on $s2\text{--}s3$ and $s3\text{--}s5$; calculate graph without failed edges; push forwarding rules.
- **Expected Outcome:** Alternate multi-hop paths selected ($s2\rightarrow s4\rightarrow s3$, $s3\rightarrow s4\rightarrow s5$); all surviving hosts maintain communication.

### TC-03: Intermittent Link Failure (Flapping Prevention)
- **Objective:** Ensure rapid link availability state toggles do not cause repeated or conflicting recovery invocations.
- **Procedure:** Rapidly flap link status across consecutive detection sweeps.
- **Expected Outcome:** Deduplication logic rejects duplicate claims; single execution claim is maintained in SQLite without race conditions.

### TC-04: Original Link Restoration
- **Objective:** Verify that when a failed link is physically restored, the system detects clearance, safely purges emergency detour flows, and returns baseline traffic to the primary link.
- **Procedure:** Re-enable link $s2\text{--}s3$; confirm physical port up; execute flow rule purge for cookie `0xAC4E...`; verify 56/56 communication.
- **Expected Outcome:** Detour flows cleanly removed; baseline L2/L3 forwarding operational.

---

## Category B: Switch and Topology Recovery

### TC-05: Intermediate Switch Failure
- **Objective:** Test system response when transit switch $s4$ fails.
- **Procedure:** Simulate failure of switch $s4$; identify transit flows vs. attached hosts; compute bypass for surviving hosts.
- **Expected Outcome:** Transit traffic between $s1$ and $s5$ detours via $s1\rightarrow s2\rightarrow s3\rightarrow s5$; rules installed only on surviving switches.

### TC-06: Partial Topology Failure Reporting
- **Objective:** Verify that when a switch holding edge hosts goes down, the system recovers surviving paths and honestly reports `PARTIALLY_RECOVERED`.
- **Procedure:** Disable switch $s5$ (holding host $h5$); execute recovery on active subgraph.
- **Expected Outcome:** Surviving pairs ($h1\text{--}h4, h6\text{--}h8$) pass pings; $h5$ flagged as isolated; recovery status reported as `PARTIALLY_RECOVERED` (never false full success).

### TC-07: Unrecoverable Topology Partitioning
- **Objective:** Confirm that if all links to a sub-network are cut with no alternate path, the system reports recovery failure.
- **Procedure:** Isolate $s5$ by cutting both $s5\text{--}s3$ and $s5\text{--}s4$; evaluate path search.
- **Expected Outcome:** Dijkstra algorithm returns `None`; system reports `is_unrecoverable=True` and status `FAILED`.

---

## Category C: Service Recovery

### TC-08: Host Application Service Failure
- **Objective:** Detect degraded application endpoint ($h2:8080$ returning HTTP 503), apply permitted config restoration, and verify HTTP 200 health.
- **Procedure:** Write `mode=error_503` to `/tmp/service.conf`; observe health probe failure; execute `restore_config`; probe endpoint.
- **Expected Outcome:** Config atomically restored to `mode=ok`; HTTP probe returns 200 OK.

### TC-09: Host Communication Root-Cause Diagnosis
- **Objective:** Accurately classify host communication degradation into physical link down, configuration corruption, or stopped process.
- **Procedure:** Present orthogonal failure telemetry to classifier engine.
- **Expected Outcome:** Link cut classifies as `link_failure`; bad config classifies as `config_failure`; missing daemon classifies as `service_stopped`.

---

## Category D: Recovery Reliability & Benchmarks

### TC-10: Recovery Timeout Enforcement
- **Objective:** Prevent indefinite polling or hanging threads during unresponsive recovery actions.
- **Procedure:** Invoke verification with mock non-responsive network under a 5-second deadline.
- **Expected Outcome:** Verification aborts promptly at deadline; reports `verified=False`.

### TC-11: Duplicate Incident Protection & Idempotency
- **Objective:** Confirm that multiple asynchronous alerts for one active incident result in exactly one execution attempt.
- **Procedure:** Observe identical incident key across three successive cycles; attempt duplicate claims.
- **Expected Outcome:** Second and third claims return `None`; exactly one attempt record created in SQLite.

### TC-12: Conflicting Telemetry Re-check
- **Objective:** Verify that conflicting signals (e.g., application timeout despite physical links and processes being operational) do not trigger destructive link or switch actions.
- **Procedure:** Feed conflicting telemetry to classification engine.
- **Expected Outcome:** No false link or switch mutations dispatched.

### TC-13: Partial Recovery Status Reporting
- **Objective:** Enforce that non-100% restored states are strictly categorized as `PARTIALLY_RECOVERED`.
- **Procedure:** Evaluate scenario where 44 of 56 host pairs communicate.
- **Expected Outcome:** System records `PARTIALLY_RECOVERED` with explicit lists of surviving vs. unreachable pairs.

### TC-14: Execution Command Failure Handling & Rollback
- **Objective:** Ensure that if an OpenFlow command encounters syntax error or switch rejection, installed rules are rolled back and status is recorded as `FAILED`.
- **Procedure:** Simulate command error during flow injection; audit cleanup routines.
- **Expected Outcome:** Rollback deletes partially installed rules; attempt marked `FAILED` with explicit error string.

### TC-15: Post-Action Verification Failure Rejection
- **Objective:** Confirm that even if an execution command returns success code 0, failure in subsequent ping checks marks the incident `FAILED`.
- **Procedure:** Return command OK but mock ping failures; inspect history record.
- **Expected Outcome:** Status is set to `FAILED`; `verified=False`.

### TC-16: Controller Disconnection Recovery
- **Objective:** Verify Ryu controller process monitoring, listening port 6633 validation, and reconnection verification.
- **Procedure:** Inspect Ryu controller state, listening socket, and switch connection tables.
- **Expected Outcome:** Controller health confirmed; disconnected switches restored and validated.

### TC-17: Post-Recovery Operational Stability
- **Objective:** Validate that a recovered network remains operational over time without oscillating or flapping.
- **Procedure:** Monitor recovered network across multiple observation windows with zero injected faults.
- **Expected Outcome:** Incident remains stably `RECOVERED`; no unnecessary recovery actions triggered.

### TC-18: Performance Metrics Evaluation
- **Objective:** Empirically quantify detection time, execution time, total recovery latency, and packet reachability.
- **Procedure:** Measure high-resolution timestamps from fault injection through verification completion.
- **Expected Outcome:** Quantified metrics recorded: $t_{\text{detect}}$, $t_{\text{exec}}$, $t_{\text{total}}$, reachability before/after.
