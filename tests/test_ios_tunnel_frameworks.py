"""XCFramework validation and bounded host-side simulator harness behavior."""

import importlib.util
import json
import os
import plistlib
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import yaml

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


class ModuleDownloadTests(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("download_go_modules", FILE.with_name("download_go_modules.py"))
        self.downloader = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.downloader)

    def simulate(self, results):
        with mock.patch.object(self.downloader.subprocess, "run", side_effect=results) as run, \
                mock.patch.object(self.downloader.time, "sleep") as sleep, mock.patch.object(sys, "stderr"):
            status = self.downloader.download()
        calls = [call.args[0] for call in run.call_args_list]
        delays = [call.args[0] for call in sleep.call_args_list]
        return status, calls, delays

    def test_timeout_and_proxy_outage_retry_only_download_then_verify(self):
        timeout = 'go: golang.org/x/time@v0.16.0: Get "https://proxy.golang.org/...": read tcp: operation timed out'
        failures = [subprocess.CompletedProcess([], 1, stderr=timeout),
                    subprocess.CompletedProcess([], 1, stderr="go: reading module.zip: 503 Service Unavailable")]
        success = subprocess.CompletedProcess([], 0)
        status, calls, delays = self.simulate([*failures, success, success])
        self.assertEqual(status, 0)
        self.assertEqual(calls, [["go", "mod", "download"]] * 3 + [["go", "mod", "verify"]])
        self.assertEqual(delays, [2, 4])

    def test_transient_failures_are_bounded(self):
        failure = subprocess.CompletedProcess([], 7, stderr="go: reading module.zip: i/o timeout")
        self.assertEqual(self.simulate([failure] * 3), (7, [["go", "mod", "download"]] * 3, [2, 4]))

    def test_permanent_or_mixed_failures_are_not_retried(self):
        for message in ("checksum mismatch", "go: read: i/o timeout\nSECURITY ERROR", "404 Not Found", ""):
            with self.subTest(message=message):
                failure = subprocess.CompletedProcess([], 3, stderr=message)
                self.assertEqual(self.simulate([failure]), (3, [["go", "mod", "download"]], []))

    def test_verify_failure_and_process_timeout_stop_the_build(self):
        results = [subprocess.CompletedProcess([], 0), subprocess.CompletedProcess([], 2)]
        self.assertEqual(self.simulate(results), (2, [["go", "mod", "download"], ["go", "mod", "verify"]], []))
        self.assertEqual(self.simulate([subprocess.TimeoutExpired("go", 120)]), (124, [["go", "mod", "download"]], []))

    def test_apple_build_and_both_cache_keys_include_the_downloader(self):
        script = FILE.with_name("build-tunnel-frameworks.sh").read_text()
        helper = "scripts/ios/download_go_modules.py"
        self.assertLess(script.index(helper), script.index("python3 build/main.py apple gomobile"))
        for filename in ("ci.yml", "mobile-release.yml"):
            workflow = (tunnel_runtime.ROOT / ".github/workflows" / filename).read_text()
            key, = [line for line in workflow.splitlines() if "key: ios-tunnel-" in line]
            self.assertIn(helper, key)


class FrameworkSourceFetchTests(unittest.TestCase):
    commit = "1" * 40
    dns_error = "fatal: unable to access 'https://github.com/heiher/hev-socks5-tunnel/': Could not resolve host: github.com"

    def run_fetch(self, failures=(), checked_out=None):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            script = root / "scripts/ios/build-tunnel-frameworks.sh"
            script.parent.mkdir(parents=True)
            shutil.copyfile(FILE.with_name(script.name), script)
            commands = root / "commands.jsonl"
            git = root / "git"
            git.write_text(f"#!{sys.executable}\n" + '''
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
log = Path(os.environ["COMMANDS"])
history = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
with log.open("a") as out:
    print(json.dumps(args), file=out)
if args[0] == "init":
    (Path(args[-1]) / ".git").mkdir(parents=True)
elif args[2:4] == ["remote", "get-url"]:
    print("https://github.com/heiher/hev-socks5-tunnel")
elif args[2] == "fetch":
    attempt = sum(call[2:3] == ["fetch"] for call in history)
    failures = json.loads(os.environ["FETCH_FAILURES"])
    if attempt < len(failures):
        print(failures[attempt], file=sys.stderr)
        sys.exit(128)
elif args[2] == "rev-parse":
    print(os.environ["CHECKED_OUT"])
elif args[2:4] == ["submodule", "sync"]:
    sys.exit(77)  # Stop before the macOS build commands.
''')
            git.chmod(0o755)
            sleep = root / "sleep"
            sleep.write_text("#!/bin/sh\n" 'printf "%s\\n" "$1" >> "$DELAYS"\n')
            sleep.chmod(0o755)
            delays_path = root / "delays"
            result = subprocess.run(["bash", script], capture_output=True, text=True, timeout=10,
                                    env={**os.environ, "PATH": f"{root}{os.pathsep}{os.environ['PATH']}",
                                         "RUNNER_TEMP": str(root), "HEV_COMMIT": self.commit,
                                         "COMMANDS": str(commands), "DELAYS": str(delays_path),
                                         "FETCH_FAILURES": json.dumps(failures),
                                         "CHECKED_OUT": checked_out or self.commit})
            calls = [json.loads(line)[2:] for line in commands.read_text().splitlines()]
            delays = delays_path.read_text().splitlines() if delays_path.exists() else []
            return result, calls, delays

    def test_dns_failure_retries_the_same_pinned_fetch(self):
        result, calls, delays = self.run_fetch([self.dns_error])
        self.assertEqual(result.returncode, 77, result.stderr)
        self.assertEqual([call for call in calls if call[0] == "fetch"],
                         [["fetch", "-q", "--depth", "1", "origin", self.commit]] * 2)
        self.assertEqual(delays, ["2"])
        self.assertEqual(calls.count(["checkout", "-q", "--detach", "FETCH_HEAD"]), 1)

    def test_persistent_dns_failure_stops_before_checkout(self):
        result, calls, delays = self.run_fetch([self.dns_error] * 3)
        self.assertEqual(result.returncode, 128)
        self.assertEqual(sum(call[0] == "fetch" for call in calls), 3)
        self.assertEqual(delays, ["2", "4"])
        self.assertFalse(any(call[0] == "checkout" for call in calls))

    def test_unrelated_or_mixed_errors_do_not_retry(self):
        for error in ("fatal: remote error: not our ref", f"{self.dns_error}\nfatal: bad object"):
            with self.subTest(error=error):
                result, calls, delays = self.run_fetch([error])
                self.assertEqual(result.returncode, 128)
                self.assertEqual(sum(call[0] == "fetch" for call in calls), 1)
                self.assertEqual(delays, [])
                self.assertIn(error, result.stderr)

    def test_wrong_commit_does_not_reach_submodules(self):
        result, calls, delays = self.run_fetch(checked_out="2" * 40)
        self.assertEqual(result.returncode, 1)
        self.assertFalse(any(call[0] == "submodule" for call in calls))
        self.assertEqual(delays, [])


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
        self.udid = "A6574FEC-AE06-46C2-92CC-F2BBAB2A5601"
        self.runtime = "com.apple.CoreSimulator.SimRuntime.iOS-26-4"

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

    def stages(self, directory=None):
        return [json.loads(line) for line in ((directory or self.root) / "stages.jsonl").read_text().splitlines()]

    def inventory(self, state="Booted"):
        return {"devices": {self.runtime: [{"udid": self.udid, "name": "iPhone 17 Pro",
                                           "isAvailable": True, "state": state}]}}

    def save_record(self):
        (self.root / "simulator.json").write_text(json.dumps({"schema": 1, "runtime": self.runtime, "udid": self.udid}))

    def fake_xcrun(self, behavior, inventory=None, *, inventory_delay=0):
        # A real subprocess fixture exercises timeouts/failure propagation on Linux;
        # it is not evidence that an Apple simulator has passed native validation.
        script = self.root / "xcrun"
        inventory_file = self.root / "inventory.json"
        inventory_file.write_text(json.dumps(inventory if inventory is not None else self.inventory("Shutdown")))
        script.write_text(
            f"#!{sys.executable}\nimport json, sys, time\n"
            f"with open({str(self.root / 'commands.jsonl')!r}, 'a') as log:\n"
            "    log.write(json.dumps(sys.argv[1:]) + '\\n')\n"
            "if sys.argv[1:] == ['simctl', 'list', 'devices', 'available', '-j']:\n"
            f"    time.sleep({inventory_delay!r})\n"
            f"    with open({str(inventory_file)!r}) as state: print(state.read())\n"
            "    sys.exit(0)\n"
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
            tunnel_runtime.prewarm_simulator(self.root)
        self.assertEqual(caught.exception.returncode, 7)
        self.assertEqual(self.commands(), [
            ["simctl", "list", "devices", "available", "-j"],
            ["simctl", "runtime", "dyld_shared_cache", "update", "--all"],
        ])
        self.assertIn("cache failed", (self.root / "prewarm/runtime-cache.stderr.log").read_text())
        self.assertFalse((self.root / "simulator.json").exists())

    def test_already_booted_device_still_requires_full_boot_success(self):
        self.fake_xcrun("sys.exit(149 if sys.argv[2] == 'boot' else 0)\n", self.inventory())
        tunnel_runtime.prewarm_simulator(self.root)
        device = tunnel_runtime.prepared_simulator(self.root, time.monotonic() + 5)
        self.assertEqual(device, self.udid)
        tunnel_runtime.wait_for_simulator(device, self.root, time.monotonic() + 5)
        self.assertEqual(self.commands(), [
            ["simctl", "list", "devices", "available", "-j"],
            ["simctl", "runtime", "dyld_shared_cache", "update", "--all"],
            ["simctl", "list", "devices", "available", "-j"],
            ["simctl", "bootstatus", self.udid],
        ])

    def test_full_boot_failure_is_not_accepted(self):
        self.fake_xcrun("sys.exit(4 if sys.argv[2] == 'bootstatus' else 0)\n")
        with self.assertRaises(subprocess.CalledProcessError) as caught:
            tunnel_runtime.wait_for_simulator(self.udid, self.root, time.monotonic() + 5)
        self.assertEqual(caught.exception.returncode, 4)
        self.assertEqual(self.stages()[-1]["stage"], "simulator-bootstatus")
        self.assertEqual(self.stages()[-1]["state"], "failed")

    def test_stalled_full_boot_exhausts_one_budget_without_reset_or_retry(self):
        self.fake_xcrun("if sys.argv[2] == 'bootstatus': time.sleep(30)\n")
        started = time.monotonic()
        with self.assertRaises(subprocess.TimeoutExpired):
            tunnel_runtime.wait_for_simulator(self.udid, self.root, started + 1)
        self.assertLess(time.monotonic() - started, 5)
        self.assertEqual(self.commands(), [["simctl", "bootstatus", self.udid]])

    def test_prewarm_saves_identity_and_later_logs_do_not_overwrite_early_logs(self):
        self.fake_xcrun("")
        tunnel_runtime.prewarm_simulator(self.root)
        record = json.loads((self.root / "simulator.json").read_text())
        self.assertEqual(record, {"schema": 1, "runtime": self.runtime, "udid": self.udid})
        self.assertEqual(self.commands()[-1], ["simctl", "boot", self.udid])
        self.assertFalse(any("bootstatus" in command for command in self.commands()))
        early = {path.name: path.read_bytes() for path in (self.root / "prewarm").iterdir()}
        (self.root / "inventory.json").write_text(json.dumps(self.inventory()))
        device = tunnel_runtime.prepared_simulator(self.root, time.monotonic() + 5)
        tunnel_runtime.wait_for_simulator(device, self.root, time.monotonic() + 5)
        self.assertEqual(early, {path.name: path.read_bytes() for path in (self.root / "prewarm").iterdir()})
        self.assertNotEqual((self.root / "simulator-inventory.log").read_bytes(), early["simulator-inventory.log"])

    def test_failed_early_boot_does_not_leave_a_previous_device_record(self):
        self.fake_xcrun("sys.exit(8 if sys.argv[2] == 'boot' else 0)\n")
        self.save_record()
        with self.assertRaises(subprocess.CalledProcessError):
            tunnel_runtime.prewarm_simulator(self.root)
        self.assertFalse((self.root / "simulator.json").exists())

    def test_prewarm_timeout_does_not_publish_a_prepared_identity(self):
        self.fake_xcrun("if sys.argv[2] == 'boot': time.sleep(30)\n")
        with (
            mock.patch.object(tunnel_runtime, "PREWARM_TIMEOUT", 0.2),
            self.assertRaises((subprocess.TimeoutExpired, TimeoutError)),
        ):
            tunnel_runtime.prewarm_simulator(self.root)
        self.assertFalse((self.root / "simulator.json").exists())

    def test_slow_inventory_does_not_consume_cache_and_boot_budget(self):
        self.fake_xcrun("time.sleep(0.2 if sys.argv[2] == 'runtime' else 1.0)\n", inventory_delay=1.5)
        # create=True also lets this reproduce the old single-budget starvation.
        with mock.patch.multiple(tunnel_runtime, PREWARM_INVENTORY_TIMEOUT=3.0, PREWARM_TIMEOUT=2.0, create=True):
            tunnel_runtime.prewarm_simulator(self.root)
        record = json.loads((self.root / "simulator.json").read_text())
        self.assertEqual(record, {"schema": 1, "runtime": self.runtime, "udid": self.udid})
        stages = self.stages(self.root / "prewarm")
        starts = {entry["stage"]: entry["timeout_seconds"] for entry in stages
                  if entry["state"] == "started" and entry["stage"] in {"simulator-inventory", "runtime-cache", "simulator-boot"}}
        for stage, budget in (("simulator-inventory", 3.0), ("runtime-cache", 2.0)):
            self.assertGreater(starts[stage], 0)
            self.assertLessEqual(starts[stage], budget)
        inventory_elapsed = next(entry["elapsed_seconds"] for entry in stages
                                 if entry["stage"] == "simulator-inventory" and entry["state"] == "completed")
        # A shared 2s budget cannot retain this much time after discovery.
        # The margin tolerates trace rounding without imposing a short scheduler gap.
        self.assertGreater(inventory_elapsed + starts["runtime-cache"], 2.25)
        self.assertLess(starts["simulator-boot"], starts["runtime-cache"] - 0.15)
        self.assertEqual(self.commands(), [
            ["simctl", "list", "devices", "available", "-j"],
            ["simctl", "runtime", "dyld_shared_cache", "update", "--all"],
            ["simctl", "boot", self.udid],
        ])

    def test_default_inventory_budget_covers_the_observed_cold_runner_timeout(self):
        self.assertEqual(tunnel_runtime.PREWARM_INVENTORY_TIMEOUT, 300)
        self.assertEqual(tunnel_runtime.PREWARM_TIMEOUT, 60)
        self.assertEqual(tunnel_runtime.STARTUP_TIMEOUT, 90)
        workflow = yaml.safe_load((tunnel_runtime.ROOT / ".github/workflows/ci.yml").read_text())
        stages = workflow["jobs"]["ios-extensions"]["steps"]
        warmup = next(step for step in stages if "--prewarm" in step.get("run", ""))
        self.assertGreaterEqual(warmup["timeout-minutes"] * 60,
                                tunnel_runtime.PREWARM_INVENTORY_TIMEOUT + tunnel_runtime.PREWARM_TIMEOUT + 60)

    def test_inventory_timeout_stops_before_cache_or_boot_and_clears_identity(self):
        self.fake_xcrun("", inventory_delay=30)
        self.save_record()
        with (
            mock.patch.multiple(tunnel_runtime, PREWARM_INVENTORY_TIMEOUT=1.0, PREWARM_TIMEOUT=3.0, create=True),
            self.assertRaises(subprocess.TimeoutExpired) as caught,
        ):
            tunnel_runtime.prewarm_simulator(self.root)
        self.assertGreater(caught.exception.timeout, 0)
        self.assertLessEqual(caught.exception.timeout, 1.0)
        self.assertEqual(self.commands(), [["simctl", "list", "devices", "available", "-j"]])
        self.assertFalse((self.root / "simulator.json").exists())
        failed = self.stages(self.root / "prewarm")[-1]
        self.assertEqual((failed["stage"], failed["state"], failed["error"]), ("simulator-inventory", "failed", "TimeoutExpired"))

    def test_cache_and_boot_still_share_one_bounded_request_budget(self):
        self.fake_xcrun("time.sleep(0.7)\n", inventory_delay=0.1)
        with (
            mock.patch.multiple(tunnel_runtime, PREWARM_INVENTORY_TIMEOUT=2.0, PREWARM_TIMEOUT=1.2, create=True),
            self.assertRaises(subprocess.TimeoutExpired) as caught,
        ):
            tunnel_runtime.prewarm_simulator(self.root)
        self.assertLess(caught.exception.timeout, 0.6)
        self.assertEqual(self.commands(), [
            ["simctl", "list", "devices", "available", "-j"],
            ["simctl", "runtime", "dyld_shared_cache", "update", "--all"],
            ["simctl", "boot", self.udid],
        ])
        self.assertFalse((self.root / "simulator.json").exists())
        failed = self.stages(self.root / "prewarm")[-1]
        self.assertEqual((failed["stage"], failed["state"], failed["error"]), ("simulator-boot", "failed", "TimeoutExpired"))

    def test_main_does_not_launch_probe_when_full_readiness_fails(self):
        self.save_record()
        self.fake_xcrun("sys.exit(4 if sys.argv[2] == 'bootstatus' else 0)\n", self.inventory())
        with (
            mock.patch.object(tunnel_runtime, "compile_probe"),
            mock.patch.object(tunnel_runtime, "traffic") as traffic,
            self.assertRaises(subprocess.CalledProcessError),
        ):
            tunnel_runtime.main(["--diagnostics-dir", str(self.root)])
        traffic.assert_not_called()

    def test_missing_or_corrupt_record_fails_without_selecting_another_device(self):
        self.fake_xcrun("")
        valid = {"schema": 1, "runtime": self.runtime, "udid": self.udid}
        contents = [None, "{", "[]", json.dumps({**valid, "schema": True}),
                    json.dumps({**valid, "udid": "device-id"}), json.dumps({**valid, "runtime": "other"})]
        for content in contents:
            with self.subTest(content=content):
                path = self.root / "simulator.json"
                if content is None:
                    path.unlink(missing_ok=True)
                else:
                    path.write_text(content)
                with self.assertRaises((OSError, ValueError)):
                    tunnel_runtime.prepared_simulator(self.root, time.monotonic() + 5)
        self.assertFalse((self.root / "commands.jsonl").exists())

    def test_changed_inventory_order_does_not_change_prepared_identity(self):
        self.save_record()
        other = self.inventory()
        other["devices"][self.runtime][0]["udid"] = "07AB3AAD-1CD3-49D8-8BE8-6A00DAE0F963"
        inventory = {"devices": {"com.apple.CoreSimulator.SimRuntime.iOS-26-5": other["devices"][self.runtime],
                                  **self.inventory()["devices"]}}
        self.fake_xcrun("", inventory)
        self.assertEqual(tunnel_runtime.prepared_simulator(self.root, time.monotonic() + 5), self.udid)
        self.assertEqual(self.commands(), [["simctl", "list", "devices", "available", "-j"]])

    def test_missing_ambiguous_unavailable_or_shutdown_device_is_not_rebooted(self):
        self.save_record()
        self.fake_xcrun("")
        states = ["missing-runtime", "missing-uuid", "duplicate", "unavailable", "shutdown"]
        for state in states:
            with self.subTest(state=state):
                inventory = self.inventory()
                devices = inventory["devices"][self.runtime]
                if state == "missing-runtime":
                    inventory["devices"] = {}
                elif state == "missing-uuid":
                    devices[0]["udid"] = "07AB3AAD-1CD3-49D8-8BE8-6A00DAE0F963"
                elif state == "duplicate":
                    devices.append(dict(devices[0]))
                elif state == "unavailable":
                    devices[0]["isAvailable"] = False
                else:
                    devices[0]["state"] = "Shutdown"
                (self.root / "inventory.json").write_text(json.dumps(inventory))
                with self.assertRaisesRegex(ValueError, "missing, ambiguous or no longer booted"):
                    tunnel_runtime.prepared_simulator(self.root, time.monotonic() + 5)
        self.assertEqual(self.commands(), [["simctl", "list", "devices", "available", "-j"]] * len(states))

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
