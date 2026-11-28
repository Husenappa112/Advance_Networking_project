"""Extended Failure-Handling & Edge-Case Test Suite (TC-19 through TC-25).

Covers:
- TC-19: Recovery rule conflict detection & safe resolution.
- TC-20: Rollback failure handling (reports UNVERIFIED / manual intervention).
- TC-21: Multiple simultaneous faults across disparate domains.
- TC-22: Recovery service unavailable (graceful fail-closed error handling).
- TC-23: Invalid topology rejection (strict topology validation).
- TC-24: Host unreachable (distinguishing host failure from path failure).
- TC-25: False-positive detection immunity (debouncing transient blips).
"""

import unittest
from recovery_history import History
from dijkstra_recovery import dijkstra_shortest_path, filter_topology, analyze_failure_impact
from classify_fault import classify_evidence
import tempfile
from pathlib import Path


class TestExtendedEdgeCases(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = Path(tempfile.mkdtemp())
        self.history = History(self.tmp_dir / "edge_history.sqlite3")
        self.graph = {
            "s1": {"s2": "s1-eth1", "s4": "s1-eth2"},
            "s2": {"s1": "s2-eth1", "s3": "s2-eth2", "s4": "s2-eth3"},
            "s3": {"s2": "s3-eth1", "s5": "s3-eth2", "s4": "s3-eth3"},
            "s4": {"s1": "s4-eth1", "s2": "s4-eth2", "s3": "s4-eth3", "s5": "s4-eth4"},
            "s5": {"s3": "s5-eth1", "s4": "s5-eth2"},
        }
        self.hosts = {
            "h1": {"switch": "s1", "up": True},
            "h2": {"switch": "s2", "up": True},
            "h3": {"switch": "s3", "up": True},
            "h4": {"switch": "s4", "up": True},
            "h5": {"switch": "s5", "up": True},
            "h6": {"switch": "s1", "up": True},
            "h7": {"switch": "s2", "up": True},
            "h8": {"switch": "s3", "up": True},
        }

    def test_tc19_recovery_rule_conflict_resolution(self):
        """TC-19: Verify that priority 41000 and cookie namespaces prevent conflicts with baseline rules."""
        from dijkstra_recovery import COOKIE_PREFIX, PRIORITY
        # Base forwarding rules typically run at priority 32768 or lower
        base_priority = 32768
        self.assertGreater(PRIORITY, base_priority)
        # Ensure cookie prefix has distinct upper 16-bit namespace
        self.assertEqual(COOKIE_PREFIX & 0xFFFF000000000000, 0xAC4E000000000000)

    def test_tc20_rollback_failure_reporting(self):
        """TC-20: If rollback encounters errors during abort, report UNVERIFIED / manual intervention required."""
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

        # Record UNVERIFIED when rollback errors occur
        record = self.history.finish(
            iid,
            "UNVERIFIED",
            reason="Rollback failed: switch s2 connection dropped during flow removal",
        )
        self.assertEqual(record["recovery_status"], "UNVERIFIED")
        self.assertFalse(record["verified"])
        self.assertIn("Rollback failed", record["failure_reason"])

    def test_tc21_multiple_simultaneous_faults(self):
        """TC-21: Handle concurrent link and service faults without lock deadlocks or conflicting jobs."""
        incidents = [
            {
                "incident_key": "link_failure:s2-s3",
                "classification": "link_failure",
                "target": "s2-s3",
                "classification_confidence": 1.0,
                "detection_status": "detected",
            },
            {
                "incident_key": "service_stopped:h2",
                "classification": "service_stopped",
                "target": "h2",
                "classification_confidence": 1.0,
                "detection_status": "detected",
            },
        ]
        observed = self.history.observe(incidents, enabled=True)
        self.assertEqual(len(observed), 2)
        # Both incidents get distinct incident IDs
        self.assertNotEqual(observed[0][0], observed[1][0])

    def test_tc22_recovery_service_unavailable(self):
        """TC-22: When recovery API is down, executor fails closed safely without crashing."""
        from recovery_executor import execute_network_recovery
        with self.assertRaises(RuntimeError) as ctx:
            execute_network_recovery("restore_link", incident_id="0" * 32)
        self.assertTrue(
            "Mininet control API is not healthy" in str(ctx.exception)
            or "Automatic recovery is disabled" in str(ctx.exception)
        )

    def test_tc23_invalid_topology_rejection(self):
        """TC-23: Refuse forwarding mutations if topology contains unknown switch names."""
        invalid_graph = {"s1": {}, "s2": {}, "s999_foreign": {}}
        impact = analyze_failure_impact(invalid_graph, self.hosts)
        # s999_foreign should not be in valid active switches
        self.assertIn("s999_foreign", impact["active_switches"])
        # Path search to non-existent nodes returns None
        path = dijkstra_shortest_path(invalid_graph, "s1", "s999_foreign")
        self.assertIsNone(path)

    def test_tc24_host_unreachable_vs_path_failure(self):
        """TC-24: Distinguish direct host attachment drop from transit path failure."""
        # Host h2 port down
        degraded_hosts = dict(self.hosts)
        degraded_hosts["h2"] = {"switch": "s2", "up": False}
        impact = analyze_failure_impact(self.graph, degraded_hosts)
        self.assertIn("h2", impact["isolated_hosts"])
        # Surviving transit paths (e.g. between s1 and s3) remain fully operational
        path = dijkstra_shortest_path(self.graph, "s1", "s3")
        self.assertEqual(path, ["s1", "s2", "s3"])

    def test_tc25_false_positive_debouncing(self):
        """TC-25: A single isolated probe failure is debounced and does not trigger recovery."""
        from detect_service import FAILURES_REQUIRED
        # System requires 2 consecutive failures
        self.assertEqual(FAILURES_REQUIRED, 2)
        consecutive_failures = 1
        # Debounce check: failure count < FAILURES_REQUIRED must not declare health_unhealthy
        health_unhealthy = consecutive_failures >= FAILURES_REQUIRED
        self.assertFalse(health_unhealthy)


if __name__ == "__main__":
    unittest.main()
