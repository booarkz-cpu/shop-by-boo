#!/usr/bin/env python3
"""Sample the anonymous update URLs read by installed Android applications."""

import argparse
import hashlib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed, wait
from datetime import datetime, timezone
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

BASE = "https://github.com/booarkz-cpu/shop-by-boo/releases"
STEMS = ("corgi-lusi-android", "corgi-lusi-android-admin", "corgi-lusi-client")
STABLE = r"v[0-9]+\.[0-9]+\.[0-9]+"
MOBILE = r"mobile-v[0-9]+\.[0-9]+\.[0-9]+-[0-9]+-client-v[0-9]+\.[0-9]+\.[0-9]+-[0-9]+"


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def output(event):
    print(json.dumps(event, separators=(",", ":")), flush=True)


class ReleaseRedirect(HTTPRedirectHandler):
    """Keep only the public tag, never the signed URL of the storage backend."""

    def __init__(self, base, name):
        self.pattern = re.compile(rf"{re.escape(base)}/download/({STABLE})/{re.escape(name)}")
        self.tag = None

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        match = self.pattern.fullmatch(newurl)
        if match:
            self.tag = match[1]
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def sample_feed(base, stem):
    name = stem + ".json"
    url = f"{base}/latest/download/{name}"
    redirect = ReleaseRedirect(base, name)
    with build_opener(redirect).open(Request(url), timeout=30) as response:
        if response.status != 200 or not redirect.tag:
            raise ValueError("Expected HTTP 200 after a tagged stable-release redirect")
        raw = response.read(65537)
        if len(raw) > 65536:
            raise ValueError("Manifest exceeds 64 KiB")
        feed = json.loads(raw)
        if not isinstance(feed, dict):
            raise ValueError("Expected a manifest object")
        version, code = feed.get("versionName"), feed.get("versionCode")
        sha, apk = feed.get("sha256"), feed.get("apk")
        if not isinstance(version, str) or not re.fullmatch(r"\d+\.\d+\.\d+", version):
            raise ValueError("Invalid versionName")
        if type(code) is not int or code < 1 or not re.fullmatch(r"[0-9a-f]{64}", str(sha)):
            raise ValueError("Invalid versionCode or SHA-256")
        if not isinstance(apk, str) or not re.fullmatch(
            rf"{re.escape(base)}/download/(?:{STABLE}|{MOBILE})/{re.escape(stem)}\.apk", apk
        ):
            raise ValueError("Manifest references an unexpected APK")
        return dict(tag=redirect.tag, status=response.status, versionName=version, versionCode=code,
                    sha256=sha, apk=apk)


def sample_apk(url, expected, *, full):
    # A fresh GET of a byte checks availability between full hash measurements.
    request = Request(url, headers={} if full else {"Range": "bytes=0-0"})
    with urlopen(request, timeout=60) as response:
        if not full:
            if response.status not in (200, 206) or not response.read(1):
                raise ValueError("No APK bytes available")
            return {"status": response.status}
        if response.status != 200:
            raise ValueError("Expected a full APK response with HTTP 200")
        count, digest = 0, hashlib.sha256()
        while chunk := response.read(1024 * 1024):
            digest.update(chunk)
            count += len(chunk)
        actual = digest.hexdigest()
        return dict(status=response.status, bytes=count, sha256=actual, expected=expected,
                    ok=count > 0 and actual == expected)


def measure(event, stem, function, *args, **kwargs):
    record = dict(event=event, stem=stem, started=utc(), ok=True)
    try:
        record.update(function(*args, **kwargs))
    except HTTPError as error:
        error.close()
        record.update(ok=False, status=error.code, error="HTTPError")
    except (OSError, ValueError, HTTPException) as error:
        # Transport exceptions may contain a short-lived signed redirect URL.
        message = str(error) if type(error) is ValueError else type(error).__name__
        record.update(ok=False, error=message)
    return dict(record, finished=utc())


def observe(previous, target, interval, duration, *, base=BASE, emit=output):
    deadline = time.monotonic() + duration
    ready, reached, failed = False, False, False
    consecutive = 0
    hashes = {}
    logged = set()
    rounds = 0

    def record(row):
        nonlocal failed
        failed |= not row["ok"]
        emit(row)

    def collect_hashes():
        for key, future in hashes.items():
            if key not in logged and future.done():
                row = future.result()
                record(dict(row, tag=key[1], apk=key[2], expected=key[3]))
                logged.add(key)

    with ThreadPoolExecutor(len(STEMS)) as samples, ThreadPoolExecutor(len(STEMS)) as downloads:
        while rounds == 0 or time.monotonic() < deadline:
            collect_hashes()
            verified = {key for key in logged if hashes[key].result()["ok"]}
            rounds += 1
            start = time.monotonic()
            pending = [samples.submit(measure, "feed", stem, sample_feed, base, stem) for stem in STEMS]
            keys, probes = set(), {}
            for future in as_completed(pending):
                row = future.result()
                record(dict(row, url=f"{base}/latest/download/{row['stem']}.json", sample=rounds))
                if not row["ok"]:
                    continue
                stem, tag, url, sha = row["stem"], row["tag"], row["apk"], row["sha256"]
                key = (stem, tag, url, sha)
                keys.add(key)
                if key not in hashes:
                    hashes[key] = downloads.submit(measure, "apk", stem, sample_apk, url, sha, full=True)
                if target:
                    probe = samples.submit(measure, "apk-range", stem, sample_apk, url, sha, full=False)
                    probes[probe] = key
            for future in as_completed(probes):
                stem, tag, url, _ = probes[future]
                record(dict(future.result(), sample=rounds, tag=tag, apk=url))
            collect_hashes()
            tags = {key[1] for key in keys}
            complete = len(keys) == len(STEMS)
            if target is None:
                reached = complete and len(tags) == 1
                break
            if tags - {previous, target} or (target in tags and not ready):
                record(dict(event="window", ok=False, sample=rounds, error="Unexpected tag or missing prior baseline"))
                break
            if complete and tags == {previous} and keys <= verified and not ready:
                ready = True
                emit(dict(event="ready", tag=previous, at=utc()))
            consecutive = consecutive + 1 if complete and tags == {target} else 0
            if consecutive >= 2 and keys <= logged:
                reached = True
                break
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            time.sleep(min(remaining, max(0, start + interval - time.monotonic())))
        wait(hashes.values())
        collect_hashes()
    ok = reached and not failed
    emit(dict(event="result", mode="transition" if target else "baseline", ok=ok,
              previous=previous, target=target, ready=ready, reached=reached, samples=rounds, at=utc()))
    return ok


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--once", action="store_true", help="verify one snapshot")
    mode.add_argument("--from-tag", metavar="STABLE", help="expected tag before promotion")
    parser.add_argument("--to-tag", metavar="STABLE", help="expected tag after promotion")
    parser.add_argument("--interval", type=int, default=15, help="seconds between sample starts (default 15)")
    parser.add_argument("--duration", type=int, default=1800, help="maximum observation window in seconds (default 1800)")
    args = parser.parse_args()
    if bool(args.from_tag) != bool(args.to_tag) or args.interval <= 0 or args.duration <= 0:
        parser.error("use --once or both tags, with positive interval and duration")
    if args.from_tag and (args.from_tag == args.to_tag or
                          not all(re.fullmatch(STABLE, tag) for tag in (args.from_tag, args.to_tag))):
        parser.error("expected two different stable tags of the form vX.Y.Z")
    return 0 if observe(args.from_tag, args.to_tag, args.interval, args.duration) else 1


if __name__ == "__main__":
    raise SystemExit(main())
