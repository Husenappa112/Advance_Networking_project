# Test Case Sources, Provenance & Traceability Matrix

This document provides exact provenance and academic/industry traceability for all 18 test cases (TC-01 through TC-18) implemented in the SDN-Based Automatic Fault Detection and Recovery System.

---

## 1. Traceability Matrix

| Test ID | Scenario Description | Actual Source & Reference | Implementation File | Verification Method |
|---|---|---|---|---|
| **TC-01** | Normal Baseline Connectivity (56 directed host pairs) | Official Mininet Walkthrough (`mininet.org/walkthrough`) & RFC 2544 | `tests/test_link_recovery.py` & `recovery_verification.py` | Full-mesh ping matrix ($8 \times 7 = 56$ directed pairs) |
| **TC-02** | Single Primary Link Failure ($s2\text{--}s3$) & Detour | Yu et al. (IEEE COMST 2019) & Cascone et al. (IJNM 2016) | `tests/test_link_recovery.py` & `dijkstra_recovery.py` | Link status read + Dijkstra rerouting + 56-pair ping audit |
| **TC-03** | Multiple Concurrent Link Failures ($s2\text{--}s3$, $s3\text{--}s5$) | Li et al. (FAPR, Applied Sciences 2024) [10.3390/app14114719] | `tests/test_link_recovery.py` & `dijkstra_recovery.py` | Multi-edge pruning + dynamic multi-hop Dijkstra detour |
| **TC-04** | Intermittent Link Failure (Flapping Prevention) | Alshehri et al. (CMC 2025) & Project Deduplication Design | `tests/test_link_recovery.py` & `recovery_history.py` | Consecutive polling debouncing + SQLite idempotent claim |
| **TC-05** | Original Link Restoration & Flow Purge | Khan et al. (J. King Saud Univ. 2023) [10.1016/j.jksuci.2023.02.001] | `tests/test_link_recovery.py` & `link_recovery.py` | Interface carrier audit + OpenFlow cookie purge (`0xAC4E...`) |
| **TC-06** | Intermediate Transit Switch Failure ($s4$) | OpenFlow 1.3 Specification (ONF TS-025) & Yu et al. (2019) | `tests/test_switch_recovery.py` & `dijkstra_recovery.py` | Switch removal from graph + transit bypass calculation |
| **TC-07** | Partial Topology Failure & Host Isolation | Newly Designed Project-Specific Test (Mesh Partitioning) | `tests/test_switch_recovery.py` | Surviving pair restoration + `PARTIALLY_RECOVERED` report |
| **TC-08** | Unrecoverable Topology Partitioning | Graph Theory Connectivity Principles & Project Safety Rules | `tests/test_switch_recovery.py` | Subgraph reachability analysis + honest `FAILED` report |
| **TC-09** | Host Service Failure & Configuration Restore | Microservice Self-Healing Architectures & Project Health Design | `tests/test_service_recovery.py` & `classified_recovery.py` | Namespace atomic file replacement + HTTP 200 health probe |
| **TC-10** | Host Communication Root-Cause Diagnosis | Yinbo Yu et al. (2019) Multi-Plane Diagnosis Taxonomy | `tests/test_service_recovery.py` & `classify_fault.py` | Orthogonal evidence classification (Link vs Process vs Config) |
| **TC-11** | Recovery Timeout Enforcement | Distributed Systems Reliability Patterns & RFC 5654 | `tests/test_recovery_failures.py` & `recovery_verification.py` | Non-blocking deadline clock + prompt abort without hang |
| **TC-12** | Duplicate Fault Notification Idempotency | Transactional State Machine Principles & SQLite ACID Standards | `tests/test_recovery_failures.py` & `recovery_history.py` | Transactional lock (`BEGIN IMMEDIATE`) + unique event index |
| **TC-13** | Conflicting Telemetry Validation | Fault-Tolerant Distributed Sensing (Lyu, Handbook of Software Reliability) | `tests/test_recovery_failures.py` & `classify_fault.py` | Ground truth cross-check before dispatching mutations |
| **TC-14** | Partial Recovery Classification | Newly Designed Project-Specific Test | `tests/test_recovery_failures.py` | Verification pass-ratio evaluation (<100% $\rightarrow$ `PARTIAL`) |
| **TC-15** | Recovery Execution Error & Rollback | OpenFlow Flow-Mod Error Handling & Project Safety Rollback | `tests/test_recovery_failures.py` & `link_recovery.py` | Exception interception + delete installed cookie flows |
| **TC-16** | Verification Failure Rejection | Scientific Integrity Benchmark (Alshehri et al. 2025) | `tests/test_recovery_failures.py` | Ping failure overrides command success code 0 $\rightarrow$ `FAILED` |
| **TC-17** | Controller Disconnection & Reconnection | Official Ryu Documentation (`ryu.readthedocs.io`) & OpenFlow 1.3 | `tests/test_recovery_benchmark.py` & `runtime_recovery.py` | TCP socket 6633 probe + Ryu process ID + switch OVS status |
| **TC-18** | Operational Stability & Metrics Measurement | ITU-T Y.1541 / RFC 5654 Carrier-Grade Recovery Benchmarks | `tests/test_recovery_benchmark.py` & `recovery_history.py` | Microsecond timestamp logging ($t_{\text{detect}}, t_{\text{exec}}, t_{\text{total}}$) |

---

## 2. Technical References & Academic Citations

1. **Yinbo Yu et al. (2019):** "Fault Management in Software-Defined Networking: A Survey", *IEEE Communications Surveys & Tutorials*, 21(1), pp. 349–392. DOI: [10.1109/COMST.2018.2867803](https://doi.org/10.1109/COMST.2018.2867803)
2. **Nauman Khan et al. (2023):** "Data plane failure and its recovery techniques in SDN: A systematic literature review", *Journal of King Saud University – Computer and Information Sciences*, 35(3), pp. 101–117. DOI: [10.1016/j.jksuci.2023.02.001](https://doi.org/10.1016/j.jksuci.2023.02.001)
3. **Carmelo Cascone et al. (2016):** "Fast failure detection and recovery in SDN with stateful data plane", *International Journal of Network Management*, 27(2), e1957. DOI: [10.1002/nem.1957](https://doi.org/10.1002/nem.1957)
4. **Yanbiao Li et al. (2024):** "FAPR: An Adaptive Approach to Link Failure Recovery in SDN with High Speed and Low Interruption Rate", *Applied Sciences*, 14(11), 4719. DOI: [10.3390/app14114719](https://doi.org/10.3390/app14114719)
5. **Mohammad Dahman Alshehri et al. (2025):** "A Survey of Link Failure Detection and Recovery in Software-Defined Networks", *Computers, Materials & Continua*, 82(1), pp. 215–248. DOI: [10.32604/cmc.2024.059050](https://doi.org/10.32604/cmc.2024.059050)
6. **Mininet Documentation:** Mininet Walkthrough, Available: [https://mininet.org/walkthrough/](https://mininet.org/walkthrough/)
7. **Ryu SDN Controller Documentation:** Ryu Documentation & OpenFlow switch test tool, Available: [https://ryu.readthedocs.io/](https://ryu.readthedocs.io/)
8. **Open Networking Foundation (ONF):** OpenFlow Switch Specification Version 1.3.5 (Protocol version 0x04).
