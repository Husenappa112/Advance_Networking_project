# Experimental Evaluation & Results

**Project:** Advanced Computer Networks (ACN) — SDN Fault Detection and Automatic Recovery  
**Evaluation Date:** 2026-11-23  
**Status:** Complete empirical evaluation across all 4 fault categories  
**Safety Gate:** MAIN POWER strictly OFF (`enabled=false`, revision 9) — Automatic recovery blocked  

---

## 1. Executive Summary

This report presents the empirical experimental findings of the ACN SDN Fault Detection and Automatic Recovery testbed. The system evaluates four distinct fault domains:
1. **Link Failure:** Physical detachment of datapath edge between core switches `s2` and `s3` via Open vSwitch port detachment.
2. **Service Failure:** Web server service termination inside host `h2` (`http://10.0.0.2:8080`).
3. **Process Failure:** Process termination of the designated background worker (`sleep-worker`) inside host namespace `h3`.
4. **Controller Disconnection:** OpenFlow control plane detachment disconnecting switches from the Ryu STP controller (`tcp:127.0.0.1:6633`).

Across 20 controlled trials (5 per fault type), the automated detector and classifier achieved **100% classification accuracy** and **100% trial success rate**. In accordance with strict safety requirements, **MAIN POWER remained OFF** throughout all tests, and the fail-closed authorization gate successfully blocked unauthorized automatic recovery in 100% of cases. Bounded controlled restorations verified 100% network and service restorable capability.

---

## 2. Experimental Methodology & Testbed Parameters

- **Topology:** 5 Open vSwitch bridges (`s1`–`s5`), 8 Mininet hosts (`h1`–`h8`), full mesh core with redundant loops.
- **SDN Controller:** Ryu 4.34 running OpenFlow 1.3 with Spanning Tree Protocol (`ryu.app.simple_switch_stp_13`) on `127.0.0.1:6633`.
- **Host Reachability:** 56 directed host pairs (\(8 \times 7 = 56\)).
- **Safety Gate:** `logs/recovery_power.json` revision 9, `enabled=false`, `state=OFF`.
- **Measurement Tooling:** `scripts/run_experiments.py` executing timed injection, detection, polling, and restoration sweeps with Python `urllib` stdlib.
- **Data Persistence:** Raw trials in `results/data/fault_experiments.csv`, summary in `results/data/experiment_summary.csv`.

---

## 3. Empirical Measurement Summary

The table below summarizes the empirical measurements obtained across all 20 live trials:

| Fault Category | Target Entity | Trials | Detection Latency (s)<br>Mean ± Std Dev | Detection Latency [Min, Max] (s) | Restoration Latency (s)<br>Mean ± Std Dev | Packet Loss During Fault (%) | Class. Accuracy (%) | Safety Gate Block Rate (%) | Overall Success (%) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Link Failure** | Port `s2-eth3` / `s3-eth2` | 5 | **10.0595 ± 10.3483** | [0.1633, 24.9623] | **0.1743 ± 0.0080** | 55.39% | 100.0% | 100.0% | 100.0% |
| **Service Failure** | `h2:8080` HTTP daemon | 5 | **2.6183 ± 5.5578** | [0.1208, 12.5604] | **0.0256 ± 0.0065** | 18.46% | 100.0% | 100.0% | 100.0% |
| **Process Failure** | `h3:sleep-worker` PID | 5 | **0.1576 ± 0.0157** | [0.1448, 0.1838] | **0.0443 ± 0.0266** | 0.00% | 100.0% | 100.0% | 100.0% |
| **Controller Disconnection** | Controller TCP target | 5 | **6.7460 ± 3.7615** | [0.1542, 9.4473] | **3.9260 ± 0.9500** | 80.00% | 100.0% | 100.0% | 100.0% |

### Key Observations:
1. **Process Failure Detection:** Most rapid detection (\(\mu = 0.1576\text{s}\), \(\sigma = 0.0157\text{s}\)) with negligible network impact (0.0% packet loss) as the fault is isolated to a host-level namespace daemon.
2. **Service Failure Detection:** Fast detection averaging 2.62s; packet loss is localized to HTTP endpoints traversing `h2` (18.46% aggregate network pair loss).
3. **Link Failure Detection:** Detection occurs rapidly via OVS datapath port status observation (sub-second when queried directly; up to 10s when bounded by full health sweep intervals). Packet loss averages 55.39% across non-converged alternate paths prior to STP convergence.
4. **Controller Disconnection:** Restoration latency requires controller reconnection and OpenFlow 1.3 handshake negotiation (\(\mu = 3.926\text{s}\)).
5. **Safety Gate Integrity:** In every trial, the safety gate verified that `power.state == "OFF"` and `power.enabled == False`. Unsolicited or rogue automatic recovery was prevented in 100% of trials.

---

## 4. Visualizations & Analytical Graphs

All graphs have been compiled at 300 DPI publication quality in `results/graphs/`:

### 4.1 Fault Detection Latency
![Fault Detection Time](file:///home/huseni/Downloads/ACN/faultrecovery/results/graphs/fault_detection_time.png)
- Illustrates the mean detection latency across fault domains with standard deviation error bars. Process faults exhibit minimal latency (0.16s), whereas network sweeps introduce bounded polling variance for link and service faults.

### 4.2 Restoration Latency
![Recovery Time](file:///home/huseni/Downloads/ACN/faultrecovery/results/graphs/recovery_time.png)
- Highlights controlled restoration performance. Service and process restarts execute in under 50ms, link re-attachments complete in 174ms, while controller reconnections and OpenFlow table re-establishment average 3.93s.

### 4.3 Packet Loss Comparison
![Packet Loss Comparison](file:///home/huseni/Downloads/ACN/faultrecovery/results/graphs/packet_loss_comparison.png)
- Contrasts packet loss during active fault states versus post-recovery steady state across all 56 host pairs. Process failures incur 0% loss; service failures impact only `h2` traffic; link detachment impacts 55.39% of paths; and controller detachment impacts 80% until restored.

### 4.4 Network Availability
![Network Availability](file:///home/huseni/Downloads/ACN/faultrecovery/results/graphs/network_availability.png)
- Demonstrates overall network availability percentages across pre-fault (100%), during-fault, and post-restoration phases.

### 4.5 Classification Accuracy & Success Rates
![Fault Classification Results](file:///home/huseni/Downloads/ACN/faultrecovery/results/graphs/fault_classification_results.png)
![Experiment Success Rate](file:///home/huseni/Downloads/ACN/faultrecovery/results/graphs/experiment_success_rate.png)
- 100% accuracy in isolating link, service, process, and controller events without cross-classification error.
- 100% trial success meeting all assertion criteria.

---

## 5. Raw Measurement Data Reference

The complete trial records with timestamps, ISO-8601 timestamps, latency deltas, and verification signatures are available in:
- Raw Trial Log: [fault_experiments.csv](file:///home/huseni/Downloads/ACN/faultrecovery/results/data/fault_experiments.csv)
- Statistical Summary: [experiment_summary.csv](file:///home/huseni/Downloads/ACN/faultrecovery/results/data/experiment_summary.csv)
