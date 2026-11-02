"""Fast safety regressions: no database, provider, Docker daemon or simulator needed."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from run import case_durations, require_bounded_durations, run
from safety import require_local_docker_host, require_owned_database


class AcceptanceSafetyTests(unittest.TestCase):
    def setUp(self):
        self.settings = {
            "DATABASE_URL": "postgresql://postgres@127.0.0.1:55432/zia_acceptance",
            "ZIA_ACCEPTANCE_DB_ID": "fixture-container",
            "ZIA_ACCEPTANCE_RUN": "fixture-run",
        }
        self.info = {
            "State": {"Running": True},
            "Config": {"Labels": {"zia.acceptance.run": "fixture-run"}},
            "NetworkSettings": {
                "Ports": {"5432/tcp": [{"HostIp": "127.0.0.1", "HostPort": "55432"}]}
            },
        }

    def test_unsafe_database_addresses_are_rejected_before_container_inspection(self):
        for address in [
            "postgresql://example.invalid/zia_acceptance",
            self.settings["DATABASE_URL"] + "?host=example.invalid",
            "postgresql://postgres@127.0.0.1:55432/another_database",
        ]:
            with self.subTest(address=address):
                inspector = Mock()
                with self.assertRaises(RuntimeError):
                    require_owned_database(
                        {**self.settings, "DATABASE_URL": address}, inspector
                    )
                inspector.assert_not_called()

    def test_foreign_or_stopped_containers_are_rejected(self):
        for stopped in [False, True]:
            info = json.loads(json.dumps(self.info))
            if stopped:
                info["State"]["Running"] = False
            else:
                info["Config"]["Labels"]["zia.acceptance.run"] = "another-run"
            with self.assertRaises(RuntimeError):
                require_owned_database(self.settings, Mock(return_value=info))

    def test_exact_loopback_binding_is_required(self):
        for host, port in [("0.0.0.0", "55432"), ("127.0.0.1", "55433")]:
            info = json.loads(json.dumps(self.info))
            info["NetworkSettings"]["Ports"]["5432/tcp"] = [
                {"HostIp": host, "HostPort": port}
            ]
            with self.assertRaises(RuntimeError):
                require_owned_database(self.settings, Mock(return_value=info))

    def test_the_owned_running_database_is_accepted(self):
        inspector = Mock(return_value=self.info)
        require_owned_database(self.settings, inspector)
        inspector.assert_called_once_with("fixture-container")

    def test_remote_docker_host_is_rejected(self):
        with self.assertRaises(RuntimeError):
            require_local_docker_host({"DOCKER_HOST": "ssh://example.invalid"})
        require_local_docker_host({"DOCKER_HOST": "unix:///example.sock"})
        require_local_docker_host({})

    def test_guards_survive_optimized_python(self):
        code = (
            "from safety import require_owned_database; "
            "require_owned_database({'DATABASE_URL':'postgresql://example.invalid/zia_acceptance'}, None)"
        )
        result = subprocess.run(
            [sys.executable, "-O", "-c", code],
            cwd=Path(__file__).parent,
            capture_output=True,
            text=True,
            timeout=5,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Refusing nonlocal", result.stderr)

    def test_success_after_host_suspension_is_not_accepted_as_bounded(self):
        name = "test75PantryAddFailureKeepsInputForRetry"
        log = f"Test Case '-[AcceptanceTests.Flows {name}]' passed (955.954 seconds)."
        durations = case_durations(log)
        self.assertEqual(durations, {name: 955.954})
        with self.assertRaisesRegex(RuntimeError, "120 seconds"):
            require_bounded_durations([name], durations)

    def test_a_later_short_attempt_cannot_hide_an_overlong_journey(self):
        name = "test00Navigation"
        log = (
            f"Test Case '-[AcceptanceTests.Flows {name}]' failed (130.5 seconds).\n"
            f"Test Case '-[AcceptanceTests.Flows {name}]' passed (23.0 seconds)."
        )
        with self.assertRaises(RuntimeError):
            require_bounded_durations([name], case_durations(log))

    def test_only_complete_normal_journey_timings_are_accepted(self):
        name = "test00Navigation"
        log = f"Test Case '-[AcceptanceTests.Flows {name}]' passed (23.025 seconds)."
        require_bounded_durations([name], case_durations(log))
        with self.assertRaises(RuntimeError):
            require_bounded_durations([name, "test10MemoryForget"], case_durations(log))

    def test_timeout_terminates_the_owned_subprocess(self):
        with tempfile.TemporaryDirectory() as folder:
            pidfile = Path(folder) / "pid"
            code = (
                "import os,time;from pathlib import Path;Path("
                + repr(str(pidfile))
                + ").write_text(str(os.getpid()));time.sleep(30)"
            )
            with self.assertRaises(subprocess.TimeoutExpired):
                run([sys.executable, "-c", code], timeout=1)
            pid = int(pidfile.read_text())
            with self.assertRaises(ProcessLookupError):
                os.kill(pid, 0)
        self.assertEqual(run([sys.executable, "-c", "print('done')"]), "done")


if __name__ == "__main__":
    unittest.main()
