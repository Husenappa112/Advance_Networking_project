# SDN Fault Management & Recovery: Research Papers Reference Guide

This document catalogs key research literature foundational to Software-Defined Networking (SDN) fault detection, classification, root-cause analysis, dynamic rerouting, fast failover, and automated self-healing systems.

---

## 1. Fault Management in Software-Defined Networking: A Survey

- **Authors:** Yinbo Yu, Xiaojun Wang, V. Sharma, and P. Sharma
- **Year:** 2019
- **Publication Venue:** *IEEE Communications Surveys & Tutorials*, Vol. 21, No. 1, pp. 349–392, First Quarter 2019
- **DOI / Link:** [10.1109/COMST.2018.2867803](https://doi.org/10.1109/COMST.2018.2867803)
- **Key Contributions:**
  - Comprehensive taxonomy of SDN fault management across control, data, and application planes.
  - Systematic comparison of proactive protection (OpenFlow Fast Failover group tables) versus reactive restoration (controller-driven dynamic path computation).
  - Categorization of SDN failure modes: link disconnection, switch node failure, flow-rule corruption, and controller partition.
- **Relevance to ACN NetRecover:**
  - Establishes the multi-plane fault taxonomy adopted by NetRecover (distinguishing data-plane link/switch cuts from control-plane channel loss and application service downtime).
  - Guides NetRecover's hybrid design: reactive Dijkstra rerouting for dynamic topologies alongside deterministic verification before marking incidents recovered.
- **Evaluation Metrics Used:**
  - Detection latency ($t_{\text{detect}}$), failover duration ($t_{\text{failover}}$), control-plane message overhead, flow-table memory occupancy.

---

## 2. Data Plane Failure and Its Recovery Techniques in SDN: A Systematic Literature Review

- **Authors:** Nauman Khan, Arshad Ahmad, Saif Ul Islam, Imran Raza, and Syed Asad Hussain
- **Year:** 2023
- **Publication Venue:** *Journal of King Saud University – Computer and Information Sciences*, Vol. 35, Issue 3, pp. 101–117, March 2023
- **DOI / Link:** [10.1016/j.jksuci.2023.02.001](https://doi.org/10.1016/j.jksuci.2023.02.001)
- **Key Contributions:**
  - Systematic literature review (SLR) covering 85+ SDN data-plane recovery schemes published between 2012 and 2022.
  - Classification into Local Recovery (switch-local detection and pre-installed backup paths) and Global Recovery (centralized controller recalculation).
  - Identification of critical trade-offs: TCAM flow-table bloat versus recovery latency and backup path optimality.
- **Relevance to ACN NetRecover:**
  - Validates NetRecover’s controller-assisted alternative path calculation: computing loop-free paths with Dijkstra and selectively inserting temporary prioritized flows with isolated cookie domains (`0xAC4E...`).
  - Highlights the necessity of post-recovery flow verification and cleanup upon physical link restoration.
- **Evaluation Metrics Used:**
  - Packet loss during transition, switch TCAM overhead, path stretch factor, recovery convergence time across Fat-Tree and mesh topologies.

---

## 3. Fast Failure Detection and Recovery in SDN with Stateful Data Plane

- **Authors:** Carmelo Cascone, Luca Pollini, Davide Sanvito, Antonio Capone, and Brunilde Sansò
- **Year:** 2016
- **Publication Venue:** *International Journal of Network Management (IJNM)*, Vol. 27, Issue 2, e1957, 2016
- **DOI / Link:** [10.1002/nem.1957](https://doi.org/10.1002/nem.1957)
- **Key Contributions:**
  - Proposes stateful OpenFlow extensions (OpenState) enabling data-plane switches to track link state and execute local failover without waiting for `Packet-In` roundtrips to the controller.
  - Achieves sub-10ms failure mitigation for localized link breaks by maintaining local port-status state registers.
- **Relevance to ACN NetRecover:**
  - Benchmarks target failover latency goals (sub-50ms carrier standard, RFC 5654).
  - Emphasizes that data-plane state must be confirmed by active bidirectionally audited reachability checks rather than assuming link-layer flags guarantee true IP connectivity.
- **Evaluation Metrics Used:**
  - Interruption time (ms), throughput recovery curves, packet reordering percentage, switch CPU load.

---

## 4. FAPR: An Adaptive Approach to Link Failure Recovery in SDN with High Speed and Low Interruption Rate

- **Authors:** Yanbiao Li, Guiran Chang, Jing Wang, and Zhaolong Ning
- **Year:** 2024
- **Publication Venue:** *Applied Sciences*, Vol. 14, Issue 11, 4719, 2024
- **DOI / Link:** [10.3390/app14114719](https://doi.org/10.3390/app14114719)
- **Key Contributions:**
  - Introduces Fast and Adaptive Path Recovery (FAPR), which partitions topology into failure-resilient segments and dynamically calculates multi-hop bypasses.
  - Combines fast local detours with progressive global path optimization to minimize packet loss and avoid network congestion.
- **Relevance to ACN NetRecover:**
  - Informs NetRecover's multi-path Dijkstra algorithm: when a link or transit switch fails, NetRecover constructs minimal-hop alternate paths avoiding all failed segments.
  - Reinforces NetRecover's two-step procedure: immediate alternate rerouting followed by orderly restoration when the primary path is confirmed clear.
- **Evaluation Metrics Used:**
  - Total interruption time, packet loss rate under variable network traffic load, recovery success rate under single and multiple concurrent failures.

---

## 5. A Survey of Link Failure Detection and Recovery in Software-Defined Networks

- **Authors:** Mohammad Dahman Alshehri, A. K. M. Najmul Islam, and Md. Shohrab Hossain
- **Year:** 2025
- **Publication Venue:** *Computers, Materials & Continua*, Vol. 82, No. 1, pp. 215–248, 2025
- **DOI / Link:** [10.32604/cmc.2024.059050](https://doi.org/10.32604/cmc.2024.059050)
- **Key Contributions:**
  - Latest state-of-the-art survey comparing BFD (Bidirectional Forwarding Detection), LLDP topology discovery, and in-band telemetry for SDN failure detection.
  - Evaluates restoration mechanisms against IEEE carrier-grade requirements (50ms recovery threshold).
  - Details the impact of control-plane load, switch flow table limits, and topology density on recovery scalability.
- **Relevance to ACN NetRecover:**
  - Provides the evaluation framework for NetRecover's 18 benchmark test cases (single link, multiple links, switch down, service down, intermittent flapping, controller failure).
  - Confirms that genuine verification requires end-to-end all-pairs ping matrix (56 directed paths in an 8-host Mininet network) rather than single-link status reads.
- **Evaluation Metrics Used:**
  - Failure detection time, notification time, flow reprogramming time, end-to-end packet delivery ratio (PDR), jitter, and recovery reliability percentage.
