#!/usr/bin/env bash
# Verify one built final image: binary inventory, unsuppressed scan, and real on-demand TLS.
set -Eeuo pipefail
cd "${GITHUB_WORKSPACE:-$(git -C "$(dirname "$0")" rev-parse --show-toplevel)}"
: "${CADDY_CANDIDATE_IMAGE:?pass the immutable ID of the built final Caddy image}"
: "${CADDY_EVIDENCE_DIR:?set an isolated artifact directory}"
if [[ ! "$CADDY_CANDIDATE_IMAGE" =~ ^sha256:[0-9a-f]{64}$ ]]; then
  echo 'CADDY_CANDIDATE_IMAGE must be a full local image ID, not a tag or upstream base' >&2
  exit 2
fi
mkdir -p "$CADDY_EVIDENCE_DIR"
CADDY_EVIDENCE_DIR="$(cd "$CADDY_EVIDENCE_DIR" && pwd)"
export CADDY_EVIDENCE_DIR
TRIVY_IMAGE=aquasec/trivy@sha256:8f6bb947dbc528902e11f2f5be52f7b519f6a39d5d148f41166f2040499768fb
cache_dir="$(mktemp -d "${RUNNER_TEMP:-/tmp}/caddy-trivy-cache.XXXXXX")"
export CADDY_TEST_CONTAINER="caddy-live-${GITHUB_RUN_ID:-local}-${RANDOM}-${RANDOM}"
scanner_container="${CADDY_TEST_CONTAINER}-scanner"
inventory_container="${CADDY_TEST_CONTAINER}-inventory"
scanner=(docker run --rm --name "$scanner_container" -v /var/run/docker.sock:/var/run/docker.sock
  -v "$CADDY_EVIDENCE_DIR:/out" -v "$cache_dir:/cache" "$TRIVY_IMAGE")
finish() {
  status=$?
  trap - EXIT
  set +e
  docker rm -fv "$CADDY_TEST_CONTAINER" "$scanner_container" "$inventory_container" >/dev/null 2>&1
  if [ -f "$cache_dir/db/metadata.json" ]; then
    if ! cp "$cache_dir/db/metadata.json" "$CADDY_EVIDENCE_DIR/trivy-db-metadata.json"; then
      [ "$status" -ne 0 ] || status=1
    fi
  else
    echo 'No database metadata was available; see the scanner log.' > "$CADDY_EVIDENCE_DIR/trivy-db-unavailable.txt"
    [ "$status" -ne 0 ] || status=1
  fi
  printf '%s\n' "$status" > "$CADDY_EVIDENCE_DIR/exit-code.txt"
  exit "$status"
}
trap finish EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
printf '%s\n' "$CADDY_CANDIDATE_IMAGE" > "$CADDY_EVIDENCE_DIR/image-id.txt"
printf '%s\n' "$TRIVY_IMAGE" > "$CADDY_EVIDENCE_DIR/scanner-image.txt"
"${scanner[@]}" --cache-dir /cache --version > "$CADDY_EVIDENCE_DIR/trivy-version.txt" 2>&1
docker image inspect "$CADDY_CANDIDATE_IMAGE" > "$CADDY_EVIDENCE_DIR/image-inspect.json"
docker run --rm --name "$inventory_container" --network none --cap-drop ALL --security-opt no-new-privileges \
  --entrypoint caddy "$CADDY_CANDIDATE_IMAGE" build-info > "$CADDY_EVIDENCE_DIR/build-info.txt"
python scripts/ci/check-caddy-image.py "$CADDY_CANDIDATE_IMAGE" "$CADDY_EVIDENCE_DIR"
# Resolve only from this Docker daemon. An unavailable local image must not fall back to a registry.
"${scanner[@]}" image --cache-dir /cache --image-src docker --timeout 5m --scanners vuln \
  --severity HIGH,CRITICAL --ignorefile '' --ignore-unfixed=false --exit-code 1 \
  --format json --output /out/trivy.json "$CADDY_CANDIDATE_IMAGE" \
  > "$CADDY_EVIDENCE_DIR/trivy-scan.log" 2>&1
test -s "$CADDY_EVIDENCE_DIR/trivy.json"
CADDY_LIVE=1 python -m pytest -q -s -rfE tests/live/test_caddy_on_demand.py -p no:cacheprovider \
  2>&1 | tee "$CADDY_EVIDENCE_DIR/pytest.log"
