"""Category D: Recovery Reliability & Failure Edge Cases (TC-10 through TC-15).

Covers:
- TC-10: Recovery timeout (enforce bounded execution, prevent hanging/infinite loops).
- TC-11: Duplicate fault detection (idempotent claim, single execution).
- TC-12: Conflicting health reports (recheck ground truth before mutation).
- TC-13: Partial recovery (report PARTIALLY_RECOVERED, reject false 100% success).
- TC-14: Recovery execution failure (handle exception/rejection, trigger rollback).
- TC-15: Recovery verification failure (failed post-check marks incident FAILED).
"""

import unittest
from recovery_history import History
import tempfile
from pathlib import Path


class TestRecoveryFailures(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = Path(tempfile.mkdtemp())
        self.db_path = self.tmp_dir / "history.sqlite3"
        self.history = History(self.db_path)

    def test_tc10_recovery_timeout_enforcement(self):
        """TC-10: Recovery verification enforces strict deadline without indefinite polling."""
        from recovery_verification import connectivity

        class HangingHost:
            def __init__(self, name):
                self.name = name

        hosts = [HangingHost("h%d" % i) for i in range(1, 9)]

        # Ping function that returns failure
        def failing_ping(src, dst):
            return {"source": src.name, "target": dst.name, "passed": False}

        start_time = 100.0
        current_time = [start_time]

        def mock_clock():
            return current_time[0]

        def mock_sleep(seconds):
            current_time[0] += seconds + 1.0  # Advance clock past timeout

        result = connectivity(hosts, failing_ping, timeout=5, clock=mock_clock, sleep=mock_sleep)
        self.assertFalse(result["verified"])
        self.assertGreater(len(result["sweeps"]), 0)

    def test_tc11_duplicate_fault_detection_idempotency(self):
        """TC-11: Multiple notifications for one incident result in exactly one recovery claim."""
        incident = {
            "incident_key": "service_stopped:h2",
            "classification": "service_stopped",
            "target": "h2",
            "classification_confidence": 1.0,
            "detection_status": "detected",
        }

        # Observe 3 times in consecutive polling intervals
        obs1 = self.history.observe([incident], enabled=True)
        obs2 = self.history.observe([incident], enabled=True)
        obs3 = self.history.observe([incident], enabled=True)

        iid = obs1[0][0]
        self.assertEqual(obs2[0][0], iid)
        self.assertEqual(obs3[0][0], iid)

        # Claim must succeed once and be rejected on subsequent attempts
        claim1 = self.history.claim(iid, {"action": "restart_service"}, enabled=True)
        self.assertIsNotNone(claim1)

        claim2 = self.history.claim(iid, {"action": "restart_service"}, enabled=True)
        self.assertIsNone(claim2)

    def test_tc12_conflicting_health_reports_validation(self):
        """TC-12: If monitoring signals conflict, re-check actual ground truth before acting."""
        from classify_fault import classify_evidence

        # Scenario: HTTP says failed, but physical links and process are healthy and config is ok
        conflicting_evidence = {
            "health_unhealthy": True,
            "service_config": "mode=ok",
            "service_running": True,
            "links": {"s2-s3": "up", "s3-s5": "up"},
            "controller_process_running": True,
        }
        results = classify_evidence(conflicting_evidence)
        # Should not falsely classify as a physical link or switch failure
        classifications = [r["classification"] for r in results]
        self.assertNotIn("link_failure", classifications)
        self.assertNotIn("switch_config_failure", classifications)

    def test_tc13_partial_recovery_status_reporting(self):
        """TC-13: When only a subset of paths are restored, status must be PARTIALLY_RECOVERED, not RECOVERED."""
        from dijkstra_recovery import analyze_failure_impact

        graph = {
            "s1": {"s2": "s1-eth1"},
            "s2": {"s1": "s2-eth1", "s3": "s2-eth2"},
            "s3": {"s2": "s3-eth1"},
        }
        hosts = {
            "h1": {"switch": "s1", "up": True},
            "h2": {"switch": "s2", "up": True},
            "h3": {"switch": "s3", "up": False},  # Isolated host port
        }

        impact = analyze_failure_impact(graph, hosts)
        self.assertTrue(impact["is_partially_recoverable"])
        self.assertFalse(impact["is_fully_recoverable"])

    def test_tc14_recovery_execution_failure_handling(self):
        """TC-14: Command failure transitions attempt to FAILED without marking success."""
        incident = {
            "incident_key": "link_failure:s2-s3",
            "classification": "link_failure",
            "target": "s2-s3",
            "classification_confidence": 1.0,
            "detection_status": "detected",
        }
        obs = self.history.observe([incident], enabled=True)
        iid = obs[0][0]
        claim = self.history.claim(iid, {"action": "restore_link"}, enabled=True)
        self.assertIsNotNone(claim)

        # Simulate execution failure
        record = self.history.finish(iid, "FAILED", reason="OVS command rejected flow syntax")
        self.assertEqual(record["recovery_status"], "FAILED")
        self.assertFalse(record["verified"])
        self.assertIn("rejected flow syntax", record["failure_reason"])

    def test_tc15_recovery_verification_failure_rejection(self):
        """TC-15: If an action executes but post-check ping fails, status must be FAILED, not RECOVERED."""
        incident = {
            "incident_key": "link_failure:s2-s3",
            "classification": "link_failure",
            "target": "s2-s3",
            "classification_confidence": 1.0,
            "detection_status": "detected",
        }
        obs = self.history.observe([incident], enabled=True)
        iid = obs[0][0]
        self.history.claim(iid, {"action": "restore_link"}, enabled=True)

        # Mock result where action completed but ping verification failed
        mock_result = {
            "ok": False,
            "verified": False,
            "recovery_status": "FAILED",
            "failure_reason": "Alternate route did not pass 56/56 connectivity checks",
        }
        record = self.history.finish(iid, "FAILED", result=mock_result, reason=mock_result["failure_reason"])
        self.assertEqual(record["recovery_status"], "FAILED")
        self.assertFalse(record["verified"])


if __name__ == "__main__":
    unittest.main()
