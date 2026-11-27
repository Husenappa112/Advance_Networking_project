import fcntl
import os
from pathlib import Path
import tempfile
import unittest


HELPER = Path(__file__).parent / "scripts" / "acn-network-control"


class NetworkControlHelperTests(unittest.TestCase):
    def test_topology_child_does_not_inherit_the_helper_lock(self):
        helper = HELPER.read_text()
        self.assertIn('flock -x 9', helper)
        self.assertIn('"$TOPOLOGY" 9>&-', helper)

        with tempfile.TemporaryDirectory() as directory:
            lock = Path(directory) / "helper.lock"
            lock_fd = os.open(lock, os.O_CREAT | os.O_RDWR, 0o600)
            inherited_fd = probe_fd = None
            try:
                fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                inherited_fd = os.dup(lock_fd)
                os.close(lock_fd)
                lock_fd = None
                probe_fd = os.open(lock, os.O_RDWR)
                with self.assertRaises(BlockingIOError):
                    fcntl.flock(probe_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                os.close(inherited_fd)
                inherited_fd = None
                fcntl.flock(probe_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            finally:
                for descriptor in (lock_fd, inherited_fd, probe_fd):
                    if descriptor is not None:
                        os.close(descriptor)

    def test_helper_uses_exact_process_identity_and_protected_source_checks(self):
        helper = HELPER.read_text()
        self.assertIn("process_start_ticks", helper)
        self.assertIn("process_matches_topology", helper)
        self.assertIn("topology_tree_is_trusted", helper)
        self.assertIn("Refusing privileged execution", helper)
        self.assertNotIn("mn -c", helper)
        self.assertNotIn("recovery.token", helper)

    def test_helper_contains_stale_pid_and_startup_error_handling(self):
        helper = HELPER.read_text()
        self.assertIn("clear_pid_record", helper)
        self.assertIn("managed_pid_record", helper)
        self.assertIn("Topology reported startup failure", helper)
        self.assertIn("kill -TERM", helper)
        self.assertIn("kill -KILL", helper)
        self.assertIn("Topology did not stop gracefully", helper)


if __name__ == "__main__":
    unittest.main(verbosity=2)
