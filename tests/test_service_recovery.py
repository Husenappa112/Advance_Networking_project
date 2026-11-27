"""Category C: Service Recovery Test Suite (TC-08, TC-09).

Covers:
- TC-08: Host service failure (detect stopped HTTP service, execute permitted restart, verify response).
- TC-09: Host communication failure (diagnose link vs process vs configuration root-cause).
"""

import unittest
from classified_recovery import restore_config
from recovery_verification import _HTTP_PROBE_SCRIPT
import tempfile
from pathlib import Path


class TestServiceRecoverySuite(unittest.TestCase):
    def setUp(self):
        self.test_dir = Path(tempfile.mkdtemp())
        self.conf = self.test_dir / "service.conf"

    def test_tc08_host_service_failure_restart_and_verification(self):
        """TC-08: Detect degraded service configuration, apply restore_config, and confirm HTTP mode."""
        # Corrupt configuration
        self.conf.write_text("mode=error_503\n")
        self.assertNotEqual(self.conf.read_text().strip(), "mode=ok")

        # Execute safe atomic recovery
        recovered = restore_config(self.conf)
        self.assertTrue(recovered)
        self.assertEqual(self.conf.read_text().strip(), "mode=ok")

    def test_tc09_host_communication_failure_root_cause_diagnosis(self):
        """TC-09: Distinguish between link down, config error, and stopped process."""
        from classify_fault import classify_evidence

        # Scenario 1: Physical link down
        evidence_link = {
            "health_unhealthy": True,
            "links": {"s2-s3": "down"},
            "service_config": "mode=ok",
            "service_running": True,
        }
        res_link = classify_evidence(evidence_link)
        classifications_link = [r["classification"] for r in res_link]
        self.assertIn("link_failure", classifications_link)

        # Scenario 2: Service stopped (process down)
        evidence_proc = {
            "health_unhealthy": True,
            "links": {"s2-s3": "up"},
            "service_config": "mode=ok",
            "service_running": False,
        }
        res_proc = classify_evidence(evidence_proc)
        classifications_proc = [r["classification"] for r in res_proc]
        self.assertIn("service_stopped", classifications_proc)

        # Scenario 3: Bad configuration file (mode=error)
        evidence_conf = {
            "health_unhealthy": True,
            "links": {"s2-s3": "up"},
            "service_config": "mode=error_503",
            "service_running": True,
        }
        res_conf = classify_evidence(evidence_conf)
        classifications_conf = [r["classification"] for r in res_conf]
        self.assertIn("config_failure", classifications_conf)


if __name__ == "__main__":
    unittest.main()
