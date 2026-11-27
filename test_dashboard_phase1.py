"""Production-dashboard Phase 1 tests; temporary files, no live faults."""
import json
import power_control
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest
import urllib.error
from unittest import mock

import dashboard as dash


class DashboardPhase1Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        for name, filename in (
            ("STATUS_FILE", "service_status.json"),
            ("POWER_FILE", "recovery_power.json"),
            ("RECOVERY_STATUS_FILE", "recovery_status.json"),
            ("SERVICE_CONFIG", "service.conf"),
            ("FAULT_LOG", "faults.jsonl"),
        ):
            patcher = mock.patch.object(dash, name, root / filename)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.real_proxy_mininet = dash.proxy_mininet
        proxy = mock.patch.object(dash, "proxy_mininet", return_value=({"ok": False}, 503))
        proxy.start()
        self.addCleanup(proxy.stop)
        self.client = dash.app.test_client()
        dash.SERVICE_CONFIG.write_text("mode=ok\n")
        self.set_health(True)

    def set_health(self, healthy, checked_at=None):
        dash.STATUS_FILE.write_text(json.dumps({
            "healthy": healthy,
            "checked_at": checked_at or dash.datetime.now(
                dash.timezone.utc
            ).isoformat(),
        }))

    def snapshot(self, gate):
        return {
            "checked_at": dash.datetime.now(dash.timezone.utc).isoformat(),
            "engine": "detect_service",
            "automatic_recovery_enabled": gate,
            "observe_available": True,
            "healthy": True,
            "active": [],
        }

    def test_detector_gate_reaches_real_status_route(self):
        for gate in (False, True):
            power_control.set_enabled(gate, path=dash.POWER_FILE)
            with self.subTest(gate=gate), \
                 mock.patch.dict(os.environ, {
                     "ACN_ENABLE_AUTO_RECOVERY": "0" if gate else "1"
                 }), \
                 mock.patch.object(
                     dash, "read_detection_status",
                     return_value=self.snapshot(gate)
                 ):
                response = self.client.get("/api/status")
                self.assertEqual(response.status_code, 200)
                body = response.get_json()
                self.assertIs(body["automatic_recovery"]["enabled"], gate)
                self.assertEqual(
                    body["automatic_recovery"]["source"], "shared_power_file"
                )
                self.assertTrue(body["service"]["healthy"])
                self.assertEqual(body["detection"]["status"], "healthy")

    def test_missing_history_does_not_make_healthy_service_unhealthy(self):
        self.assertFalse(dash.RECOVERY_STATUS_FILE.exists())
        result = dash.read_recovery_status()
        self.assertEqual(result["status"], "HEALTHY")
        self.assertEqual(result["attempts"], [])
        self.assertTrue(dash.check_service())

    def test_stale_health_is_not_claimed_healthy(self):
        self.set_health(True, "2020-01-01T00:00:00+00:00")
        self.assertFalse(dash.check_service())
        self.assertEqual(dash.read_recovery_status()["status"], "UNKNOWN")

    def test_injection_does_not_launch_dashboard_recovery(self):
        with mock.patch.object(dash, "start_config_recovery_watch") as start:
            response = self.client.post(
                "/api/fault", json={"action": "enable", "id": "config"}
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(dash.SERVICE_CONFIG.read_text().strip(), "mode=broken")
        start.assert_not_called()

    def test_manual_disable_still_restores_config(self):
        dash.SERVICE_CONFIG.write_text("mode=broken\n")
        response = self.client.post(
            "/api/fault", json={"action": "disable", "id": "config"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(dash.SERVICE_CONFIG.read_text().strip(), "mode=ok")

    def test_global_network_cleanup_is_disabled(self):
        with mock.patch.object(dash, "run_network_helper") as helper:
            response = self.client.post("/api/network/clean", json={})
        self.assertEqual(response.status_code, 409)
        self.assertFalse(response.get_json()["ok"])
        self.assertIn("no cleanup command was run", response.get_json()["error"])
        helper.assert_not_called()
        with self.assertRaises(ValueError):
            dash.run_network_helper("clean")
        self.assertNotIn("mn -c", dash.PAGE)

    def test_network_status_is_read_only_and_reports_topology_state(self):
        state = {
            "ok": True, "state": "stopped", "api": False,
            "missing_dependencies": ["mn", "ovs-vsctl"],
            "detail": "No project topology process or healthy API was found.",
        }
        with mock.patch.object(dash, "topology_status_data", return_value=state), \
             mock.patch.object(dash, "run_network_helper") as helper:
            response = self.client.get("/api/network/status")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["state"], "stopped")
        self.assertEqual(response.get_json()["missing_dependencies"], ["mn", "ovs-vsctl"])
        helper.assert_not_called()

    def test_topology_status_distinguishes_starting_and_failed_processes(self):
        unavailable = {
            "reachable": False, "healthy": False, "state": None,
            "error": "Connection refused",
        }
        for age, expected in ((10, "starting"), (60, "failed")):
            with self.subTest(age=age), \
                 mock.patch.object(dash, "topology_api_probe", return_value=unavailable), \
                 mock.patch.object(
                     dash, "topology_processes",
                     return_value=([{"pid": 42, "uid": 1000, "age_seconds": age}], 0),
                 ), \
                 mock.patch.object(dash, "missing_network_commands", return_value=[]), \
                 mock.patch.object(dash, "helper_is_installed", return_value=True), \
                 mock.patch.object(dash, "ryu_status_data", return_value={"running": True}):
                result = dash.topology_status_data()
            self.assertEqual(result["state"], expected)

    def test_wait_for_topology_polls_through_startup_before_api_binds(self):
        states = iter(({"state": "stopped"}, {"state": "starting"}, {"state": "running"}))
        with mock.patch.object(dash, "topology_status_data", side_effect=lambda: next(states)), \
             mock.patch.object(dash.time, "sleep"):
            result = dash.wait_for_topology(timeout=2)
        self.assertEqual(result["state"], "running")

    def test_topology_process_scan_ignores_script_names_used_as_module_arguments(self):
        self.assertIsNone(dash._topology_script_argument(
            ["python", "-m", "py_compile", "topo_large.py"], "topo_large.py"
        ))
        self.assertEqual(
            dash._topology_script_argument(
                ["python", "-u", "topo_large.py"], "topo_large.py"
            ),
            Path("topo_large.py"),
        )

    def test_topology_health_requires_actual_five_switch_eight_host_inventory(self):
        payload = {
            "ok": True, "service": "mininet-control", "state": "running",
            "controller_target": "tcp:127.0.0.1:6633",
            "topology": {
                "switches": ["s1", "s2", "s3", "s4", "s5"],
                "hosts": ["h1", "h2", "h3", "h4", "h5", "h6", "h7", "h8"],
            },
        }
        healthy = dash._topology_health_result(200, payload)
        self.assertTrue(healthy["healthy"])
        self.assertEqual(healthy["state"], "running")

        payload["topology"]["hosts"].pop()
        unhealthy = dash._topology_health_result(200, payload)
        self.assertFalse(unhealthy["healthy"])
        self.assertEqual(unhealthy["state"], "failed")

    def test_network_start_reports_missing_dependencies_without_sudo(self):
        with mock.patch.object(dash, "network_preflight", return_value=["mn", "ovs-vsctl"]), \
             mock.patch.object(dash, "topology_status_data", return_value={"state": "stopped"}), \
             mock.patch.object(dash, "run_network_helper") as helper:
            response = self.client.post("/api/network/start", json={})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.get_json()["missing_dependencies"], ["mn", "ovs-vsctl"])
        helper.assert_not_called()

    def test_fault_proxy_explains_connection_refusal_and_missing_tools(self):
        error = urllib.error.URLError(ConnectionRefusedError(111, "Connection refused"))
        with mock.patch.object(dash.urllib.request, "urlopen", side_effect=error), \
             mock.patch.object(dash, "missing_network_commands", return_value=["mn", "ovs-vsctl"]), \
             mock.patch.object(dash, "helper_is_installed", return_value=False):
            payload, code = self.real_proxy_mininet(
                "/api/link", method="POST", payload={"action": "enable"}
            )
        self.assertEqual(code, 503)
        self.assertEqual(payload["code"], "TOPOLOGY_API_UNAVAILABLE")
        self.assertIn("No Mininet control API is listening", payload["error"])
        self.assertIn("mn, ovs-vsctl", payload["error"])
        self.assertIn("restricted topology-control helper is not installed", payload["error"])

    def test_dashboard_ryu_uses_loopback_listener(self):
        launcher = Path(self.tmp.name) / "ryu-manager"
        launcher.write_text("")
        launcher.chmod(0o755)
        process = mock.Mock(pid=1234)
        process.poll.return_value = None
        with mock.patch.object(dash, "RYU_BIN", launcher), \
             mock.patch.object(dash, "RYU_LOG", Path(self.tmp.name) / "ryu.log"), \
             mock.patch.object(dash, "_ryu_process", None), \
             mock.patch.object(dash, "ryu_port_is_open", side_effect=[False, True, True]), \
             mock.patch.object(dash.subprocess, "Popen", return_value=process) as popen:
            response = self.client.post("/api/ryu/start")
        self.assertEqual(response.status_code, 200)
        argv = popen.call_args.args[0]
        self.assertEqual(argv[argv.index("--ofp-listen-host") + 1], "127.0.0.1")

    def test_legacy_watcher_cannot_execute_recovery(self):
        with mock.patch.object(dash, "restore_service_config") as restore:
            dash.watch_config_and_recover(dash._config_job_id)
        restore.assert_not_called()

    def test_readable_ui_has_explicit_power_controls_and_collapsed_manual_controls(self):
        self.assertEqual(dash.PAGE.count('id="mainPower"'), 1)
        self.assertNotIn('id="recoveryOn"', dash.PAGE)
        self.assertNotIn('id="recoveryOff"', dash.PAGE)
        self.assertIn('id="mnStart"', dash.PAGE)
        self.assertIn('<details class="advanced-controls">', dash.PAGE)
        self.assertIn('ACN_READABLE_UI_V2', dash.PAGE)
        sizes = [float(value) for value in re.findall(r'font-size\s*:\s*(\d+(?:\.\d+)?)px', dash.PAGE)]
        self.assertTrue(sizes)
        self.assertTrue(all(size >= 16 for size in sizes))
        self.assertIn('.main-power{font-size:24px', dash.PAGE)

    def test_javascript_syntax(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js required for this test")
        scripts = re.findall(
            r"<script[^>]*>(.*?)</script>", dash.PAGE, flags=re.S
        )
        self.assertTrue(scripts)
        result = subprocess.run(
            [node, "--check"],
            input="\n;\n".join(scripts),
            text=True, capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_monitor_renders_healthy_without_overwriting_recovery(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js required for this test")
        start = dash.PAGE.index("let powerView = null")
        end = dash.PAGE.index("let operationBusy", start)
        function = dash.PAGE[start:end]
        harness = r"""
const assert = require("assert");
const elements = new Map();
const document = {
  getElementById(id) {
    if (!elements.has(id)) elements.set(id, {setAttribute(){},addEventListener(){}});
    return elements.get(id);
  }
};
const active = new Set();
const esc = value => String(value);
let detectionView = {
  status: "healthy", active: [], detected_count: 0,
  classified_count: 0, service_healthy: true
};
document.getElementById("step3state").textContent = "SUCCESS";
document.getElementById("step4state").textContent = "VERIFIED";
"""
        assertions = r"""
renderMonitor();
assert.equal(document.getElementById("heroBadge").textContent, "UNKNOWN");
// Service-only health and historical SUCCESS must never make overall health green.
systemView={overall:"HEALTHY",detail:"Independent check fixture",stages:{detection:"LIVE",classification:"CLEAR",execution:"READY",verification:"VERIFIED"}};
renderMonitor();
renderMonitor();
assert.equal(document.getElementById("heroTitle").textContent, "System Healthy");
assert.equal(document.getElementById("heroBadge").textContent, "HEALTHY");
assert.equal(document.getElementById("activeCount").textContent, "0 / 7");
assert.equal(document.getElementById("step3state").textContent, "READY");
assert.equal(document.getElementById("step4state").textContent, "VERIFIED");
console.log("PASS: healthy rendering and recovery status survive refreshes");
"""
        result = subprocess.run(
            [shutil.which("node"), "-e", harness + function + assertions],
            text=True, capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_disable_all_faults_endpoint_restores_all(self):
        client = dash.app.test_client()
        with mock.patch.object(dash, "proxy_mininet", return_value=({"ok": True, "message": "disabled"}, 200)), \
             mock.patch.object(dash, "handle_config_fault", return_value=({"ok": True, "message": "restored"}, 200)):
            resp = client.post("/api/fault/disable_all")
            self.assertEqual(resp.status_code, 200)
            data = resp.get_json()
            self.assertTrue(data["ok"])
            for fault_id in dash.IMPLEMENTED_FAULTS:
                self.assertIn(fault_id, data["restored"])

    def test_disable_all_faults_handles_partial_failure(self):
        client = dash.app.test_client()
        def mock_proxy(path, method, payload):
            if "switch" in path:
                return ({"ok": False, "error": "Switch proxy failure"}, 503)
            return ({"ok": True, "message": "disabled"}, 200)

        with mock.patch.object(dash, "proxy_mininet", side_effect=mock_proxy), \
             mock.patch.object(dash, "handle_config_fault", return_value=({"ok": True, "message": "restored"}, 200)):
            resp = client.post("/api/fault/disable_all")
            self.assertEqual(resp.status_code, 207)
            data = resp.get_json()
            self.assertFalse(data["ok"])
            self.assertIn("switch", [e.split(":")[0] for e in data["errors"]])
            self.assertIn("link", data["restored"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
