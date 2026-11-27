# Literature Review: SDN Fault Management, Detection & Self-Healing Recovery

## Abstract & Scope
Software-Defined Networking (SDN) centralizes network intelligence in a programmable controller, decoupling control and forwarding planes. While this architecture provides unprecedented traffic agility, it introduces novel vulnerability vectors: data-plane link and switch failures can sever communication, control-plane channel loss isolates switches, and application-layer service halts can degrade distributed services. 

This literature review analyzes state-of-the-art approaches to SDN failure detection, root-cause diagnosis, alternative path calculation, dynamic OpenFlow reprogramming, and independent post-recovery verification.

---

## 1. Comprehensive Comparison of Key Literature

| Research Paper | Fault Detection Approach | Recovery Approach | Evaluation Metrics | Relevance to ACN NetRecover |
|---|---|---|---|---|
| **Yu et al. (2019)**<br>*IEEE COMST*<br>[10.1109/COMST.2018.2867803](https://doi.org/10.1109/COMST.2018.2867803) | LLDP topology polling, Port-Status asynchronous messages, OAM echo probes across multi-plane boundaries | Proactive (Fast Failover groups) vs. Reactive (controller Dijkstra path recalculation & Flow-Mod push) | Detection delay, reroute computation time, control overhead, flow table capacity | Establishes the 3-plane failure model (data, control, service) implemented in NetRecover's multi-domain monitor. |
| **Khan et al. (2023)**<br>*J. King Saud Univ. Comput. Inf. Sci.*<br>[10.1016/j.jksuci.2023.02.001](https://doi.org/10.1016/j.jksuci.2023.02.001) | Periodic BFD heartbeats, active link probes, switch counter anomaly detection | Dynamic path restoration, local bypass pre-computation, TCAM-efficient selective flow updating | Transition packet loss, TCAM entry overhead, path stretch, network availability | Validates NetRecover's cookie-scoped (`0xAC4E...`) rule isolation and selective Dijkstra alternate routing. |
| **Cascone et al. (2016)**<br>*Int. J. Netw. Manag.*<br>[10.1002/nem.1957](https://doi.org/10.1002/nem.1957) | Data-plane stateful registers (OpenState), hardware link-beat tracking without controller roundtrip | Immediate local port failover via stateful data-plane transitions | Failover latency (sub-10ms), packet reordering, throughput recovery, switch CPU load | Informs NetRecover's sub-50ms carrier benchmark SLA and emphasizes independent physical verification. |
| **Li et al. (2024)**<br>*Applied Sciences*<br>[10.3390/app14114719](https://doi.org/10.3390/app14114719) | Segment-based fault localization, asynchronous link-state notification | Fast and Adaptive Path Recovery (FAPR): multi-segment detour calculation avoiding congested links | Total interruption duration, packet loss under load, recovery success rate under multi-faults | Directly inspires NetRecover’s multi-fault alternative path recovery and two-phase restoration workflow. |
| **Alshehri et al. (2025)**<br>*Computers, Materials & Continua*<br>[10.32604/cmc.2024.059050](https://doi.org/10.32604/cmc.2024.059050) | In-band telemetry (INT), BFD fast heartbeats, controller REST health polling | Hybrid protection-restoration with multi-controller failover and dynamic flow migration | Failure detection time, notification time, flow reprogramming time, PDR, jitter, reliability | Provides the formal test framework for NetRecover's 18 benchmark cases and end-to-end all-pairs ping verification. |

---

## 2. Analysis of Recovery Strategies: Protection vs. Restoration

### 2.1 Protection (Proactive Recovery)
In protection schemes (e.g., OpenFlow 1.3 `OFPGT_FF` Fast Failover group tables), backup paths are pre-calculated and pre-installed in switch TCAM tables before any fault occurs. When a port link-down signal is sensed by the switch hardware, the switch immediately diverts traffic to the secondary bucket without consulting the controller.
- **Advantages:** Minimal failover delay ($< 15\,\text{ms}$).
- **Disadvantages:** Significant TCAM consumption, vulnerability to multi-link failures (if the backup path also traverses a failed element), and inability to dynamically balance traffic.

### 2.2 Restoration (Reactive Recovery)
In restoration schemes, the controller receives notification of failure (via OpenFlow `OFPT_PORT_STATUS` or active health probes), computes an optimal alternate path based on current global network state (using Dijkstra or constrained shortest path algorithms), and pushes updated flow rules (`OFPT_FLOW_MOD`).
- **Advantages:** Optimal resource utilization, full resilience against multi-link and complex topology failures, zero backup TCAM bloat during normal operation.
- **Disadvantages:** Higher recovery latency ($50\text{–}250\,\text{ms}$) due to controller communication and flow rule installation roundtrips.

---

## 3. NetRecover Architecture & Alignment with State-of-the-Art

NetRecover bridges the gap between reactive restoration and rigorous scientific verification:
1. **Multi-Domain Detection:** Simultaneously monitors physical datapath links, switch OpenFlow control sessions, host namespace processes, and application HTTP endpoints.
2. **Deterministic Root-Cause Analysis (RCA):** Differentiates between physical link disconnects, switch configuration errors, isolated process halts, and controller disconnects to prevent conflicting or destructive recovery actions.
3. **Dynamic Dijkstra Alternative Routing:** Dynamically computes cycle-free bypasses avoiding all currently failed topology links and switches.
4. **Cookie-Namespace Flow Isolation:** Injects priority override flows (`priority=41000`) under a unique cookie prefix (`0xAC4E...`), ensuring standard L2/L3 forwarding rules are preserved and can be cleanly rolled back upon link restoration.
5. **Rigorous Full-Mesh Verification:** Executes complete directed host-pair ping checks ($8 \times 7 = 56$ paths) and application HTTP probes, rejecting any recovery claim that lacks empirical evidence of restored communication.
