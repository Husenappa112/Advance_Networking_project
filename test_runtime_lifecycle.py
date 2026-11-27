"""
Unit tests for topology lifecycle management, concurrency locks, Ryu preflight,
and Disable All fault domain handling.
"""
import unittest
from unittest import mock
import dashboard as dash

class LifecycleAndControlTests(unittest.TestCase):
    def setUp(self):
        dash.app.config["TESTING"] = True
        self.client = dash.app.test_client()

    def test_concurrent_network_start_returns_409(self):
        # When _network_operation_lock is held, network_start returns HTTP 409
        with dash._network_operation_lock:
            resp = self.client.post("/api/network/start")
            self.assertEqual(resp.status_code, 409)
            data = resp.get_json()
            self.assertFalse(data["ok"])
            self.assertIn("in progress", data["error"])

    def test_concurrent_network_restart_returns_409(self):
        with dash._network_operation_lock:
            resp = self.client.post("/api/network/restart")
            self.assertEqual(resp.status_code, 409)
            data = resp.get_json()
            self.assertFalse(data["ok"])
            self.assertIn("in progress", data["error"])

    def test_concurrent_network_full_restart_returns_409(self):
        with dash._network_operation_lock:
            resp = self.client.post("/api/network/full-restart")
            self.assertEqual(resp.status_code, 409)
            data = resp.get_json()
            self.assertFalse(data["ok"])
            self.assertIn("in progress", data["error"])

    def test_network_start_fails_if_ryu_fails_to_start(self):
        with mock.patch.object(dash, "topology_status_data", return_value={"state": "stopped"}), \
             mock.patch.object(dash, "network_preflight", return_value=[]), \
             mock.patch.object(dash, "ensure_ryu_running", return_value=(False, "Ryu executable error")), \
             mock.patch.object(dash, "run_network_helper") as mock_helper:
            resp = self.client.post("/api/network/start")
            self.assertEqual(resp.status_code, 503)
            data = resp.get_json()
            self.assertFalse(data["ok"])
            self.assertIn("Ryu controller failed to start", data["error"])
            mock_helper.assert_not_called()

    def test_network_restart_fails_if_ryu_fails_to_start(self):
        with mock.patch.object(dash, "network_preflight", return_value=[]), \
             mock.patch.object(dash, "ensure_ryu_running", return_value=(False, "Ryu socket error")), \
             mock.patch.object(dash, "run_network_helper") as mock_helper:
            resp = self.client.post("/api/network/restart")
            self.assertEqual(resp.status_code, 503)
            data = resp.get_json()
            self.assertFalse(data["ok"])
            self.assertIn("Ryu controller failed to start", data["error"])
            mock_helper.assert_not_called()

    def test_disable_all_faults_offline_defers_topology_faults(self):
        # When Mininet is offline (503 / unavailable), config is restored and the rest are deferred
        def offline_proxy(path, method, payload):
            return {
                "ok": False,
                "code": "TOPOLOGY_API_UNAVAILABLE",
                "error": "No Mininet control API listening",
            }, 503

        with mock.patch.object(dash, "proxy_mininet", side_effect=offline_proxy), \
             mock.patch.object(dash, "handle_config_fault", return_value=({"ok": True, "message": "restored"}, 200)):
            resp = self.client.post("/api/fault/disable_all")
            self.assertEqual(resp.status_code, 207)
            data = resp.get_json()
            self.assertFalse(data["ok"])
            self.assertIn("config", data["restored"])
            for topo_fault in ["link", "switch", "service", "process", "controller", "path"]:
                self.assertIn(topo_fault, data["deferred"])
                self.assertTrue(data["results"][topo_fault]["requires_mininet"])
                self.assertEqual(data["results"][topo_fault]["state"], "deferred")

if __name__ == "__main__":
    unittest.main(verbosity=2)
