"""Exercise the simulator's real Swift/native engine using only loopback endpoints."""

import argparse
import contextlib
import http.server
import json
import os
import platform
import re
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IOS = ROOT / "apps/vpn-shop/ios"
CLIENT = socket.inet_aton("198.18.0.2")
SERVER = socket.inet_aton("192.0.2.53")
FAMILY = struct.pack("!I", socket.AF_INET)
QUESTION = b"\x05corgi\x04test\0\0\x01\0\x01"
PREWARM_INVENTORY_TIMEOUT = 300
PREWARM_TIMEOUT = 60  # shared runtime-cache and single boot-request budget
PREPARATION_TIMEOUT = 300
STARTUP_TIMEOUT = 90
DIAGNOSTIC_TIMEOUT = 30
CLEANUP_TIMEOUT = 5


class Endpoint(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/corgi":
            self.send_error(404)
            return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"corgi tunnel")


def event(directory, stage, state, **details):
    record = {"stage": stage, "state": state, **details}
    line = json.dumps(record, sort_keys=True)
    print(line, file=sys.stderr, flush=True)
    with (directory / "stages.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(line + "\n")


def run_stage(directory, deadline, stage, args, *, check=True):
    """Reject commands exceeding a shared budget, including late successful returns.

    OS process creation/termination can delay reporting a subprocess timeout;
    the workflow step supplies the separate outer execution limit.
    """
    started = time.monotonic()
    remaining = deadline - started
    if remaining <= 0:
        event(directory, stage, "budget-exhausted")
        raise TimeoutError(f"No time remains for {stage}")
    event(directory, stage, "started", timeout_seconds=round(remaining, 3))
    output = directory / f"{stage}.log"
    errors = directory / f"{stage}.stderr.log"
    result = None
    try:
        with output.open("w", encoding="utf-8") as stream, errors.open("w", encoding="utf-8") as stderr:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(f"No time remains for {stage}")
            result = subprocess.run(args, stdout=stream, stderr=stderr,
                                    timeout=remaining, check=check)
        if time.monotonic() >= deadline:
            raise TimeoutError(f"{stage} completed after its shared deadline")
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError) as exc:
        event(directory, stage, "failed", elapsed_seconds=round(time.monotonic() - started, 3),
              error=type(exc).__name__,
              returncode=getattr(exc, "returncode", result.returncode if result is not None else None))
        for path in (output, errors):
            if path.exists():
                print(path.read_text(encoding="utf-8", errors="replace")[-16000:], file=sys.stderr, flush=True)
        raise
    event(directory, stage, "completed", elapsed_seconds=round(time.monotonic() - started, 3),
          returncode=result.returncode)
    return output.read_text(encoding="utf-8", errors="replace")


def simulator_inventory(directory, deadline):
    return json.loads(run_stage(directory, deadline, "simulator-inventory",
                                ["xcrun", "simctl", "list", "devices", "available", "-j"]))["devices"]


def prewarm_simulator(directory):
    """Start cold-boot migrations while the existing app/extension build runs."""
    state_path = directory / "simulator.json"
    state_path.unlink(missing_ok=True)
    early = directory / "prewarm"
    early.mkdir(exist_ok=True)
    event(early, "prewarm", "started", inventory_timeout_seconds=PREWARM_INVENTORY_TIMEOUT,
          cache_boot_timeout_seconds=PREWARM_TIMEOUT, runner_image=os.environ.get("ImageVersion"),
          macos_version=platform.mac_ver()[0], architecture=platform.machine())
    devices = simulator_inventory(early, time.monotonic() + PREWARM_INVENTORY_TIMEOUT)
    runtime, device = next((runtime, device) for runtime, group in devices.items() if ".iOS-" in runtime
                           for device in group if device["name"].startswith("iPhone") and device["isAvailable"])
    # Successful but slow discovery must not consume the cache/boot request allowance.
    deadline = time.monotonic() + PREWARM_TIMEOUT
    # Apple documents this preparation in Xcode 26.4 release notes (170836966).
    run_stage(early, deadline, "runtime-cache",
              ["xcrun", "simctl", "runtime", "dyld_shared_cache", "update", "--all"])
    if device["state"] == "Booted":
        event(early, "simulator-boot", "already-booted", device=device["udid"])
    else:
        run_stage(early, deadline, "simulator-boot", ["xcrun", "simctl", "boot", device["udid"]])
    record = {"schema": 1, "runtime": runtime, "udid": device["udid"]}
    state_path.write_text(json.dumps(record) + "\n", encoding="utf-8")
    event(early, "prewarm", "boot-requested", device=device["udid"], runtime=runtime)


def prepared_simulator(directory, deadline):
    """Validate the saved identity without selecting or booting another device."""
    try:
        record = json.loads((directory / "simulator.json").read_text(encoding="utf-8"))
        if (not isinstance(record, dict) or set(record) != {"schema", "runtime", "udid"}
                or type(record["schema"]) is not int or record["schema"] != 1
                or not isinstance(record["udid"], str)
                or not re.fullmatch(r"[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}", record["udid"])
                or not isinstance(record["runtime"], str)
                or not re.fullmatch(r"com\.apple\.CoreSimulator\.SimRuntime\.iOS-\d+(?:-\d+)*", record["runtime"])):
            raise ValueError("Invalid prepared simulator record; run --prewarm first")
        devices = simulator_inventory(directory, deadline)
        matching = [device for device in devices.get(record["runtime"], [])
                    if device.get("udid") == record["udid"] and device.get("isAvailable") is True
                    and device.get("name", "").startswith("iPhone")]
        if len(matching) != 1 or matching[0].get("state") != "Booted":
            raise ValueError("Prepared simulator is missing, ambiguous or no longer booted")
    except (OSError, ValueError, TypeError, KeyError) as exc:
        event(directory, "prepared-device", "failed", error=type(exc).__name__)
        raise
    event(directory, "prepared-device", "validated", device=record["udid"], runtime=record["runtime"])
    return record["udid"]


def wait_for_simulator(device, directory, deadline):
    # A requested boot is not readiness: migration/system-app startup must finish
    # before the one and only Swift probe launch, even after the intervening build.
    # Omit -b so this readiness check cannot initiate a second boot.
    run_stage(directory, deadline, "simulator-bootstatus", ["xcrun", "simctl", "bootstatus", device])


def compile_probe(exe, directory, deadline):
    frameworks = IOS / "Frameworks"
    xray = next((frameworks / "LibXray.xcframework").glob("ios-*-simulator/LibXray.framework"))
    hev = next((frameworks / "HevSocks5Tunnel.xcframework").glob("ios-*-simulator/libhev-socks5-tunnel.a"))
    sdk = run_stage(directory, deadline, "simulator-sdk",
                    ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-path"]).strip()
    run_stage(directory, deadline, "compile-probe", [
        "xcrun", "swiftc", "-swift-version", "6", "-sdk", sdk,
        "-target", f"{platform.machine()}-apple-ios16.0-simulator",
        "-F", xray.parent, "-framework", "LibXray", "-framework", "NetworkExtension",
        "-framework", "Security", "-framework", "SystemConfiguration",
        "-I", hev.parent / "Headers/HevSocks5Tunnel", hev, "-lresolv",
        IOS / "Shared/CorgiXray.swift", IOS / "CorgiTunnel/PacketTunnelProvider.swift",
        Path(__file__).with_name("TunnelRuntime.swift"), "-o", exe,
    ])
    run_stage(directory, deadline, "sign-probe", ["codesign", "--force", "--sign", "-", exe])


def wait_for_control(listener, probe, timeout=STARTUP_TIMEOUT):
    """Report an early launcher exit without spending the whole startup allowance."""
    deadline = time.monotonic() + timeout
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            code = probe.poll()
            raise TimeoutError(f"simulator probe did not connect to host control port within {timeout}s "
                               f"(simctl launcher exit status: {code if code is not None else 'still running'})")
        listener.settimeout(min(0.2, remaining))
        try:
            control = listener.accept()[0]
        except socket.timeout:
            code = probe.poll()
            if code is not None:
                raise RuntimeError(f"simctl launcher exited with status {code} before the probe control connection")
        else:
            if time.monotonic() < deadline:
                return control
            control.close()


def probe_pid(process_state, exe, *, exact_path=False):
    """A basename is useful for sampling; only a unique full path permits killing."""
    names = (str(exe),) if exact_path else (str(exe), exe.name)
    candidates = []
    for row in process_state.splitlines():
        fields = row.split(maxsplit=4)
        if len(fields) == 5 and fields[0].isdigit() and fields[4] in names:
            candidates.append(int(fields[0]))
    return candidates[0] if len(candidates) == 1 else None


def diagnose(directory, exe, device, probe):
    """Collect only test/runner state; never print environment or process arguments."""
    deadline = time.monotonic() + DIAGNOSTIC_TIMEOUT
    process_state = run_stage(directory, deadline, "process-state",
                              ["ps", "-ax", "-o", "pid=,ppid=,state=,etime=,comm="], check=False)
    child_pid = probe_pid(process_state, exe)
    markers = (directory / "probe.log").read_text(encoding="utf-8", errors="replace")
    match = re.search(r"^corgi-tunnel-runtime stage=entered-main pid=(\d+)$", markers, re.MULTILINE)
    # A unique executable in ps identifies a pre-main child too. Without one,
    # sample only our launcher; an absent Swift marker is not a child exit status.
    pid = child_pid if child_pid is not None else probe.pid
    event(directory, "diagnostics", "started", device=device, launcher_pid=probe.pid,
          probe_pid=child_pid, entered_main_pid=int(match[1]) if match else None,
          sample_target="probe" if child_pid is not None else "launcher")
    commands = [
        ("startup-stack", ["sample", str(pid), "1", "-file", directory / "startup-stack.txt"]),
        ("simulator-state", ["xcrun", "simctl", "list", "devices", "booted", "-j"]),
        ("probe-load-commands", ["xcrun", "otool", "-l", exe]),
        ("probe-dependencies", ["xcrun", "otool", "-L", exe]),
    ]
    for stage, args in commands:
        try:
            run_stage(directory, deadline, stage, args, check=False)
        except (OSError, subprocess.SubprocessError):
            # A failed diagnostic must preserve the original test exception.
            pass
        if time.monotonic() >= deadline:
            break


def cleanup_probe(directory, exe, probe):
    """Bound cleanup without hiding the original failure or killing another probe."""
    deadline = time.monotonic() + CLEANUP_TIMEOUT
    try:
        state = run_stage(directory, deadline, "cleanup-process-state",
                          ["ps", "-ax", "-o", "pid=,ppid=,state=,etime=,comm="], check=False)
        child_pid = probe_pid(state, exe, exact_path=True)
        if child_pid is None:
            event(directory, "probe-cleanup", "unconfirmed", reason="no unique full executable path")
        else:
            try:
                os.kill(child_pid, signal.SIGKILL)
                event(directory, "probe-cleanup", "kill-sent", probe_pid=child_pid)
            except ProcessLookupError:
                event(directory, "probe-cleanup", "already-exited", probe_pid=child_pid)
    except Exception as exc:
        print(f"iOS child cleanup incomplete: {type(exc).__name__}", file=sys.stderr, flush=True)
    try:
        if probe.poll() is None:
            probe.kill()
            probe.wait(timeout=max(0, deadline - time.monotonic()))
        event(directory, "launcher-cleanup", "exited", returncode=probe.returncode)
    except Exception as exc:
        print(f"iOS launcher cleanup incomplete: {type(exc).__name__}", file=sys.stderr, flush=True)


def datagram(query):
    udp = struct.pack("!HHHH", 53001, 53, 8 + len(query), 0) + query
    header = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(udp), 1, 0, 64, 17, 0, CLIENT, SERVER)
    total = sum(struct.unpack("!10H", header))
    while total >> 16:
        total = (total & 0xffff) + (total >> 16)
    return FAMILY + header[:10] + struct.pack("!H", total ^ 0xffff) + header[12:] + udp


def check_dns(link, peer, dns, cycle):
    query = struct.pack("!6H", 300 + cycle, 0x0100, 1, 0, 0, 0) + QUESTION
    link.sendto(datagram(query), peer)
    incoming, sender = dns.recvfrom(2048)
    assert incoming == query, "DNS question changed on the way through hev and Xray"
    answer = (struct.pack("!6H", 300 + cycle, 0x8180, 1, 1, 0, 0) + QUESTION
              + b"\xc0\x0c" + struct.pack("!HHIH", 1, 1, 60, 4) + socket.inet_aton("192.0.2.42"))
    dns.sendto(answer, sender)
    frame, source = link.recvfrom(65535)
    assert peer == source and frame[:4] == FAMILY
    ip = frame[4:]
    assert ip[0] >> 4 == 4 and ip[9] == 17 and ip[12:20] == SERVER + CLIENT
    offset = (ip[0] & 0x0f) * 4
    sport, dport, length, _ = struct.unpack_from("!4H", ip, offset)
    assert (sport, dport, length) == (53, 53001, 8 + len(answer))
    assert ip[offset + 8:offset + length] == answer, "DNS answer did not reach the external fd"


def traffic(exe, device, directory):
    with contextlib.ExitStack() as stack:
        web = stack.enter_context(http.server.ThreadingHTTPServer(("127.0.0.1", 0), Endpoint))
        threading.Thread(target=web.serve_forever, daemon=True).start()
        stack.callback(web.shutdown)
        endpoint = web.server_port
        dns = stack.enter_context(socket.socket(socket.AF_INET, socket.SOCK_DGRAM))
        dns.bind(("127.0.0.1", endpoint))
        link = stack.enter_context(socket.socket(socket.AF_INET, socket.SOCK_DGRAM))
        link.bind(("127.0.0.1", 0))
        listener = stack.enter_context(socket.socket())
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        dns.settimeout(15)
        link.settimeout(15)
        output = stack.enter_context((directory / "probe.log").open("w", encoding="utf-8"))
        launched = time.monotonic()
        probe = subprocess.Popen(["xcrun", "simctl", "spawn", device, exe,
                                  str(listener.getsockname()[1]), str(link.getsockname()[1]), str(endpoint)],
                                 stdout=output, stderr=subprocess.STDOUT)
        event(directory, "probe-startup", "started", launcher_pid=probe.pid, device=device,
              timeout_seconds=STARTUP_TIMEOUT)
        passed = False
        try:
            control = wait_for_control(listener, probe)
            event(directory, "probe-startup", "connected", elapsed_seconds=round(time.monotonic() - launched, 3))
            with control:
                control.settimeout(15)
                for cycle in (1, 2):
                    marker, peer = link.recvfrom(64)
                    assert marker == f"ready-{cycle}".encode(), marker
                    tcp_body = subprocess.check_output([
                        "curl", "--silent", "--show-error", "--fail", "--max-time", "10",
                        "--noproxy", "", "--socks5", "127.0.0.1:10808", "http://192.0.2.53/corgi",
                    ])
                    assert tcp_body == b"corgi tunnel"
                    check_dns(link, peer, dns, cycle)
                    control.sendall(b"S")
                    assert link.recvfrom(64) == (f"stopped-{cycle}".encode(), peer)
                    with socket.socket() as tcp:
                        tcp.settimeout(2)
                        assert tcp.connect_ex(("127.0.0.1", 10808)) != 0, "SOCKS listener survived stop"
                    print(f"cycle {cycle}: TCP, DNS over UDP through external fd, native stop and fd ownership OK", flush=True)
                    control.sendall(b"N")
            if probe.wait(timeout=15):
                raise RuntimeError("simulator probe failed")
            event(directory, "probe-traffic", "passed", cycles=2)
            passed = True
        except Exception as exc:
            event(directory, "probe-traffic", "failed", error=type(exc).__name__,
                  elapsed_seconds=round(time.monotonic() - launched, 3), launcher_returncode=probe.poll())
            try:
                diagnose(directory, exe, device, probe)
            except Exception as diagnostic_error:
                print(f"iOS diagnostics incomplete: {type(diagnostic_error).__name__}", file=sys.stderr, flush=True)
            raise
        finally:
            if not passed:
                try:
                    cleanup_probe(directory, exe, probe)
                except Exception as cleanup_error:
                    print(f"iOS cleanup incomplete: {type(cleanup_error).__name__}", file=sys.stderr, flush=True)
            try:
                print((directory / "probe.log").read_text(encoding="utf-8", errors="replace")[-16000:],
                      file=sys.stderr, flush=True)
            except OSError as exc:
                print(f"iOS probe log unavailable: {type(exc).__name__}", file=sys.stderr, flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prewarm", action="store_true", help="request simulator boot before the app build")
    parser.add_argument("--diagnostics-dir", type=Path,
                        default=Path(os.environ.get("RUNNER_TEMP", tempfile.gettempdir())) / "ios-tunnel-runtime")
    args = parser.parse_args(argv)
    directory = args.diagnostics_dir
    directory.mkdir(parents=True, exist_ok=True)
    if args.prewarm:
        prewarm_simulator(directory)
        return
    deadline = time.monotonic() + PREPARATION_TIMEOUT
    event(directory, "preparation", "started", timeout_seconds=PREPARATION_TIMEOUT,
          host_architecture=platform.machine())
    with tempfile.TemporaryDirectory(dir=os.environ.get("RUNNER_TEMP")) as work:
        exe = Path(work) / "corgi-tunnel-runtime"
        compile_probe(exe, directory, deadline)
        device = prepared_simulator(directory, deadline)
        wait_for_simulator(device, directory, deadline)
        traffic(exe, device, directory)


if __name__ == "__main__":
    main()
