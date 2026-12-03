#!/usr/bin/env bash
# Usage: scripts/ci/check-xray-pool.sh /path/to/pinned/AndroidLibXrayLite
# Backend Python dependencies and the wrapper's Go modules must be installed.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
wrapper="$(cd "${1:?Supply the pinned AndroidLibXrayLite checkout}" && pwd)"
pin="$(sed -nE 's/^COMMIT="\$\{XRAY_AAR_COMMIT:-([0-9a-f]{40})\}"$/\1/p' "$root/scripts/mobile/build-xray-aar.sh")"
[[ -n "$pin" && "$(git -C "$wrapper" rev-parse HEAD)" == "$pin" ]]
git -C "$wrapper" diff --quiet HEAD -- go.mod go.sum
POOL_BALANCERS="$(mktemp)"
trap 'rm -f "$POOL_BALANCERS"' EXIT
export POOL_BALANCERS
PYTHONPATH="$root/services/backend" python3 - <<'PY'
import json
import os
from pathlib import Path
from app.rw_autoselect import ALGORITHMS, build_template
hosts = [f"0000000{i}-0000-4000-8000-000000000000" for i in (1, 2, 3)]
Path(os.environ["POOL_BALANCERS"]).write_text(json.dumps({
    name: build_template({}, hosts, name)["routing"]["balancers"][0] for name in ALGORITHMS
}))
PY
cd "$wrapper"
GOTOOLCHAIN=local GOPROXY=off GOSUMDB=off go test -mod=readonly -v -count=1 "$root/scripts/ci/xray_pool_test.go"
