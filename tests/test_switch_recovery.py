"""Category B: Switch and Topology Recovery Test Suite (TC-05, TC-06, TC-07).

Covers:
- TC-05: Switch failure (simulate intermediate switch down, reroute surviving transit traffic).
- TC-06: Partial topology failure (multiple switch/link disruptions, report surviving vs. isolated).
- TC-07: No alternative path available (unrecoverable network partition, report failure honestly).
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


class TestSwitchRecovery(unittest.TestCase):
    def setUp(self):
        # 5-switch topology with full mesh cross-links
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

    def test_tc05_switch_failure_transit_rerouting(self):
        """TC-05: When transit switch s4 fails, transit traffic between s1 and s5 reroutes via s2 and s3."""
        impact = analyze_failure_impact(self.graph, self.hosts, failed_nodes=["s4"])
        # h4 is directly attached to s4, so h4 is isolated
        self.assertIn("h4", impact["isolated_hosts"])
        # Network between surviving hosts (h1, h2, h3, h5, h6, h7, h8) is partially recoverable
        self.assertTrue(impact["is_partially_recoverable"])

        active_graph, active_hosts, isolated = filter_topology(self.graph, self.hosts, failed_nodes=["s4"])
        self.assertNotIn("s4", active_graph)
        self.assertNotIn("h4", active_hosts)

        # Path between s1 and s5 without s4 must go s1 -> s2 -> s3 -> s5
        detour_path = dijkstra_shortest_path(active_graph, "s1", "s5")
        self.assertEqual(detour_path, ["s1", "s2", "s3", "s5"])

        # Rules generated must only target surviving switches
        flows, _ = compute_recovery_flow_rules(active_graph, active_hosts, cookie=COOKIE_PREFIX | 0x205)
        self.assertNotIn("s4", flows)
        self.assertIn("s1", flows)
        self.assertIn("s2", flows)
        self.assertIn("s3", flows)
        self.assertIn("s5", flows)

    def test_tc06_partial_topology_failure_reporting(self):
        """TC-06: Recover all possible paths and honestly report PARTIALLY_RECOVERED with unreachable hosts."""
        impact = analyze_failure_impact(self.graph, self.hosts, failed_nodes=["s5"])
        self.assertIn("h5", impact["isolated_hosts"])
        self.assertTrue(impact["is_partially_recoverable"])
        self.assertFalse(impact["is_fully_recoverable"])

        # Any pair involving h5 must be in unreachable_host_pairs
        for pair in impact["unreachable_host_pairs"]:
            self.assertTrue("h5" in pair)

        # Surviving pairs (e.g. h1 and h2) remain fully connected
        self.assertIn(("h1", "h2"), impact["surviving_host_pairs"])

    def test_tc07_no_alternative_path_available(self):
        """TC-07: Partition network so s5 has all incident links cut; must report failure, never false success."""
        # Cut all links connecting s5: s5-s3 and s5-s4
        failed_links = [("s5", "s3"), ("s5", "s4")]
        impact = analyze_failure_impact(self.graph, self.hosts, failed_edges=failed_links)

        active_graph, _, _ = filter_topology(self.graph, self.hosts, failed_edges=failed_links)
        path = dijkstra_shortest_path(active_graph, "s1", "s5")
        self.assertIsNone(path)

        # System must detect that full recovery is impossible
        self.assertFalse(impact["is_fully_recoverable"])
        self.assertIn(("h1", "h5"), impact["unreachable_host_pairs"])


if __name__ == "__main__":
    unittest.main()
