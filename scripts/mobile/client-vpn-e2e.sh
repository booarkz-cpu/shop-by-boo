#!/usr/bin/env bash
# v28.79.0: end-to-end test of «Корги Люси: клиент» (apps/vpn-client/android) on an emulator (CI) — the same check as
# scripts/mobile/vpn-e2e.sh of the customer app: the subscription is imported, the app connects, the page behind the
# tunnel answers, the app disconnects.
#
# The host runs Xray (VLESS over TCP) and serves a subscription with that one server on http://10.0.2.2.
# The Xray server sends 198.18.0.42:80 — a benchmark address nobody answers — to a local page saying
# «corgi-tunnel-ok» (Xray blocks private addresses behind a VLESS inbound by default: «finalRules» allows exactly that
# one local port). So the page is reachable from the emulator only through the tunnel:
#   1. before connecting: no answer;  2. connected: «corgi-tunnel-ok»;  3. disconnected: no answer again.
#
#   bash scripts/mobile/client-vpn-e2e.sh <app-debug.apk> <xray binary>     (inside android-emulator-runner)
set -euo pipefail
APK="$(realpath "$1")"; XRAY="$(realpath "$2")"  # absolute: the script works in its own directory below
PKG="${CORGI_PKG:-shop.corgi.client.preview}"
WORK="${RUNNER_TEMP:-/tmp}/client-vpn-e2e"
source "$(dirname "${BASH_SOURCE[0]}")/vpn-e2e-fixture.sh"
state() { adb shell "run-as $PKG cat shared_prefs/client_vpn.xml 2>/dev/null" | sed -n 's/.*name="state">\([a-z_]*\)<.*/\1/p'; }

check_tunnel() {
  local stage="$1" current
  current="$(state)"
  if [[ "$current" != on ]]; then
    echo "FAIL: $stage left the VPN in state $current" >&2
    return 1
  fi
  if ! probe | grep -q corgi-tunnel-ok; then
    echo "FAIL: $stage left the VPN without traffic" >&2
    return 1
  fi
  current="$(state)"
  if [[ "$current" != on ]]; then
    echo "FAIL: $stage changed the VPN state during the probe to $current" >&2
    return 1
  fi
  echo "$stage: VPN state and data path retained"
}

check_background_and_resume() {
  local result
  result="$(adb shell am start -W -a android.intent.action.MAIN -c android.intent.category.HOME)" || return 1
  if ! grep -q '^Status: ok$' <<< "${result//$'\r'/}"; then
    echo "FAIL: Android launcher did not open: $result" >&2
    return 1
  fi
  check_tunnel "in background" || return 1

  # No test connect or import extras: the running session must be available after returning.
  result="$(adb shell am start -W -n "$PKG/shop.corgi.client.ui.MainActivity")" || return 1
  if ! grep -q '^Status: ok$' <<< "${result//$'\r'/}"; then
    echo "FAIL: Android client did not resume: $result" >&2
    return 1
  fi
  check_tunnel "after resume"
}

adb install -r "$APK" >/dev/null
adb shell appops set "$PKG" ACTIVATE_VPN allow
for fmt in links json; do
cp "sub/$fmt.txt" sub/index.html
echo "— subscription as $fmt"
if probe | grep -q corgi-tunnel-ok; then echo "FAIL: the check page answers without the tunnel" >&2; exit 1; fi
echo "1/3 without the tunnel: no answer (as expected)"

adb shell am start -W -n "$PKG/shop.corgi.client.ui.MainActivity" --es client_test_import "http://10.0.2.2:18081/" --ez client_test_connect true >/dev/null
for i in $(seq 1 30); do [ "$(state)" = on ] && break; sleep 2; done
[ "$(state)" = on ] || { echo "FAIL: the VPN did not connect (state: $(state))" >&2; adb shell "run-as $PKG cat shared_prefs/client_vpn.xml" >&2 || true; exit 1; }
adb shell dumpsys connectivity | grep -q "VPN" || echo "note: dumpsys shows no VPN network"
ok=""; for i in $(seq 1 10); do if probe | grep -q corgi-tunnel-ok; then ok=1; break; fi; sleep 2; done
[ -n "$ok" ] || { echo "FAIL: connected, but the check page does not answer through the tunnel" >&2; exit 1; }
echo "2/3 connected: the page answers only the tunnel can reach"
if [[ "$fmt" = links ]]; then
  check_background_and_resume
fi

adb shell am start -W -n "$PKG/shop.corgi.client.ui.MainActivity" --ez client_test_stop true >/dev/null
for i in $(seq 1 15); do [ "$(state)" = off ] && break; sleep 2; done
[ "$(state)" = off ] || { echo "FAIL: the VPN did not disconnect" >&2; exit 1; }
sleep 2
if probe | grep -q corgi-tunnel-ok; then echo "FAIL: the page still answers after disconnecting" >&2; exit 1; fi
echo "3/3 disconnected: no answer again"
done
# Interrupt a real in-flight probe, then immediately replace the subscription and reconnect.
# The stale probe must not replace the new tunnel's state, even past the old warning deadline.
echo "— disconnect while checking, restart with another profile"
cp sub/links.txt sub/index.html
adb shell "am start -W -n $PKG/shop.corgi.client.ui.MainActivity --es client_test_settings '{\"pingUrl\":\"https://198.18.0.43/\"}' --es client_test_import http://10.0.2.2:18081/ --ez client_test_connect true" >/dev/null
for i in $(seq 1 50); do [ "$(state)" = checking ] && break; sleep 0.2; done
[ "$(state)" = checking ] || { echo "FAIL: the pending probe did not start" >&2; exit 1; }
adb shell am start -W -n "$PKG/shop.corgi.client.ui.MainActivity" --ez client_test_stop true >/dev/null
for i in $(seq 1 30); do [ "$(state)" = off ] && break; sleep 0.2; done
[ "$(state)" = off ] || { echo "FAIL: stop while checking was ignored" >&2; exit 1; }
cp sub/json.txt sub/index.html
adb shell "am start -W -n $PKG/shop.corgi.client.ui.MainActivity --es client_test_settings '{\"pingUrl\":\"https://www.gstatic.com/generate_204\"}' --es client_test_import http://10.0.2.2:18081/ --ez client_test_connect true" >/dev/null
for i in $(seq 1 30); do [ "$(state)" = on ] && break; sleep 2; done
[ "$(state)" = on ] || { echo "FAIL: replacement profile did not connect" >&2; exit 1; }
for i in $(seq 1 17); do
  sleep 1
  [ "$(state)" = on ] || { echo "FAIL: a late callback replaced the active state" >&2; exit 1; }
done
probe | grep -q corgi-tunnel-ok || { echo "FAIL: replacement tunnel does not carry traffic" >&2; exit 1; }
adb shell am start -W -n "$PKG/shop.corgi.client.ui.MainActivity" --ez client_test_stop true >/dev/null
for i in $(seq 1 15); do [ "$(state)" = off ] && break; sleep 1; done
[ "$(state)" = off ] || { echo "FAIL: replacement tunnel did not stop" >&2; exit 1; }
if probe | grep -q corgi-tunnel-ok; then echo "FAIL: the replacement tunnel leaked after stop" >&2; exit 1; fi
echo "restart during checking: replacement tunnel stable, probe blocked after stop"

# v1.10.0: «подключён» only after the tunnel answered. The check page of the app is pointed at an address nobody answers:
# the state must not become «on» — it stays «checking» and turns into «no_answer» (a warning) after 15 seconds, while the
# tunnel itself keeps working (the page behind it still answers) and is not dropped.
echo "— a silent server: a warning, the VPN stays"
cp sub/links.txt sub/index.html
adb shell "am start -W -n $PKG/shop.corgi.client.ui.MainActivity --es client_test_settings '{\"pingUrl\":\"https://198.18.0.43/\"}' --es client_test_import http://10.0.2.2:18081/ --ez client_test_connect true" >/dev/null
seen=""; for i in $(seq 1 40); do s="$(state)"; case "$s" in on) echo "FAIL: «on» although the check page never answered" >&2; exit 1;; checking) seen=1;; no_answer) break;; esac; sleep 2; done
[ "$(state)" = no_answer ] || { echo "FAIL: no warning for a silent server (state: $(state))" >&2; adb shell "run-as $PKG cat files/logs/app.log" >&2 || true; exit 1; }
[ -n "$seen" ] || echo "note: «checking» was not caught between the polls"
ok=""; for i in $(seq 1 10); do if probe | grep -q corgi-tunnel-ok; then ok=1; break; fi; sleep 2; done
[ -n "$ok" ] || { echo "FAIL: the tunnel was dropped while the warning is shown" >&2; exit 1; }
echo "a silent server: the state is «no_answer», the tunnel still carries traffic"
adb shell am start -W -n "$PKG/shop.corgi.client.ui.MainActivity" --ez client_test_stop true >/dev/null
for i in $(seq 1 15); do [ "$(state)" = off ] && break; sleep 2; done
[ "$(state)" = off ] || { echo "FAIL: the VPN did not disconnect after the warning" >&2; exit 1; }
# v1.3.0: «только прокси» — no VPN interface; SOCKS5 and HTTP on the device with a login and password. The host reaches
# them through adb forward: with the password the check page answers through the server, without it the proxy refuses,
# and the device itself (no tunnel) still cannot reach the page.
echo "— proxy only (SOCKS5 / HTTP with a password)"
cp sub/links.txt sub/index.html
# One string for the device's shell, the JSON in single quotes there: unquoted, its shell would brace-expand «{a,b}».
SETTINGS='{"pingUrl":"https://www.gstatic.com/generate_204","tunnelMode":"proxy","proxyAuth":true,"httpAuth":true,"proxyUser":"ci","proxyPass":"cisecret","socksPort":10808,"httpPort":10809}'
adb shell "am start -W -n $PKG/shop.corgi.client.ui.MainActivity --es client_test_settings '$SETTINGS' --es client_test_import http://10.0.2.2:18081/ --ez client_test_connect true" >/dev/null
for i in $(seq 1 30); do [ "$(state)" = on ] && break; sleep 2; done
[ "$(state)" = on ] || { echo "FAIL: proxy mode did not start (state: $(state))" >&2; adb shell "run-as $PKG cat shared_prefs/client_vpn.xml" >&2 || true
  adb shell "run-as $PKG cat files/logs/app.log" >&2 || true; adb logcat -d | grep -iE "corgi|AndroidRuntime|FATAL|ForegroundService" | tail -60 >&2 || true; exit 1; }
adb forward tcp:18808 tcp:10808 >/dev/null; adb forward tcp:18809 tcp:10809 >/dev/null
ok=""; for i in $(seq 1 10); do
  if curl -s --max-time 8 --socks5-hostname ci:cisecret@127.0.0.1:18808 http://198.18.0.42/ | grep -q corgi-tunnel-ok; then ok=1; break; fi; sleep 2; done
[ -n "$ok" ] || { echo "FAIL: SOCKS5 with the password does not reach the page through the server" >&2; exit 1; }
curl -s --max-time 8 -x http://ci:cisecret@127.0.0.1:18809 http://198.18.0.42/ | grep -q corgi-tunnel-ok || { echo "FAIL: HTTP proxy with the password" >&2; exit 1; }
if curl -s --max-time 8 --socks5-hostname 127.0.0.1:18808 http://198.18.0.42/ | grep -q corgi-tunnel-ok; then echo "FAIL: SOCKS5 answers without the password" >&2; exit 1; fi
if curl -s --max-time 8 -x http://127.0.0.1:18809 http://198.18.0.42/ | grep -q corgi-tunnel-ok; then echo "FAIL: HTTP proxy answers without the password" >&2; exit 1; fi
if probe | grep -q corgi-tunnel-ok; then echo "FAIL: proxy-only mode tunnels the whole device" >&2; exit 1; fi
echo "proxy only: SOCKS5 and HTTP work with the password, refuse without it; the device has no tunnel"
adb shell am start -W -n "$PKG/shop.corgi.client.ui.MainActivity" --ez client_test_stop true >/dev/null
for i in $(seq 1 15); do [ "$(state)" = off ] && break; sleep 2; done
[ "$(state)" = off ] || { echo "FAIL: proxy mode did not stop" >&2; exit 1; }
adb forward --remove-all || true
# With two explicit servers (Auto already balances), fail the selected server while the VPN is up.
# The same tunnel-only HTTP page verifies health before and after the real switch, without an external probe.
echo "— Smart Failover switches to the second server when the first server stops"
sed 's/"port":10086,/"port":10087,/' xray.json > xray-secondary.json
"$XRAY" run -c xray-secondary.json > xray-secondary.log 2>&1 &
secondary_xray_pid=$!
printf 'vless://%s@10.0.2.2:10086?encryption=none&type=tcp&security=none#corgi-primary\nvless://%s@10.0.2.2:10087?encryption=none&type=tcp&security=none#corgi-secondary\n' \
  "$UUID" "$UUID" | base64 -w0 > sub/index.html
# Android permits cleartext only to the fixture host. Global routing sends this health URL through Xray;
# port 18082 has no local HTTP listener and is redirected to the page only by the fixture server.
settings='{"pingUrl":"http://10.0.2.2:18082/","routing":"global","tunnelMode":"tun","smartFailover":true,"failoverSeconds":15}'
active_server() { adb shell "run-as $PKG cat shared_prefs/client.xml" | sed -n 's/.*name="active_server">\([0-9]*\)<.*/\1/p'; }
adb shell "am start -W -n $PKG/shop.corgi.client.ui.MainActivity --es client_test_settings '$settings' --ei client_test_server 0 --es client_test_import http://10.0.2.2:18081/ --ez client_test_connect true" >/dev/null
for i in $(seq 1 30); do [ "$(state)" = on ] && break; sleep 2; done
[ "$(active_server)" = 0 ] || { echo "FAIL: Smart Failover did not start on the primary server" >&2; exit 1; }
check_tunnel "Smart Failover primary"
kill -0 "$secondary_xray_pid" || { cat xray-secondary.log >&2; exit 1; }
kill "$primary_xray_pid"
wait "$primary_xray_pid" || true
# A health probe runs every 10 seconds, can take 8 seconds, and must fail for at least 15 seconds.
for i in $(seq 1 45); do
  if [ "$(active_server)" = 1 ] && [ "$(state)" = on ]; then break; fi
  sleep 2
done
if [ "$(active_server)" != 1 ] || [ "$(state)" != on ]; then
  echo "FAIL: Smart Failover did not connect the secondary server" >&2
  adb shell "run-as $PKG cat files/logs/app.log" >&2 || true
  tail -n 20 xray-secondary.log >&2
  exit 1
fi
adb shell "run-as $PKG cat files/logs/app.log" > failover-app.log
grep -Fq '[VPN] failover 0 -> 1:' failover-app.log || { echo "FAIL: no automatic failover recorded" >&2; exit 1; }
check_tunnel "Smart Failover secondary"
# Read new state entries even when the real cleanup takes less than one polling interval.
stop_events() { adb shell "run-as $PKG cat files/logs/app.log" | tr -d '\r' | sed -nE 's/.*\[VPN\] (stopping|stopped)$/\1/p'; }
previous_events="$(stop_events | wc -l)"
adb shell am start -W -n "$PKG/shop.corgi.client.ui.MainActivity" --ez client_test_stop true >/dev/null
for i in $(seq 1 15); do [ "$(state)" = off ] && break; sleep 2; done
[ "$(state)" = off ] || { echo "FAIL: the secondary tunnel did not stop" >&2; exit 1; }
stop_events | tail -n "+$((previous_events + 1))" | diff -u <(printf 'stopping\nstopped\n') -
echo "Disconnect: stopping then off after tunnel cleanup"
if probe | grep -q corgi-tunnel-ok; then echo "FAIL: the secondary tunnel still carries traffic after stop" >&2; exit 1; fi

# The UI tests that follow install their own build: the one installed here must not stay in the way.
adb uninstall "$PKG" >/dev/null 2>&1 || true
echo "Corgi client VPN: PASS"
