"""Record the customer VPN banner actually displayed by the Android emulator in each app language."""
import hashlib
import json
import re
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = "shop.remnawave.user.preview"
ACTIVITY = f"{PACKAGE}/shop.remnawave.user.MainActivity"


def wait_for_banner(expected: str) -> str:
    dump = "/sdcard/corgi-vpn-banner.xml"
    deadline = time.monotonic() + 45
    last_observation = "no matching accessibility description"
    while time.monotonic() < deadline:
        subprocess.run(["adb", "shell", "rm", "-f", dump], check=True)
        subprocess.run(["adb", "shell", "uiautomator", "dump", dump], check=False, stdout=subprocess.DEVNULL)
        result = subprocess.run(["adb", "exec-out", "cat", dump], capture_output=True)
        if result.returncode == 0:
            try:
                nodes = ElementTree.fromstring(result.stdout).iter("node")
                for node in nodes:
                    observed = node.get("content-desc")
                    if node.get("package") == PACKAGE and observed == expected:
                        return observed
            except ElementTree.ParseError as error:
                last_observation = f"unreadable accessibility tree ({error})"
        else:
            last_observation = "accessibility tree unavailable"
        time.sleep(1)
    raise RuntimeError(f"Android did not display {expected!r}: {last_observation}")


def main() -> None:
    output = ROOT / "shots"
    output.mkdir(exist_ok=True)
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    package = subprocess.check_output(["adb", "shell", "dumpsys", "package", PACKAGE], text=True)
    version = re.search(r"\bversionName=(\S+)", package)
    build = re.search(r"\bversionCode=(\d+)", package)
    if not version or not build:
        raise RuntimeError(f"Could not identify the installed build of {PACKAGE}")
    captures = []
    for language in ("ru", "en", "uk"):
        values = "values" if language == "ru" else f"values-{language}"
        strings = ElementTree.parse(ROOT / "apps/vpn-shop/android/app/src/main/res" / values / "strings.xml")
        title = strings.findtext("string[@name='vpn_banner_title']")
        caption = strings.findtext("string[@name='vpn_banner_caption']")
        if not title or not caption:
            raise ValueError(f"Missing VPN banner text for {language}")
        expected = f"{title}. {caption}"
        subprocess.run(["adb", "shell", "am", "force-stop", PACKAGE], check=True)
        subprocess.run(["adb", "shell", "am", "start", "-W", "-n", ACTIVITY, "--ez", "corgi_demo", "true",
                        "--es", "corgi_tab", "vpn", "--es", "corgi_lang", language], check=True)
        subprocess.run(["bash", str(ROOT / "scripts/mobile/emulator-quiet.sh"), "dismiss"], check=True)
        observed = wait_for_banner(expected)
        timestamp = datetime.now(timezone.utc).isoformat()
        png = subprocess.check_output(["adb", "exec-out", "screencap", "-p"])
        if not png.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError(f"Invalid Android screenshot for {language}")
        name = "android-vpn.png" if language == "ru" else f"android-vpn-{language}.png"
        (output / name).write_bytes(png)
        captures.append(dict(language=language, route="vpn", scenario="default VPN banner, demo mode",
                             expected=expected, observed=observed, captured_at=timestamp, path=name,
                             status="passed", sha256=hashlib.sha256(png).hexdigest()))
    evidence = dict(app=PACKAGE, version=version[1], build=int(build[1]), commit=revision, captures=captures)
    (output / "android-vpn-locales.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
