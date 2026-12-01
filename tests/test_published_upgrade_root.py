"""The signed upgrade marker is written only while the emulator shell is root.

Publish mobile updates on 679d4bb2 installed client-v1.10.1 after a reboot and then
failed: adbd was no longer root, so /data/user/0/shop.corgi.client/.corgi-upgrade-ci
could not be created. The three upgrades before that reboot had already passed.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/mobile/test-published-upgrade.sh"


def test_private_marker_waits_until_root_is_restored():
    text = SCRIPT.read_text(encoding="utf-8")
    function = text[text.index("check_upgrade()") : text.index("\ncheck_upgrade vpn-shop")]
    install = function.index('adb install "$previous/$name.apk"')
    root = function.index("ensure_emulator_root")
    marker = function.index('marker="/data/user/0/$package/.corgi-upgrade-ci"')
    write = function.index("printf '%s' '$token' > '$marker'")
    assert install < root < marker < write
    helper = text[text.index("ensure_emulator_root()") : text.index("\n[[ $(adb shell getprop")]
    assert "adb root" in helper
    assert 'id -u' in helper
