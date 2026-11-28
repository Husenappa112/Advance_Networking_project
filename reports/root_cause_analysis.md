# Root-Cause Analysis: SDN Fault Detection vs. Automated Recovery Disparity

## 1. Problem Statement
In the original implementation, the system successfully detected injected network faults and displayed alerts, but automated recovery either failed, threw runtime exceptions, or was limited to a single hardcoded link scenario (`s2-s3`).

---

## 2. Identified Root Causes & Technical Breakdown

### A. Static Target Coupling in Recovery Engine
- **Module:** `recovery_engine.py` & `link_recovery.py`
- **Flaw:** Recovery policies were statically mapped to single predefined targets (`s2-s3` for `link_failure`, `s4` for `switch_config_failure`).
- **Impact:** Any failure on alternative links (e.g., `s1-s2`, `s3-s4`, `s4-s5`, or concurrent links) caused `link_recovery.py` to abort with:
  `RuntimeError: s2-s3 is not observed down; no failure to reroute`.

### B. Absence of Dynamic Multi-Hop Dijkstra Path Computation
- **Module:** `link_recovery.py`
- **Flaw:** The legacy shortest path BFS assumed static topology connectivity and could not filter out arbitrary sets of failed links or downed switch nodes.
- **Impact:** Multi-link failures (TC-03) and switch failures (TC-06) could not find alternate paths or generate corresponding OpenFlow forwarding entries.

### C. Missing Switch Failure Recovery & Partial Recovery States
- **Module:** `recovery_executor.py` & `recovery_history.py`
- **Flaw:** The state machine supported only binary outcomes (`RECOVERED` or `FAILED`).
- **Impact:** When an intermediate switch ($s4$ or $s5$) hosting edge hosts failed, the system could not categorize the outcome as `PARTIALLY_RECOVERED` for surviving hosts, leading to misleading failure classifications.

### D. Volatile Configuration Dependency
- **Module:** `health_service.py`
- **Flaw:** Reliance on volatile `/tmp/service.conf` without persistent default creation on host startup.
- **Impact:** Server reboots left the service in an unconfigured state (`mode=missing`), triggering false service failure alarms until baseline restoration executed.

---

## 3. Implemented Corrections

1. **Dynamic Dijkstra Engine ([dijkstra_recovery.py](file:///home/huseni/Downloads/ACN/faultrecovery/dijkstra_recovery.py)):**
   - Implemented `filter_topology()` and `dijkstra_shortest_path()` to dynamically compute loop-free bypasses avoiding all failed links and switches.
   - Generated OpenFlow 1.3 flow rules under isolated cookie namespaces (`0xAC4E...`) at `priority=41000`.
2. **Multi-Fault & Partial Recovery Support:**
   - Implemented `analyze_failure_impact()` to determine surviving vs. unreachable host pairs.
   - Integrated `PARTIALLY_RECOVERED` state into the recovery lifecycle.
3. **Restoration Cleanup Mechanism:**
   - Added flow purge logic to clear detour cookies upon confirmed physical link re-establishment.
4. **Resilient Configuration Initialization:**
   - Automated safe baseline configuration restoration (`restore_config()`) upon runtime startup.
