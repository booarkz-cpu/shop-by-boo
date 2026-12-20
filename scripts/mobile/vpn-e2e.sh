#!/usr/bin/env bash
# v28.77.0: end-to-end test of the embedded VPN of the Android customer app on an emulator (CI).
#
# The host runs Xray (VLESS over TCP) and serves a subscription with that one server on http://10.0.2.2.
# The Xray server sends 198.18.0.42:80 — a benchmark address nobody answers — to a local page saying
# «corgi-tunnel-ok» (Xray blocks private addresses behind a VLESS inbound by default: «finalRules» allows exactly that
# one local port). So the page is reachable from the emulator only through the tunnel:
#   1. before connecting: no answer;  2. connected: «corgi-tunnel-ok»;  3. disconnected: no answer again.
#
#   bash scripts/mobile/vpn-e2e.sh <app-debug.apk> <xray binary>     (inside android-emulator-runner)
set -euo pipefail
APK="$(realpath "$1")"; XRAY="$(realpath "$2")"  # absolute: the script works in its own directory below
PKG="${CORGI_PKG:-shop.remnawave.user.preview}"
WORK="${RUNNER_TEMP:-/tmp}/vpn-e2e"
source "$(dirname "${BASH_SOURCE[0]}")/vpn-e2e-fixture.sh"
state() { adb shell "run-as $PKG cat shared_prefs/shop_vpn.xml 2>/dev/null" | sed -n 's/.*name="state">\([a-z]*\)<.*/\1/p'; }

adb install -r "$APK" >/dev/null
adb shell appops set "$PKG" ACTIVATE_VPN allow
# Release a real subscription only after the user has cancelled its pending start.
late="$(mktemp -d "$WORK/late.XXXXXX")"
python3 - "$late" <<'PY' &
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

signals = Path(sys.argv[1])


class DelayedSubscription(BaseHTTPRequestHandler):
    def do_GET(self):
        signals.joinpath("requested").touch()
        for _ in range(120):
            if signals.joinpath("release").exists():
                break
            time.sleep(0.1)
        else:
            return
        body = Path("sub/links.txt").read_bytes()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        signals.joinpath("sent").touch()


with HTTPServer(("127.0.0.1", 0), DelayedSubscription) as server:
    signals.joinpath("port").write_text(str(server.server_port))
    server.timeout = 45
    server.handle_request()
PY
late_pid=$!
for i in $(seq 1 50); do [ -s "$late/port" ] && break; sleep 0.1; done
port="$(cat "$late/port")"
# Wait for both signals. The HTTP request can reach the host before SharedPreferences.apply()
# has written the connecting state to disk, and am start -W can spend the response budget drawing UI.
adb shell am start -n "$PKG/shop.remnawave.user.MainActivity" --es corgi_vpn_test "http://10.0.2.2:$port/" >/dev/null
for i in $(seq 1 100); do
    pending_state="$(state || true)"
    if [ -f "$late/requested" ] && [ "$pending_state" = connecting ]; then break; fi
    sleep 0.1
done
if [ ! -f "$late/requested" ] || [ "$pending_state" != connecting ]; then
    requested=no
    [ ! -f "$late/requested" ] || requested=yes
    printf 'FAIL: delayed subscription not pending (requested=%s, state=%s)\n' "$requested" "${pending_state:-unavailable}" >&2
    adb shell "run-as $PKG cat shared_prefs/shop_vpn.xml 2>/dev/null" | sed -n 's/.*name="error">\([^<]*\)<.*/VPN error: \1/p' >&2 || true
    exit 1
fi
adb shell am start -n "$PKG/shop.remnawave.user.MainActivity" --ez corgi_vpn_stop true >/dev/null
for i in $(seq 1 30); do [ "$(state)" = off ] && break; sleep 0.1; done
[ "$(state)" = off ] || { echo "FAIL: cancellation did not stop the VPN" >&2; exit 1; }
touch "$late/release"
wait "$late_pid"
[ -f "$late/sent" ] || { echo "FAIL: late subscription not delivered" >&2; exit 1; }
if probe | grep -q corgi-tunnel-ok; then echo "FAIL: tunnel active after cancellation" >&2; exit 1; fi
[ "$(state)" = off ] || { echo "FAIL: late subscription restarted the VPN" >&2; exit 1; }
echo "Pending start cancelled: late subscription ignored"

for fmt in links json; do
cp "sub/$fmt.txt" sub/index.html
echo "— subscription as $fmt"
if probe | grep -q corgi-tunnel-ok; then echo "FAIL: the check page answers without the tunnel" >&2; exit 1; fi
echo "1/3 without the tunnel: no answer (as expected)"

adb shell am start -W -n "$PKG/shop.remnawave.user.MainActivity" --es corgi_vpn_test "http://10.0.2.2:18081/" >/dev/null
for i in $(seq 1 30); do [ "$(state)" = on ] && break; sleep 2; done
[ "$(state)" = on ] || { echo "FAIL: the VPN did not connect (state: $(state))" >&2; adb shell "run-as $PKG cat shared_prefs/shop_vpn.xml" >&2 || true; exit 1; }
adb shell dumpsys connectivity | grep -q "VPN" || echo "note: dumpsys shows no VPN network"
ok=""; for i in $(seq 1 10); do if probe | grep -q corgi-tunnel-ok; then ok=1; break; fi; sleep 2; done
[ -n "$ok" ] || { echo "FAIL: connected, but the check page does not answer through the tunnel" >&2; exit 1; }
echo "2/3 connected: the page answers only the tunnel can reach"

adb shell am start -W -n "$PKG/shop.remnawave.user.MainActivity" --ez corgi_vpn_stop true >/dev/null
for i in $(seq 1 15); do [ "$(state)" = off ] && break; sleep 2; done
[ "$(state)" = off ] || { echo "FAIL: the VPN did not disconnect" >&2; exit 1; }
sleep 2
if probe | grep -q corgi-tunnel-ok; then echo "FAIL: the page still answers after disconnecting" >&2; exit 1; fi
echo "3/3 disconnected: no answer again"

# C3 (v28.88.0): the customer's own rule «block 198.18.0.42» is put before the subscription's routing — connected,
# yet the check page stays silent; without the rule it answers again. Single quotes: no brace expansion in adb shell.
start_with(){ adb shell "am start -W -n $PKG/shop.remnawave.user.MainActivity --es corgi_vpn_tuning '$1' --es corgi_vpn_test http://10.0.2.2:18081/" >/dev/null; }
start_with '{"rules":[{"match":"198.18.0.42","action":"block"}]}'
for i in $(seq 1 30); do [ "$(state)" = on ] && break; sleep 2; done
[ "$(state)" = on ] || { echo "FAIL: the VPN with an own rule did not connect (state: $(state))" >&2; adb shell "run-as $PKG cat shared_prefs/shop_vpn.xml" >&2 || true; exit 1; }
sleep 4
if probe | grep -q corgi-tunnel-ok; then echo "FAIL: the blocked address still answers through the tunnel" >&2; exit 1; fi
echo "4/4 own rule «block»: connected, the blocked address does not answer"
adb shell am start -W -n "$PKG/shop.remnawave.user.MainActivity" --ez corgi_vpn_stop true >/dev/null
for i in $(seq 1 15); do [ "$(state)" = off ] && break; sleep 2; done
start_with ''
for i in $(seq 1 30); do [ "$(state)" = on ] && break; sleep 2; done
ok=""; for i in $(seq 1 10); do if probe | grep -q corgi-tunnel-ok; then ok=1; break; fi; sleep 2; done
[ -n "$ok" ] || { echo "FAIL: after removing the rule the page does not answer through the tunnel" >&2; exit 1; }
echo "    rule removed: the page answers through the tunnel again"
adb shell am start -W -n "$PKG/shop.remnawave.user.MainActivity" --ez corgi_vpn_stop true >/dev/null
for i in $(seq 1 15); do [ "$(state)" = off ] && break; sleep 2; done
done
echo "Embedded VPN: PASS"
