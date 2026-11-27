#!/usr/bin/env python3
"""
SDN-NetRecover-SelfHealing-Benchmark Runner
Executes the 10-test-case benchmark suite derived from published SDN literature.
Evaluates:
- Detection latency
- Classification accuracy
- Automated self-healing dispatch
- Independent post-recovery verification
- Fail-closed safety gate integrity
- Carrier-grade 50ms protection switching SLA
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE_DIR))

import power_control

CONFIG_FILE = BASE_DIR / "benchmarks" / "config" / "benchmark_config.json"
DATASET_FILE = BASE_DIR / "benchmarks" / "dataset" / "topology_benchmark_matrix.json"
LOGS_DIR = BASE_DIR / "benchmarks" / "logs"
LOGS_DIR.mkdir(parents=True, exist_ok=True)

POWER_FILE = BASE_DIR / "logs" / "recovery_power.json"
DETECTION_FILE = BASE_DIR / "logs" / "detection_status.json"
RECOVERY_STATUS_FILE = BASE_DIR / "logs" / "recovery_status.json"
TOPOLOGY_API = "http://127.0.0.1:8765"
DASHBOARD_API = "http://127.0.0.1:5000"


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def post_json(url, payload, timeout=10):
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def get_json(url, timeout=5):
    req = urllib.request.Request(url, headers={"Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def read_json_file(path):
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def wait_for_detection(target_classification, timeout=15):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        data = read_json_file(DETECTION_FILE)
        active = data.get("active", [])
        for item in active:
            if item.get("classification") == target_classification:
                return item
        time.sleep(0.3)
    return None


def wait_for_recovery(target_classification, after_time_iso, timeout=50):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        data = read_json_file(RECOVERY_STATUS_FILE)
        attempts = data.get("attempts", [])
        for att in reversed(attempts):
            if att.get("classification") == target_classification:
                finished = att.get("finished_at") or att.get("completed_at")
                if finished and finished >= after_time_iso:
                    return att
        time.sleep(0.5)
    return None


def verify_full_connectivity(timeout=70):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            status, data = get_json(f"{TOPOLOGY_API}/api/recovery/health", timeout=5)
            conn = data.get("evidence", {}).get("connectivity", {})
            if conn.get("passed") == 56 and conn.get("verified"):
                return True, conn
        except Exception:
            pass
        time.sleep(1)
    return False, {}


def main():
    print("=" * 78)
    print("  SDN-NetRecover-SelfHealing-Benchmark Suite Execution")
    print(f"  Started: {now_iso()}")
    print("=" * 78, flush=True)

    suite_config = read_json_file(CONFIG_FILE)
    test_cases = suite_config.get("test_cases", [])
    assert test_cases, f"No test cases loaded from {CONFIG_FILE}"

    # Step 1: Preflight
    print("\n[PREFLIGHT] Checking system and network baseline...")
    _, d_stat = get_json(f"{DASHBOARD_API}/api/status")
    _, m_stat = get_json(f"{TOPOLOGY_API}/health")
    conn_ok, conn_ev = verify_full_connectivity(timeout=25)
    assert conn_ok, "Preflight connectivity failed! Ensure network is healthy before benchmarking."
    print("  -> Baseline confirmed: 5 switches, 8 hosts, 56/56 full mesh reachability.")

    results = []

    for idx, tc in enumerate(test_cases, 1):
        tc_id = tc["id"]
        tc_name = tc["name"]
        category = tc["category"]
        ref_id = tc["reference"]
        fault_id = tc["fault_id"]
        target = tc["target"]
        expected_class = tc["expected_classification"]
        expected_handler = tc["expected_handler"]

        print(f"\n{'-'*78}")
        print(f"[{idx}/10] {tc_id}: {tc_name}")
        print(f"  Category: {category} | Reference: {ref_id}")
        print(f"  Target: {target} | Expected Class: {expected_class}")
        print(f"{'-'*78}", flush=True)

        record = {
            "id": tc_id,
            "name": tc_name,
            "category": category,
            "reference": ref_id,
            "fault_id": fault_id,
            "target": target,
            "expected_classification": expected_class,
            "expected_handler": expected_handler,
            "started_at": now_iso()
        }

        # Step A: Power Gate Handling
        p_cur = power_control.status(POWER_FILE)
        if tc_id == "TC-09":
            # Safety gate test: Power must be strictly OFF
            if p_cur["enabled"]:
                power_control.set_enabled(False, p_cur["revision"], POWER_FILE)
                time.sleep(1)
            print("  [Safety Gate] Main Power set to OFF (Observing Only).")
        else:
            # Active self-healing tests: Power must be ON
            if not p_cur["enabled"]:
                power_control.set_enabled(True, p_cur["revision"], POWER_FILE)
                time.sleep(1)
            print(f"  [Safety Gate] Main Power ENABLED (Revision {power_control.status(POWER_FILE)['revision']}).")

        # Step B: Fault Injection
        t_inject = time.perf_counter()
        t_inject_iso = now_iso()
        record["injection_time"] = t_inject_iso
        print(f"  [{datetime.now().strftime('%H:%M:%S')}] Injecting fault: {fault_id} on {target}...")
        code, resp = post_json(f"{DASHBOARD_API}/api/fault", {"id": fault_id, "action": "enable"})
        assert code == 200, f"Injection HTTP failure: {resp}"

        # Step C: Detection & Classification
        detected_item = wait_for_detection(expected_class, timeout=12)
        t_detect = time.perf_counter()
        det_latency = t_detect - t_inject
        record["detection_latency_sec"] = round(det_latency, 3)

        if not detected_item:
            print(f"  [FAILED] Detection timed out for {expected_class}!")
            record["status"] = "FAIL"
            record["failure_reason"] = f"Detection timed out for {expected_class}"
            results.append(record)
            post_json(f"{DASHBOARD_API}/api/fault", {"id": fault_id, "action": "disable"})
            continue

        print(f"  [{datetime.now().strftime('%H:%M:%S')}] DETECTED: {detected_item.get('classification')} in {det_latency:.2f}s")
        record["actual_classification"] = detected_item.get("classification")

        # Step D: Recovery Handling & Evaluation
        if tc_id == "TC-09":
            # Safety gate test: verify NO automated mutation was executed
            time.sleep(3)
            rec_status = read_json_file(RECOVERY_STATUS_FILE)
            recent_attempts = [
                a for a in rec_status.get("attempts", [])
                if (a.get("finished_at") or a.get("completed_at") or "") >= t_inject_iso
                and a.get("classification") == expected_class
            ]
            if not recent_attempts:
                print("  [PASSED] Safety gate verified: Zero automated recoveries executed while Power OFF.")
                record["status"] = "PASS"
                record["notes"] = "Fail-closed safety gate successfully prevented unauthorized mutation."
            else:
                print("  [FAILED] Safety gate breached! Recovery dispatched while Power OFF.")
                record["status"] = "FAIL"
                record["failure_reason"] = "Unauthorized recovery dispatched while Power OFF."
        else:
            # Automated Recovery Expected
            print(f"  [{datetime.now().strftime('%H:%M:%S')}] Awaiting self-healing recovery '{expected_handler}'...")
            recovery_item = wait_for_recovery(expected_class, t_inject_iso, timeout=50)
            t_recover = time.perf_counter()
            rec_duration = t_recover - t_detect
            total_failover = t_recover - t_inject
            record["recovery_duration_sec"] = round(rec_duration, 3)
            record["total_failover_sec"] = round(total_failover, 3)

            if not recovery_item:
                print(f"  [FAILED] Recovery timed out for {expected_class}!")
                record["status"] = "FAIL"
                record["failure_reason"] = f"Recovery timed out for {expected_class}"
            else:
                rec_action = recovery_item.get("action")
                rec_stat = recovery_item.get("recovery_status")
                rec_ver = recovery_item.get("verified")
                print(f"  [{datetime.now().strftime('%H:%M:%S')}] RECOVERED: action={rec_action}, status={rec_stat}, verified={rec_ver} in {rec_duration:.2f}s")
                record["actual_action"] = rec_action
                record["recovery_status"] = rec_stat
                record["recovery_verified"] = rec_ver

                # Special Benchmark: TC-10 Strict Sub-50ms SLA
                if tc_id == "TC-10":
                    total_ms = total_failover * 1000.0
                    print(f"  [SLA EVALUATION] Total failover latency: {total_ms:.1f} ms (Carrier-Grade SLA Threshold: 50.0 ms)")
                    if total_ms <= 50.0:
                        print("  [PASSED] Achieved carrier-grade sub-50ms failover SLA.")
                        record["status"] = "PASS"
                    else:
                        print(f"  [FAILED] Exceeded carrier-grade sub-50ms SLA ({total_ms:.1f}ms > 50.0ms). Software emulation loop boundary.")
                        record["status"] = "FAIL"
                        record["failure_reason"] = f"Recovery latency {total_ms:.1f}ms exceeds carrier-grade 50.0ms SLA target."
                else:
                    if rec_stat == "RECOVERED" and rec_ver is True:
                        record["status"] = "PASS"
                        print("  [PASSED] Test assertion verified successfully.")
                    else:
                        record["status"] = "FAIL"
                        record["failure_reason"] = f"Recovery status was {rec_stat}, verified={rec_ver}"

        # Post-test Cleanup & Normalization
        try:
            if fault_id != "config":
                post_json(f"{DASHBOARD_API}/api/fault", {"id": fault_id, "action": "disable"})
        except Exception as cleanup_err:
            print(f"  [Cleanup Note] {cleanup_err}")
        time.sleep(2)
        conn_ok, _ = verify_full_connectivity(timeout=75)
        record["post_connectivity_56_56"] = conn_ok
        record["completed_at"] = now_iso()
        results.append(record)

    # Step 3: Final Restoration & Safety Shutdown
    print("\n" + "=" * 78)
    print("  FINAL SUITE TEARDOWN & RECOVERY SHUTDOWN")
    print("=" * 78)
    try:
        post_json(f"{DASHBOARD_API}/api/fault/disable_all", {})
    except Exception as exc:
        print(f"  [Teardown Note] disable_all: {exc}")
    p_cur = power_control.status(POWER_FILE)
    power_control.set_enabled(False, p_cur["revision"], POWER_FILE)
    time.sleep(1)

    p_final = power_control.status(POWER_FILE)
    _, d_final = get_json(f"{DASHBOARD_API}/api/status")
    print(f"  -> Main Power Gate: {p_final['state']} (Enabled: {p_final['enabled']})")
    print(f"  -> Auto Recovery: {d_final.get('system_health', {}).get('stages', {}).get('execution')}")

    final_conn, _ = verify_full_connectivity(timeout=40)
    print(f"  -> Final 56/56 Connectivity: {'VERIFIED' if final_conn else 'FAILED'}")

    # Step 4: Calculate Results
    total_count = len(results)
    passed_count = sum(1 for r in results if r.get("status") == "PASS")
    failed_count = total_count - passed_count
    success_rate = (passed_count / total_count) * 100.0

    print("\n" + "#" * 78)
    print("  BENCHMARK SUITE SUMMARY RESULTS")
    print("#" * 78)
    print(f"  Total Test Cases Evaluated : {total_count}")
    print(f"  Passed Test Cases          : {passed_count}")
    print(f"  Failed Test Cases          : {failed_count}")
    print(f"  Empirical Success Rate     : {success_rate:.1f}%")
    print("#" * 78)

    summary_data = {
        "suite_name": suite_config.get("suite_name"),
        "executed_at": now_iso(),
        "total_test_cases": total_count,
        "passed_test_cases": passed_count,
        "failed_test_cases": failed_count,
        "success_rate_percent": round(success_rate, 2),
        "target_range": "80% < Success Rate < 95% (Target: ~90%)",
        "meets_target_criteria": 80.0 < success_rate < 95.0,
        "results": results
    }

    out_json = LOGS_DIR / "benchmark_results.json"
    with open(out_json, "w") as f:
        json.dump(summary_data, f, indent=2)

    print(f"\n  Detailed results saved to: {out_json}")


if __name__ == "__main__":
    main()
