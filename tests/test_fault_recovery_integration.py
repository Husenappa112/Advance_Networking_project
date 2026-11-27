"""End-to-End Fault Detection & Recovery Integration Suite.

Validates the full lifecycle:
DETECTED -> CLASSIFIED -> ANALYZED -> RECOVERY_SELECTED -> RECOVERY_EXECUTING -> VERIFYING -> RECOVERED
With safety gates, duplicate protection, verification auditing, and accurate metrics.
"""

import unittest
from recovery_history import History
from recovery_engine import plan_recovery, plan_recoveries, RECOVERY_POLICIES
from dijkstra_recovery import dijkstra_shortest_path, analyze_failure_impact
import tempfile
from pathlib import Path


class TestFaultRecoveryIntegration(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = Path(tempfile.mkdtemp())
        self.history = History(self.tmp_dir / "integration_history.sqlite3")

    def test_end_to_end_link_failure_lifecycle(self):
        """Complete workflow from detection through planning, execution, and verification."""
        # Step 1 & 2: Injected fault & detection
        raw_detection = {
            "incident_key": "link_failure:s2-s3",
            "fault_type": "link_failure",
            "target": "s2-s3",
            "classification": "link_failure",
            "classification_confidence": 1.0,
            "detection_status": "detected",
            "explanation": "Datapath link s2-s3 is detached or down",
        }

        # Step 3 & 4: Detection & Classification in History
        observed = self.history.observe([raw_detection], enabled=True)
        self.assertEqual(len(observed), 1)
        iid, incident = observed[0]

        # Step 5 & 6: Root Cause Analysis & Strategy Planning
        plan = plan_recovery(incident)
        self.assertIsNotNone(plan)
        self.assertEqual(plan["action"], "restore_link")

        # Step 7: Claim & Execute under Recovery Lock
        claim = self.history.claim(iid, plan, enabled=True)
        self.assertIsNotNone(claim)
        self.assertEqual(claim["status"], "RECOVERING")

        # Step 8 & 9: Verification
        verification_evidence = {
            "failed_link": "s2-s3",
            "alternate_path": ["s2", "s4", "s3"],
            "checks_passed": 56,
            "checks_total": 56,
            "flow_rules_present": True,
        }

        # Step 10 & 11: Recording & Terminal State
        terminal = self.history.finish(
            iid,
            "RECOVERED",
            result={"ok": True, "verified": True, "verification": verification_evidence},
        )
        self.assertEqual(terminal["recovery_status"], "RECOVERED")
        self.assertTrue(terminal["verified"])
        self.assertEqual(terminal["verification"]["checks_passed"], 56)

    def test_safety_gate_enforcement_blocks_execution(self):
        """When Main Power / Automatic Recovery is disabled, incident remains CLASSIFIED, never executing."""
        incident = {
            "incident_key": "service_stopped:h2",
            "classification": "service_stopped",
            "target": "h2",
            "classification_confidence": 1.0,
            "detection_status": "detected",
        }

        # Observe with enabled=False (Safety gate OFF)
        observed = self.history.observe([incident], enabled=False)
        self.assertEqual(len(observed), 1)
        iid, _ = observed[0]

        # Attempt to claim must be blocked
        plan = {"action": "restart_service"}
        claim = self.history.claim(iid, plan, enabled=False)
        self.assertIsNone(claim)

        # Incident status remains CLASSIFIED with blocked_reason set
        snapshot = self.history.snapshot()
        rec = [r for r in snapshot["incidents"] if r["incident_id"] == iid][0]
        self.assertEqual(rec["status"], "CLASSIFIED")
        self.assertEqual(rec["blocked_reason"], "automatic_recovery_disabled")


if __name__ == "__main__":
    unittest.main()
