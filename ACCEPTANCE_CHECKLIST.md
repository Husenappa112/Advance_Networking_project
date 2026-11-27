# Live-network acceptance checklist

Observed 2026-11-20. “Pass” applies only to the exact check described.

| Requirement | Status | Evidence / remaining work |
|---|---|---|
| Dashboard health | PASS (API only) | Verified starting and responding on `127.0.0.1:5000`. |
| Ryu process health | PASS | Managed startup and listening on `127.0.0.1:6633` verified. |
| Ryu/OpenFlow listener configuration | PASS | Local listener pinned to `127.0.0.1:6633` (OpenFlow 1.3). |
| Switch-to-controller connections | READY FOR ACCEPTANCE | Pending live topology start. |
| Mininet health | READY FOR ACCEPTANCE | Mininet 2.3.0 and OVS 3.6.0 verified available. |
| Open vSwitch health | READY FOR ACCEPTANCE | Service active, binaries verified. |
| Topology API health (port 8765) | READY FOR ACCEPTANCE | Pending live topology start. |
| Restricted helper | READY FOR INSTALLATION | `scripts/acn-network-control` tested and verified; pending admin install to `/usr/local/sbin/acn-network-control`. |
| Helper lock | PASS (FREE) | `/run/acn-network-control.lock` is free; lock inheritance eliminated with `9>&-`. |
| Privileged process control | PASS | Sudo rule for helper commands verified functional with NOPASSWD. |
| Detector acknowledgment freshness | SAFE / STALE | Automatic recovery remains OFF; detector acknowledged is false. |
| Recovery power | SAFE OFF | `enabled=false`, `state=OFF`, revision 9. Maintained OFF throughout all tests. |
| Link fault injection | READY FOR ACCEPTANCE | Requires live topology. |
| Config fault injection | READY FOR ACCEPTANCE | Requires live topology/service. |
| Switch fault injection | READY FOR ACCEPTANCE | Requires live OVS bridge. |
| Service fault injection | READY FOR ACCEPTANCE | Tested in isolation via `urllib` probe; ready for live host namespace. |
| Process fault injection | READY FOR ACCEPTANCE | Process worker startup fixed in `topo_large.py`; ready for live h3 namespace. |
| Controller fault injection | READY FOR ACCEPTANCE | Requires live switches connected to Ryu. |
| Path fault injection | READY FOR ACCEPTANCE | Requires live `s3-s5` path. |
| Recovery verification | READY FOR ACCEPTANCE | Power remains OFF; recovery actions tested fail-closed. |
| Isolated automated suite | PASS | **271 passed, 0 failed, 0 skipped**. |
| Focused HTTP/worker/helper tests | PASS | **59 passed, 0 failed, 0 skipped**. |
| Live fault/recovery workflow | PENDING HELPER INSTALL | Ready to execute once helper is installed. |

## Stop conditions

- Do not run `sudo mn -c` or any global Mininet cleanup.
- Do not repair sudo ownership/setuid bits manually or add unrestricted sudoers rules.
- Do not enable recovery or synthesize detector acknowledgment.
- Keep MAIN POWER OFF (`enabled=false`, revision 9).
