"""Populate the Go cache from the pinned libXray checkout before the Apple build."""
import re
import subprocess
import sys
import time

# Only retry network errors emitted by the Go downloader. In particular, never
# reattempt a build or change the configured proxy, checksum database or pins.
TRANSIENT = re.compile(
    r"operation timed out|i/o timeout|TLS handshake timeout|connection reset by peer|"
    r"temporary failure in name resolution|unexpected EOF|: (?:429|50[0234])\b",
    re.IGNORECASE,
)


def download() -> int:
    for attempt in range(3):
        try:
            result = subprocess.run(["go", "mod", "download"], stderr=subprocess.PIPE, text=True, timeout=120)
        except subprocess.TimeoutExpired:
            print("Go module download exceeded 120 seconds", file=sys.stderr)
            return 124
        if result.returncode == 0:
            return subprocess.run(["go", "mod", "verify"]).returncode
        sys.stderr.write(result.stderr)
        errors = [line for line in result.stderr.splitlines() if line.strip()]
        if attempt == 2 or not errors or not all(TRANSIENT.search(line) for line in errors):
            return result.returncode
        delay = 2 ** (attempt + 1)
        print(f"Transient Go download failure. Retrying in {delay}s (attempt {attempt + 2}/3).", file=sys.stderr)
        time.sleep(delay)
    raise AssertionError("unreachable")


if __name__ == "__main__":
    sys.exit(download())
