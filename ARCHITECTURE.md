# Architecture

## Components

- `dashboard.py` is the recovery-enabled Flask UI. It presents fault controls,
  service state, controller lifecycle actions, and the shared recovery power
  gate.
- `dashboard_test.py` is the separate Phase 2 detection/classification UI.
  Detection and classification do not depend on the recovery power state.
- `topo_large.py` defines five OpenFlow 1.3 switches (`s1`-`s5`), eight hosts
  (`h1`-`h8`), and the local control API on port 8765. It requires Mininet and
  Open vSwitch. The API binds before topology construction, exposes startup
  failures through `/health`, and does not report `running` until one complete
  56-directed-pair connectivity sweep passes within its bounded convergence
  window. Partial sweeps are not combined.
- `recovery_verification.py` performs service HTTP probes through Mininet's
  `host.popen` using the standard-library `urllib` client; it does not depend
  on curl being installed inside a host namespace. The h3 process-fault worker
  is discovered by exact command, owner, and current network namespace. Its
  PID file is under `/run`, and shutdown targets a pidfd only after fresh
  identity verification.
- `scripts/acn-network-control` is the source candidate for the restricted
  system helper. It serializes operations, closes the lock descriptor in the
  topology child, validates PID start identity, uses bounded readiness and
  shutdown checks, and refuses to execute Python from an untrusted
  user-writable source tree. It is not yet installed on the host.
- Ryu listens only on `127.0.0.1:6633`, matching the topology's remote
  controller target. Switch connections still require a live Open vSwitch
  topology.
- `detect_service.py`, `classify_fault.py`, `system_health.py`, and
  `recovery_history.py` provide health observation, evidence classification,
  health caching, and persistent event history.
- `recovery_engine.py`, `recovery_executor.py`, `classified_recovery.py`, and
  `power_control.py` enforce recovery policy and the shared fail-closed gate.
- `runtime_recovery.py` contains scoped service/controller recovery and
  independent verification. Controller management checks ownership and port
  identity before acting.

## Workflow

1. The dashboard observes health and fault evidence.
2. The detector/classifier records supported findings and timestamps.
3. With power OFF, detection/classification can continue, but automatic recovery
   execution is denied.
4. With power ON and valid fresh evidence, supported recovery policies may
   dispatch through the guarded topology API.
5. Recovery is successful only when independent process, controller, switch,
   service, and/or host-connectivity checks pass for the applicable fault.

The seven existing fault categories are link, configuration, switch, service,
process, controller, and path. Live behavior for those mechanisms is not claimed
until tested on an operational topology.

The current host's topology process is failed and holds the installed helper's
inherited lock. The dashboard reports Ryu listening, but has no switch
connection records. See [PROJECT_STATUS.md](./PROJECT_STATUS.md) and
[ACCEPTANCE_CHECKLIST.md](./ACCEPTANCE_CHECKLIST.md) for the observed blockers;
the automatic-recovery gate remains OFF.
