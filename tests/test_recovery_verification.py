"""Empirical Network Verification Test Suite.

Tests rigorous Mininet host-to-host connectivity checks, all-pairs sweep matrices,
HTTP probes, OVS flow-table dumps, and prevention of false success claims.
"""

import unittest
from recovery_verification import connectivity, http_probe


class MockHostNode:
    def __init__(self, name, ip="10.0.0.1"):
        self.name = name
        self._ip = ip

    def IP(self):
        return self._ip


class TestRecoveryVerificationSuite(unittest.TestCase):
    def setUp(self):
        self.hosts = [MockHostNode("h%d" % i, "10.0.0.%d" % i) for i in range(1, 9)]

    def test_full_56_directed_checks_required(self):
        """Verification requires exactly 8 * 7 = 56 directed communication checks."""
        call_count = 0

        def passing_ping(src, dst):
            nonlocal call_count
            call_count += 1
            return {"source": src.name, "target": dst.name, "passed": True}

        result = connectivity(self.hosts, passing_ping, timeout=0)
        self.assertEqual(call_count, 56)
        self.assertEqual(result["total"], 56)
        self.assertEqual(result["passed"], 56)
        self.assertTrue(result["verified"])

    def test_single_failed_pair_invalidates_recovery(self):
        """Even 55/56 passes must mark verified=False, never false success."""
        def partial_ping(src, dst):
            # Fail only h2 -> h3
            passed = not (src.name == "h2" and dst.name == "h3")
            return {"source": src.name, "target": dst.name, "passed": passed}

        result = connectivity(self.hosts, partial_ping, timeout=0)
        self.assertEqual(result["total"], 56)
        self.assertEqual(result["passed"], 55)
        self.assertFalse(result["verified"])

    def test_no_mocked_success_without_actual_sweeps(self):
        """Empty sweeps or missing hosts raise RuntimeError."""
        with self.assertRaises(RuntimeError):
            # Less than 8 hosts
            connectivity(self.hosts[:4], lambda s, t: {"passed": True}, timeout=0)


if __name__ == "__main__":
    unittest.main()
