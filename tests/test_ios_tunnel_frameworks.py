"""XCFramework validation and bounded host-side simulator harness behavior."""

import importlib.util
import json
import os
import plistlib
import signal
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

FILE = Path(__file__).resolve().parents[1] / "scripts/ios/verify_tunnel_frameworks.py"
SPEC = importlib.util.spec_from_file_location("verify_tunnel_frameworks", FILE)
verifier = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(verifier)

RUNTIME_FILE = Path(__file__).parent / "ios/tunnel_runtime.py"
RUNTIME_SPEC = importlib.util.spec_from_file_location("tunnel_runtime", RUNTIME_FILE)
tunnel_runtime = importlib.util.module_from_spec(RUNTIME_SPEC)
RUNTIME_SPEC.loader.exec_module(tunnel_runtime)


def library(identifier, archs, variant=None):
    entry = {"LibraryIdentifier": identifier, "SupportedPlatform": "ios",
             "SupportedArchitectures": archs, "LibraryPath": "LibXray.framework"}
    if variant:
        entry["SupportedPlatformVariant"] = variant
    return entry


DEVICE = library("ios-arm64", ["arm64"])
SIM = library("ios-arm64_x86_64-simulator", ["arm64", "x86_64"], "simulator")


def inspect(tmp_path, entries):
    bundle = tmp_path / "LibXray.xcframework"
    bundle.mkdir(exist_ok=True)
    (bundle / "Info.plist").write_bytes(plistlib.dumps({"AvailableLibraries": entries}))
    return verifier.ios_binaries(tmp_path, "LibXray")


class FrameworkTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)

    def test_device_and_simulator_are_distinct(self):
        result = inspect(self.root, [DEVICE, SIM, library("catalyst", ["arm64"], "maccatalyst")])
        self.assertEqual(set(result), {"device", "simulator"})
        for variant, entry in (("device", DEVICE), ("simulator", SIM)):
            binary, _ = result[variant]
            self.assertEqual(binary, self.root / "LibXray.xcframework" / entry["LibraryIdentifier"] / "LibXray.framework/LibXray")

    def test_rejects_missing_duplicate_or_incompatible_destinations(self):
        for entries in ([DEVICE], [SIM, SIM], [DEVICE, SIM, SIM],
                        [DEVICE, library("sim", ["arm64"], "simulator")],
                        [library("wrong-device", ["x86_64"]), SIM]):
            with self.subTest(entries=entries), self.assertRaises(ValueError):
                inspect(self.root, entries)

    def test_checks_platform_and_minimum_in_macho_load_commands(self):
        commands = "Load command 0\n cmd LC_BUILD_VERSION\n cmdsize 24\n platform 7\n minos 15.0\n"
        self.assertEqual(verifier.minimum_versions(commands, "simulator"), ["15.0"])
        with self.assertRaisesRegex(ValueError, "platform"):
            verifier.minimum_versions(commands, "device")
        with self.assertRaisesRegex(ValueError, "exceeds"):
            verifier.minimum_versions(commands.replace("15.0", "16.0"), "simulator")


class RuntimeHarnessTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.exe = self.root / "corgi-tunnel-runtime"

    def spawn(self, code):
        process = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        def finish():
            if process.poll() is None:
                process.kill()
            process.wait(timeout=5)

        self.addCleanup(finish)
        return process

    def listen(self):
        listener = socket.socket()
        self.addCleanup(listener.close)
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        return listener

    def stages(self):
        return [json.loads(line) for line in (self.root / "stages.jsonl").read_text().splitlines()]

    def fake_xcrun(self, behavior):
        # A real subprocess fixture exercises timeouts/failure propagation on Linux;
        # it is not evidence that an Apple simulator has passed native validation.
        script = self.root / "xcrun"
        script.write_text(
            f"#!{sys.executable}\nimport json, sys, time\n"
            f"with open({str(self.root / 'commands.jsonl')!r}, 'a') as log:\n"
            "    log.write(json.dumps(sys.argv[1:]) + '\\n')\n"
            + behavior
        )
        script.chmod(0o755)
        patch = mock.patch.dict(os.environ, {"PATH": f"{self.root}{os.pathsep}{os.environ['PATH']}"})
        patch.start()
        self.addCleanup(patch.stop)

    def commands(self):
        return [json.loads(line) for line in (self.root / "commands.jsonl").read_text().splitlines()]

    def test_stage_separates_stdout_and_stderr(self):
        output = tunnel_runtime.run_stage(self.root, time.monotonic() + 5, "streams", [
            sys.executable, "-c", "import sys; print('result'); print('diagnostic', file=sys.stderr)",
        ])
        self.assertEqual(output, "result\n")
        self.assertEqual((self.root / "streams.stderr.log").read_text(), "diagnostic\n")
        self.assertEqual(self.stages()[-1]["state"], "completed")

    def test_expired_budget_does_not_start_another_command(self):
        sentinel = self.root / "unexpected"
        with self.assertRaises(TimeoutError):
            tunnel_runtime.run_stage(self.root, time.monotonic() - 1, "expired", [
                sys.executable, "-c", f"from pathlib import Path; Path({str(sentinel)!r}).touch()",
            ])
        self.assertFalse(sentinel.exists())
        self.assertEqual(self.stages()[-1]["state"], "budget-exhausted")

    def test_success_returned_after_shared_deadline_is_rejected(self):
        clock = [0.0]

        def late_success(*args, **kwargs):
            clock[0] = 2.0
            return subprocess.CompletedProcess(args[0], 0)

        with (
            mock.patch.object(tunnel_runtime.time, "monotonic", side_effect=lambda: clock[0]),
            mock.patch.object(tunnel_runtime.subprocess, "run", side_effect=late_success),
            self.assertRaisesRegex(TimeoutError, "shared deadline"),
        ):
            tunnel_runtime.run_stage(self.root, 1.0, "bootstatus", ["unused"])
        self.assertEqual(self.stages()[-1]["state"], "failed")
        self.assertEqual(self.stages()[-1]["returncode"], 0)

    def test_cache_failure_stops_preparation_before_boot(self):
        self.fake_xcrun("print('cache failed', file=sys.stderr)\nsys.exit(7)\n")
        with self.assertRaises(subprocess.CalledProcessError) as caught:
            tunnel_runtime.boot_simulator("device-id", self.root, time.monotonic() + 5)
        self.assertEqual(caught.exception.returncode, 7)
        self.assertEqual(self.commands(), [["simctl", "runtime", "dyld_shared_cache", "update", "--all"]])
        self.assertIn("cache failed", (self.root / "runtime-cache.stderr.log").read_text())

    def test_already_booted_device_still_requires_full_boot_success(self):
        self.fake_xcrun("sys.exit(149 if sys.argv[2] == 'boot' else 0)\n")
        tunnel_runtime.boot_simulator("device-id", self.root, time.monotonic() + 5)
        self.assertEqual(self.commands(), [
            ["simctl", "runtime", "dyld_shared_cache", "update", "--all"],
            ["simctl", "boot", "device-id"],
            ["simctl", "bootstatus", "device-id", "-b"],
        ])

    def test_full_boot_failure_is_not_accepted(self):
        self.fake_xcrun("sys.exit(4 if sys.argv[2] == 'bootstatus' else 0)\n")
        with self.assertRaises(subprocess.CalledProcessError) as caught:
            tunnel_runtime.boot_simulator("device-id", self.root, time.monotonic() + 5)
        self.assertEqual(caught.exception.returncode, 4)
        self.assertEqual(self.stages()[-1]["stage"], "simulator-bootstatus")
        self.assertEqual(self.stages()[-1]["state"], "failed")

    def test_stalled_full_boot_exhausts_one_budget_without_reset_or_retry(self):
        self.fake_xcrun("if sys.argv[2] == 'bootstatus': time.sleep(30)\n")
        started = time.monotonic()
        with self.assertRaises(subprocess.TimeoutExpired):
            tunnel_runtime.boot_simulator("device-id", self.root, started + 1)
        self.assertLess(time.monotonic() - started, 5)
        self.assertEqual(len(self.commands()), 3)
        self.assertEqual(self.commands()[-1], ["simctl", "bootstatus", "device-id", "-b"])

    def test_early_launcher_exit_is_distinguished_from_timeout(self):
        launcher = self.spawn("raise SystemExit(7)")
        launcher.wait(timeout=5)
        started = time.monotonic()
        with self.assertRaisesRegex(RuntimeError, "launcher exited with status 7"):
            tunnel_runtime.wait_for_control(self.listen(), launcher, timeout=5)
        self.assertLess(time.monotonic() - started, 1)

    def test_queued_control_connection_is_accepted_after_launcher_exit(self):
        listener = self.listen()
        peer = socket.create_connection(listener.getsockname(), timeout=1)
        self.addCleanup(peer.close)
        launcher = self.spawn("pass")
        launcher.wait(timeout=5)
        control = tunnel_runtime.wait_for_control(listener, launcher, timeout=1)
        self.addCleanup(control.close)
        peer.sendall(b"S")
        control.settimeout(1)
        self.assertEqual(control.recv(1), b"S")

    def test_silent_live_launcher_times_out_and_is_killed(self):
        launcher = self.spawn("import time; time.sleep(30)")
        with self.assertRaisesRegex(TimeoutError, "launcher exit status: still running"):
            tunnel_runtime.wait_for_control(self.listen(), launcher, timeout=0.1)
        self.assertIsNone(launcher.poll())
        tunnel_runtime.cleanup_probe(self.root, self.exe, launcher)
        self.assertEqual(launcher.returncode, -signal.SIGKILL)

    def test_cleanup_kills_only_unique_full_path_child_and_its_launcher(self):
        child = self.spawn("import time; time.sleep(30)")
        launcher = self.spawn("import time; time.sleep(30)")
        snapshot = f"{child.pid} 1 S 00:01 {self.exe}\n"
        with mock.patch.object(tunnel_runtime, "run_stage", return_value=snapshot):
            tunnel_runtime.cleanup_probe(self.root, self.exe, launcher)
        self.assertEqual(child.wait(timeout=5), -signal.SIGKILL)
        self.assertEqual(launcher.returncode, -signal.SIGKILL)
        self.assertEqual(self.stages()[0]["state"], "kill-sent")

    def test_cleanup_does_not_kill_basename_only_or_ambiguous_child(self):
        child = self.spawn("import time; time.sleep(30)")
        snapshots = [f"{child.pid} 1 S 00:01 {self.exe.name}\n",
                     f"{child.pid} 1 S 00:01 {self.exe}\n999999 1 S 00:01 {self.exe}\n"]
        for snapshot in snapshots:
            with self.subTest(snapshot=snapshot):
                launcher = self.spawn("import time; time.sleep(30)")
                with mock.patch.object(tunnel_runtime, "run_stage", return_value=snapshot):
                    tunnel_runtime.cleanup_probe(self.root, self.exe, launcher)
                self.assertIsNone(child.poll())
                self.assertEqual(launcher.returncode, -signal.SIGKILL)

    def test_diagnostics_and_cleanup_errors_preserve_original_startup_failure(self):
        launcher = self.spawn("raise SystemExit(7)")
        launcher.wait(timeout=5)
        with (
            mock.patch.object(tunnel_runtime.subprocess, "Popen", return_value=launcher),
            mock.patch.object(tunnel_runtime, "diagnose", side_effect=OSError("diagnostic failure")),
            mock.patch.object(tunnel_runtime, "cleanup_probe", side_effect=OSError("cleanup failure")),
            self.assertRaisesRegex(RuntimeError, "launcher exited with status 7"),
        ):
            tunnel_runtime.traffic(self.exe, "device-id", self.root)


if __name__ == "__main__":
    unittest.main()
