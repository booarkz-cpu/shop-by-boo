"""Exercise the installed-app release observer against a local anonymous HTTP origin."""
import hashlib
import importlib.util
import json
import threading
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("distribution_observer", ROOT / "scripts/mobile/observe-distribution.py")
observer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(observer)

PREVIOUS, TARGET = "v29.1.0", "v29.2.0"
STEMS = ("corgi-lusi-android", "corgi-lusi-android-admin", "corgi-lusi-client")
MOBILE_TAG = "mobile-v3.9.4-3940-client-v1.10.4-1104"


class Releases:
    def __init__(self):
        self.latest = PREVIOUS
        self.base = ""
        self.corrupt = None
        self.outage = None
        self.requests = []
        self.full_apks = Counter()
        self.events = []
        self.lock = threading.Lock()

    def observe(self, *, promotion=False, on_ready=None, duration=2):
        def record(event):
            self.events.append(event)
            if event["event"] == "ready" and on_ready:
                with self.lock:
                    on_ready()

        previous, target = (PREVIOUS, TARGET) if promotion else (None, None)
        ok = observer.observe(previous, target, 0.02, duration, base=self.base, emit=record)
        assert self.events[-1]["event"] == "result"
        assert self.events[-1]["ok"] is ok
        return ok

    def promote(self):
        self.latest = TARGET

    def respond(self, handler):
        path = urlsplit(handler.path).path
        stem, _, suffix = path.rsplit("/", 1)[-1].rpartition(".")
        if stem not in STEMS:
            return 404, {}, b"unknown app"
        payload = b"APK fixture " + stem.encode()
        if path.startswith("/releases/latest/download/") and suffix == "json":
            if self.outage == stem:
                self.outage = None
                return 404, {}, b"temporary outage"
            return 302, {"Location": f"{self.base}/download/{self.latest}/{stem}.json"}, b""
        if path.startswith("/releases/download/") and suffix in ("json", "apk"):
            location = f"{self.base}/assets/{stem}.{suffix}?temporary=private-redirect"
            return 302, {"Location": location}, b""
        if path == f"/releases/assets/{stem}.json":
            client = stem == "corgi-lusi-client"
            manifest = {
                "versionName": "1.10.4" if client else "3.9.4",
                "versionCode": 1104 if client else 3940,
                "sha256": hashlib.sha256(payload).hexdigest(),
                "apk": f"{self.base}/download/{MOBILE_TAG}/{stem}.apk",
            }
            return 200, {"Content-Type": "application/json"}, json.dumps(manifest).encode()
        if path == f"/releases/assets/{stem}.apk":
            if handler.headers.get("Range") == "bytes=0-0":
                return 206, {"Content-Range": f"bytes 0-0/{len(payload)}"}, payload[:1]
            if handler.command == "GET":
                self.full_apks[stem] += 1
            return 200, {}, b"different APK" if self.corrupt == stem else payload
        return 404, {}, b"unknown path"


@pytest.fixture
def releases(monkeypatch):
    state = Releases()
    monkeypatch.setenv("GITHUB_TOKEN", "observer-test-example")
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setenv("no_proxy", "127.0.0.1")

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            with state.lock:
                status, headers, data = state.respond(self)
                state.requests.append((self.command, self.path, status, self.headers.get("Authorization")))
            self.send_response(status)
            for name, value in headers.items():
                self.send_header(name, value)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            if self.command == "GET":
                self.wfile.write(data)

        do_HEAD = do_GET

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        state.base = f"http://127.0.0.1:{server.server_port}/releases"
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            yield state
        finally:
            server.shutdown()
            thread.join()
    assert all(auth is None for _, _, _, auth in state.requests)
    assert "private-redirect" not in json.dumps(state.events)


def test_snapshot_follows_all_installed_urls_and_downloads_their_bytes(releases):
    assert releases.observe()
    assert {path for method, path, _, _ in releases.requests if method == "GET" and "/latest/" in path} == {
        f"/releases/latest/download/{stem}.json" for stem in STEMS
    }
    assert releases.full_apks == {stem: 1 for stem in STEMS}


def test_observed_transition_rechecks_even_an_unchanged_apk_url(releases):
    assert releases.observe(promotion=True, on_ready=releases.promote)
    assert all(releases.full_apks[stem] >= 2 for stem in STEMS)


def test_one_http_404_remains_a_failure_after_the_manifest_recovers(releases):
    def promote_with_gap():
        releases.promote()
        releases.outage = "corgi-lusi-android-admin"

    assert not releases.observe(promotion=True, on_ready=promote_with_gap)
    statuses = [status for _, path, status, _ in releases.requests if path == "/releases/latest/download/corgi-lusi-android-admin.json"]
    assert statuses.count(404) == 1
    assert 302 in statuses[statuses.index(404) + 1:]


def test_apk_hash_mismatch_fails_snapshot(releases):
    releases.corrupt = "corgi-lusi-client"
    assert not releases.observe()
    assert releases.full_apks[releases.corrupt] == 1


def test_monitor_started_after_promotion_cannot_report_success(releases):
    releases.promote()
    assert not releases.observe(promotion=True)
    assert all(event["event"] != "ready" for event in releases.events)


def test_deadline_without_a_tag_change_cannot_report_success(releases):
    assert not releases.observe(promotion=True, duration=0.16)
    assert releases.full_apks == {stem: 1 for stem in STEMS}
    assert not releases.events[-1]["reached"]
