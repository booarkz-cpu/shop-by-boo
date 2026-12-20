#!/usr/bin/env bash
# Sourced by both Android emulator tests after resolving APK, XRAY and WORK.
# Keep the server, subscription formats and connectivity probe identical across apps.
mkdir -p "$WORK"; cd "$WORK"
UUID="$(cat /proc/sys/kernel/random/uuid)"
cat > xray.json <<JSON
{"log":{"loglevel":"warning"},
 "inbounds":[{"listen":"0.0.0.0","port":10086,"protocol":"vless","settings":{"clients":[{"id":"$UUID"}],"decryption":"none"},
              "streamSettings":{"network":"tcp","security":"none"}}],
 "outbounds":[{"tag":"direct","protocol":"freedom"},{"tag":"check","protocol":"freedom","settings":{"redirect":"127.0.0.1:18080","finalRules":[{"action":"allow","ip":["127.0.0.1"],"port":"18080"}]}}],
 "routing":{"rules":[{"type":"field","ip":["198.18.0.42"],"outboundTag":"check"},
                     {"type":"field","ip":["10.0.2.2"],"port":"18082","outboundTag":"check"}]}}
JSON
mkdir -p page sub
echo "corgi-tunnel-ok" > page/index.html
# v28.81.0: the same server twice — as base64 share links, and as Xray JSON the way Remnawave answers v2rayNG / Happ
# when its response rules say so (full configs with «remarks», socks/http inbounds, geoip/geosite rules).
printf 'vless://%s@10.0.2.2:10086?encryption=none&type=tcp&security=none#corgi-ci' "$UUID" | base64 -w0 > sub/links.txt
cat > sub/json.txt <<JSON
[{"remarks":"corgi-ci-json","dns":{"servers":["1.1.1.1"]},
  "inbounds":[{"tag":"socks","port":10808,"listen":"127.0.0.1","protocol":"socks","settings":{"udp":true}},{"tag":"http","port":10809,"listen":"127.0.0.1","protocol":"http"}],
  "outbounds":[{"tag":"proxy","protocol":"vless","settings":{"vnext":[{"address":"10.0.2.2","port":10086,"users":[{"id":"$UUID","encryption":"none"}]}]},
                "streamSettings":{"network":"tcp","security":"none"}},{"tag":"direct","protocol":"freedom"},{"tag":"block","protocol":"blackhole"}],
  "routing":{"domainStrategy":"IPIfNonMatch","rules":[{"type":"field","ip":["geoip:private"],"outboundTag":"direct"},
             {"type":"field","domain":["geosite:category-ads-all"],"outboundTag":"block"}]}}]
JSON
cp sub/links.txt sub/index.html
"$XRAY" run -c xray.json > xray.log 2>&1 &
primary_xray_pid=$!
python3 -m http.server 18080 --bind 127.0.0.1 --directory page > page.log 2>&1 &
python3 -m http.server 18081 --bind 0.0.0.0 --directory sub > sub.log 2>&1 &
trap 'kill $(jobs -p) 2>/dev/null || true; tail -n 20 xray.log >&2 || true; tail -n 5 page.log >&2 || true' EXIT
sleep 2
curl -fsS http://127.0.0.1:18081/ >/dev/null

# stdin stays open a few seconds: nc closes the connection at end of input, before a tunnelled answer arrives.
probe() { adb shell "(printf 'GET / HTTP/1.0\r\n\r\n'; sleep 4) | toybox nc -w 6 198.18.0.42 80 2>/dev/null" | tr -d '\r' || true; }
