import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import dashboard_test


class DashboardRecoveryTests(unittest.TestCase):

    def test_phase_two_ryu_starts_on_loopback(self):
        with tempfile.TemporaryDirectory() as tmp:
            launcher = Path(tmp) / "ryu-manager"
            launcher.write_text("")
            launcher.chmod(0o755)
            process = mock.Mock(pid=1235)
            process.poll.return_value = None
            with mock.patch.object(dashboard_test, "RYU_BIN", launcher), \
                 mock.patch.object(dashboard_test, "RYU_LOG", Path(tmp) / "ryu.log"), \
                 mock.patch.object(dashboard_test, "_ryu_process", None), \
                 mock.patch.object(dashboard_test, "ryu_port_is_open", side_effect=[False, True, True]), \
                 mock.patch.object(dashboard_test.subprocess, "Popen", return_value=process) as popen:
                response = dashboard_test.app.test_client().post("/api/ryu/start")
        self.assertEqual(response.status_code, 200)
        argv = popen.call_args.args[0]
        self.assertEqual(argv[argv.index("--ofp-listen-host") + 1], "127.0.0.1")

    def test_global_network_cleanup_is_disabled(self):
        client = dashboard_test.app.test_client()
        with mock.patch.object(dashboard_test, "run_network_helper") as helper:
            response = client.post("/api/network/clean", json={})
        self.assertEqual(response.status_code, 409)
        self.assertFalse(response.get_json()["ok"])
        self.assertIn("no cleanup command was run", response.get_json()["error"])
        helper.assert_not_called()
        with self.assertRaises(ValueError):
            dashboard_test.run_network_helper("clean")
        self.assertNotIn("mn -c", dashboard_test.PAGE)

    def test_successful_verified_recovery_is_reported(self):
        record = {
            "incident_key": "link_failure:s2-s3",
            "classification": "link_failure",
            "action": "restore_link",
            "status": "success",
            "verified": True,
        }

        with tempfile.TemporaryDirectory() as tmp:
            status_file = Path(tmp) / "recovery_status.json"
            status_file.write_text(json.dumps({
                "active_attempts": [record],
                "updated_at": "test",
            }))

            with mock.patch.object(
                dashboard_test,
                "RECOVERY_STATUS_FILE",
                status_file,
            ):
                result = dashboard_test.read_recovery_status()

        self.assertEqual(result["status"], "SUCCESS")
        self.assertIn("verified", result["detail"])

    def test_failed_recovery_is_reported(self):
        record = {
            "classification": "process_failure",
            "action": "restart_process",
            "status": "failed",
            "verified": False,
            "error": "Process restart failed",
        }

        with tempfile.TemporaryDirectory() as tmp:
            status_file = Path(tmp) / "recovery_status.json"
            status_file.write_text(json.dumps({
                "active_attempts": [record],
            }))

            with mock.patch.object(
                dashboard_test,
                "RECOVERY_STATUS_FILE",
                status_file,
            ):
                result = dashboard_test.read_recovery_status()

        self.assertEqual(result["status"], "FAILED")

    def test_missing_recovery_file_is_safe(self):
        with tempfile.TemporaryDirectory() as tmp:
            status_file = Path(tmp) / "missing_recovery_status.json"
            with mock.patch.object(
                dashboard_test,
                "RECOVERY_STATUS_FILE",
                status_file,
            ), mock.patch.object(
                dashboard_test,
                "check_service",
                return_value=False,
            ):
                result = dashboard_test.read_recovery_status()

        self.assertEqual(result["status"], "UNKNOWN")


if __name__ == "__main__":
    unittest.main(verbosity=2)
