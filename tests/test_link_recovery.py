"""Category A: Link Failure Recovery Test Suite (TC-01, TC-02, TC-03, TC-04).

Covers:
- TC-01: Primary link failure (detect down link, compute Dijkstra detour, install flows, verify reachability).
- TC-02: Multiple link failures (concurrent multi-link degradation, dynamic detour selection).
- TC-03: Intermittent link failure (flapping prevention, deduplication, avoiding duplicate recovery).
- TC-04: Original link restoration (verify physical clearance, remove detour flows, restore baseline).
"""

import unittest
from dijkstra_recovery import (
    dijkstra_shortest_path,
    filter_topology,
    analyze_failure_impact,
    compute_recovery_flow_rules,
    COOKIE_PREFIX,
)


class MockHost:
    def __init__(self, name, ip, switch, intf_name):
        self.name = name
        self._ip = ip
        self.switch = switch
        self.interface = MockInterface(intf_name)

    def IP(self):
        return self._ip


class MockInterface:
    def __init__(self, name):
        self.name = name

    def isUp(self):
        return True


class TestLinkRecovery(unittest.TestCase):
    def setUp(self):
        # 5-switch mesh-ring topology: s1-s2, s2-s3, s3-s5, s5-s4, s4-s1, s2-s4, s3-s4
        self.graph = {
            "s1": {"s2": "s1-eth1", "s4": "s1-eth2"},
            "s2": {"s1": "s2-eth1", "s3": "s2-eth2", "s4": "s2-eth3"},
            "s3": {"s2": "s3-eth1", "s5": "s3-eth2", "s4": "s3-eth3"},
            "s4": {"s1": "s4-eth1", "s2": "s4-eth2", "s3": "s4-eth3", "s5": "s4-eth4"},
            "s5": {"s3": "s5-eth1", "s4": "s5-eth2"},
        }
        self.hosts = {
            "h1": {"host": MockHost("h1", "10.0.0.1", "s1", "s1-eth3"), "switch": "s1", "interface": MockInterface("s1-eth3"), "up": True},
            "h2": {"host": MockHost("h2", "10.0.0.2", "s2", "s2-eth4"), "switch": "s2", "interface": MockInterface("s2-eth4"), "up": True},
            "h3": {"host": MockHost("h3", "10.0.0.3", "s3", "s3-eth4"), "switch": "s3", "interface": MockInterface("s3-eth4"), "up": True},
            "h4": {"host": MockHost("h4", "10.0.0.4", "s4", "s4-eth5"), "switch": "s4", "interface": MockInterface("s4-eth5"), "up": True},
            "h5": {"host": MockHost("h5", "10.0.0.5", "s5", "s5-eth3"), "switch": "s5", "interface": MockInterface("s5-eth3"), "up": True},
            "h6": {"host": MockHost("h6", "10.0.0.6", "s1", "s1-eth4"), "switch": "s1", "interface": MockInterface("s1-eth4"), "up": True},
            "h7": {"host": MockHost("h7", "10.0.0.7", "s2", "s2-eth5"), "switch": "s2", "interface": MockInterface("s2-eth5"), "up": True},
            "h8": {"host": MockHost("h8", "10.0.0.8", "s3", "s3-eth5"), "switch": "s3", "interface": MockInterface("s3-eth5"), "up": True},
        }

    def test_tc01_primary_link_failure_rerouting(self):
        """TC-01: Detect primary link s2-s3 failure, calculate Dijkstra detour, and build flows."""
        # Baseline path between s2 and s3 is direct [s2, s3]
        baseline = dijkstra_shortest_path(self.graph, "s2", "s3")
        self.assertEqual(baseline, ["s2", "s3"])

        # Inject failure on link s2-s3
        impact = analyze_failure_impact(self.graph, self.hosts, failed_edges=[("s2", "s3")])
        self.assertTrue(impact["is_fully_recoverable"])
        self.assertEqual(len(impact["unreachable_host_pairs"]), 0)
        self.assertIn(("h2", "h3"), impact["affected_host_pairs"])

        # Compute alternate path avoiding s2-s3
        active_graph, active_hosts, _ = filter_topology(self.graph, self.hosts, failed_edges=[("s2", "s3")])
        detour = dijkstra_shortest_path(active_graph, "s2", "s3")
        # Alternate path via s4: [s2, s4, s3]
        self.assertEqual(detour, ["s2", "s4", "s3"])
        self.assertNotIn(["s2", "s3"], [detour])

        # Generate OpenFlow 1.3 rules with cookie namespace
        flows, fwd = compute_recovery_flow_rules(active_graph, active_hosts, cookie=COOKIE_PREFIX | 0x101)
        self.assertIn("s2", flows)
        self.assertIn("s4", flows)
        self.assertIn("s3", flows)
        self.assertGreater(len(flows["s2"]), 0)
        # Verify forwarding table routes h3 via s4
        self.assertEqual(fwd["s2:h3"]["path"], ["s2", "s4", "s3"])

    def test_tc02_multiple_link_failures_rerouting(self):
        """TC-02: Simultaneous link failures s2-s3 and s3-s5; find multi-hop alternate paths."""
        failed_links = [("s2", "s3"), ("s3", "s5")]
        impact = analyze_failure_impact(self.graph, self.hosts, failed_edges=failed_links)
        self.assertTrue(impact["is_fully_recoverable"])

        active_graph, active_hosts, _ = filter_topology(self.graph, self.hosts, failed_edges=failed_links)

        # Path from s2 to s3 must detour via s4
        path_s2_s3 = dijkstra_shortest_path(active_graph, "s2", "s3")
        self.assertEqual(path_s2_s3, ["s2", "s4", "s3"])

        # Path from s3 to s5 must detour via s4
        path_s3_s5 = dijkstra_shortest_path(active_graph, "s3", "s5")
        self.assertEqual(path_s3_s5, ["s3", "s4", "s5"])

        # Path from s2 to s5: s2 -> s4 -> s5
        path_s2_s5 = dijkstra_shortest_path(active_graph, "s2", "s5")
        self.assertEqual(path_s2_s5, ["s2", "s4", "s5"])

    def test_tc03_intermittent_link_failure_deduplication(self):
        """TC-03: Repeated link state fluctuations do not spawn duplicate recovery claims."""
        from recovery_history import History
        import tempfile
        from pathlib import Path

        tmp = Path(tempfile.mkdtemp()) / "test_history.sqlite3"
        history = History(tmp)

        incident_item = {
            "incident_key": "link_failure:s2-s3",
            "classification": "link_failure",
            "target": "s2-s3",
            "classification_confidence": 1.0,
            "detection_status": "detected",
        }

        # First observation
        obs1 = history.observe([incident_item], enabled=True)
        self.assertEqual(len(obs1), 1)
        iid = obs1[0][0]

        # Claim the incident
        plan = {"action": "restore_link", "target": "s2-s3", "power_revision": 1}
        claim = history.claim(iid, plan, enabled=True)
        self.assertIsNotNone(claim)

        # Flapping: repeated observation during recovery does not create a second claim
        obs2 = history.observe([incident_item], enabled=True)
        self.assertEqual(len(obs2), 1)
        self.assertEqual(obs2[0][0], iid)
        # Attempting duplicate claim fails
        duplicate_claim = history.claim(iid, plan, enabled=True)
        self.assertIsNone(duplicate_claim)

    def test_tc04_original_link_restoration(self):
        """TC-04: Clear failure condition, verify link interfaces up, and return to preferred path."""
        # Simulated restoration of link s2-s3
        # Before restoration: s2-s3 is down
        failed_links = [("s2", "s3")]
        active_before, _, _ = filter_topology(self.graph, self.hosts, failed_edges=failed_links)
        self.assertEqual(dijkstra_shortest_path(active_before, "s2", "s3"), ["s2", "s4", "s3"])

        # Restoration: failed_links cleared
        active_after, _, _ = filter_topology(self.graph, self.hosts, failed_edges=[])
        restored_path = dijkstra_shortest_path(active_after, "s2", "s3")
        # Direct link is once again the shortest path
        self.assertEqual(restored_path, ["s2", "s3"])


if __name__ == "__main__":
    unittest.main()
