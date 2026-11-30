#!/usr/bin/env bash
# GitHub-hosted Ubuntu images keep a Microsoft package feed. When
# packages.microsoft.com answers 403, `apt-get update` fails for every
# later install — including the one Playwright runs for Chromium — even
# though this repository does not install Microsoft packages.
#
#   sudo bash scripts/ci/drop-microsoft-apt-feed.sh
#   bash scripts/ci/drop-microsoft-apt-feed.sh --root /tmp/fake-root
set -euo pipefail

root=
if [[ ${1:-} == --root ]]; then
  root=${2:?--root needs a directory}
  shift 2
fi
if [[ $# -ne 0 ]]; then
  echo "Usage: drop-microsoft-apt-feed.sh [--root DIR]" >&2
  exit 2
fi

apt_dir="${root}/etc/apt"
[[ -d $apt_dir ]] || exit 0

python3 - "$apt_dir" <<'PY'
import pathlib
import re
import sys

apt = pathlib.Path(sys.argv[1])
needle = "packages.microsoft.com"
deb822 = re.compile(r"(?m)^(Types|URIs|Suites|Components):")


def rewrite(text: str) -> str:
    if needle not in text:
        return text
    if deb822.search(text):
        kept = [
            stanza.strip("\n")
            for stanza in re.split(r"\n\s*\n", text)
            if needle not in stanza and stanza.strip()
        ]
        return ("\n\n".join(kept) + "\n") if kept else ""
    lines = [line for line in text.splitlines() if needle not in line]
    body = "\n".join(lines).strip("\n")
    return (body + "\n") if body.strip() else ""


files = []
sources = apt / "sources.list"
if sources.is_file():
    files.append(sources)
files.extend(path for path in sorted((apt / "sources.list.d").glob("*")) if path.is_file())
for path in files:
    original = path.read_text(encoding="utf-8", errors="replace")
    updated = rewrite(original)
    if updated == original:
        continue
    if updated.strip():
        path.write_text(updated, encoding="utf-8")
        print(f"edited {path}")
    else:
        path.unlink()
        print(f"removed {path}")
PY
