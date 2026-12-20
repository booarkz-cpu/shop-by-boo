"""Every GitHub Actions workflow is valid YAML with triggers and jobs.

A workflow file GitHub cannot parse does not fail a pull request: it only records a «startup failure» run with no
jobs, so its checks are simply missing and the rest of the CI looks green. In v28.100.0 a `: ` inside an unquoted
`script:` value did exactly that to «Android client app». This test catches it before the merge."""
from __future__ import annotations

import pathlib
import re

import pytest
import yaml

WORKFLOWS = sorted((pathlib.Path(__file__).resolve().parents[1] / ".github/workflows").glob("*.y*ml"))


def test_there_are_workflows():
    assert len(WORKFLOWS) > 10


def test_lint_checks_cabinet_translations_before_installing_tools():
    ci = next(path for path in WORKFLOWS if path.name == "ci.yml")
    steps = yaml.load(ci.read_text(), Loader=yaml.BaseLoader)["jobs"]["lint"]["steps"]
    commands = [step for step in steps if "run" in step]
    assert commands[0]["run"] == "python scripts/generate-cabinet-strings.py --check"
    assert not {"if", "continue-on-error"} & commands[0].keys()


def test_dependency_queue_uses_a_read_only_pr_signal_and_only_trusted_main_code():
    audit_file = next(path for path in WORKFLOWS if path.name == "autonomous-audit.yml")
    queue_file = audit_file.with_name("dependabot-queue.yml")
    audit = yaml.load(audit_file.read_text(), Loader=yaml.BaseLoader)
    queue = yaml.load(queue_file.read_text(), Loader=yaml.BaseLoader)
    assert set(audit['on']['pull_request']['types']) == {'opened', 'reopened', 'synchronize', 'closed'}
    assert audit['permissions'] == {'contents': 'read'}
    assert "github.event.action != 'closed'" in audit['jobs']['audit']['if']
    assert set(queue['on']) == {'workflow_run', 'push', 'schedule', 'workflow_dispatch'}
    assert queue['on']['workflow_run'] == {'workflows': [audit['name']], 'types': ['requested']}
    assert queue['on']['push']['branches'] == ['main']
    intake = queue['jobs']['intake']
    for boundary in ("github.ref == 'refs/heads/main'", "github.event.workflow_run.event == 'pull_request'",
                     "github.event.workflow_run.path == '.github/workflows/autonomous-audit.yml'",
                     'github.event.workflow_run.head_repository.id == github.event.repository.id'):
        assert boundary in intake['if']
    assert intake['concurrency'] == {'group': 'dependabot-queue', 'cancel-in-progress': 'false'}
    steps = intake['steps']
    assert [step['uses'].split('@')[0] for step in steps] == ['actions/checkout', 'actions/github-script']
    assert steps[0]['with']['ref'] == 'main' and steps[0]['with']['persist-credentials'] == 'false'
    assert 'context.payload' not in steps[1]['with']['script']


def test_docker_matrix_uses_separate_read_and_write_cache_scopes():
    workflow = next(path for path in WORKFLOWS if path.name == "docker.yml")
    job = yaml.safe_load(workflow.read_text(encoding="utf-8"))["jobs"]["build-and-push"]
    (build,) = [step["with"] for step in job["steps"] if step.get("uses", "").startswith("docker/build-push-action@")]
    # All builds run in parallel on a single ref. They must not overwrite each other's BuildKit cache.
    def options(key, name):
        value = build[key].replace("${{ matrix.name }}", name)
        return dict(part.split("=", 1) for part in value.split(","))

    scopes = set()
    for entry in job["strategy"]["matrix"]["include"]:
        read, write = options("cache-from", entry["name"]), options("cache-to", entry["name"])
        assert read["type"] == write["type"] == "gha"
        assert read.get("scope") and read["scope"] == write["scope"]
        assert write["scope"] not in scopes
        scopes.add(write["scope"])
    assert scopes and build["push"] is True


def test_promtool_uses_one_pinned_image_for_both_rule_checks():
    ci = next(path for path in WORKFLOWS if path.name == "ci.yml")
    steps = yaml.safe_load(ci.read_text(encoding="utf-8"))["jobs"]["compose"]["steps"]
    step = next(step for step in steps if step.get("name") == "Prometheus alert rules")
    image = step.get("env", {}).get("PROMTOOL_IMAGE", "")
    assert re.fullmatch(r"prom/prometheus:v[\d.]+@sha256:[0-9a-f]{64}", image)
    for command in ("check rules", "test rules"):
        assert f'--entrypoint promtool "$PROMTOOL_IMAGE" {command} ' in step["run"]


def test_caddy_go_builder_is_pinned_by_digest():
    dockerfile = pathlib.Path(__file__).resolve().parents[1] / "infrastructure/reverse-proxy/caddy/Dockerfile"
    assert re.search(r"^FROM golang:[\w.-]+@sha256:[0-9a-f]{64} AS caddy_builder$",
                     dockerfile.read_text(encoding="utf-8"), re.MULTILINE)


def test_final_caddy_image_verification_is_required_and_retains_failure_evidence():
    workflows = {path.name: yaml.safe_load(path.read_text(encoding="utf-8")) for path in WORKFLOWS}
    assert "containers" in workflows["ci.yml"]["jobs"]["gate"]["needs"]
    for filename, job_name in (("ci.yml", "containers"), ("remnawave-live.yml", "caddy")):
        job = workflows[filename]["jobs"][job_name]
        steps = job["steps"]
        call = next(step for step in steps if step.get("run") == "bash scripts/ci/caddy-on-demand-live.sh")
        assert not call.get("if") and not call.get("continue-on-error")
        earlier = "\n".join(step.get("run", "") for step in steps[:steps.index(call)])
        assert 'echo "CADDY_CANDIDATE_IMAGE=$caddy_image" >> "$GITHUB_ENV"' in earlier
        assert '^sha256:[0-9a-f]{64}$' in earlier
        if job_name == "containers":
            assert "up --no-start --no-deps --no-build --pull never caddy" in earlier
            assert 'docker compose ps -a -q caddy' in earlier
            assert '[[ "$caddy_container" =~ ^[0-9a-f]{64}$ ]]' in earlier
        else:
            assert "docker build --iidfile" in earlier
        upload = next(step for step in steps if step.get("name") == "Retain final Caddy image evidence")
        assert upload["if"] == "always()"
        paths = {path.rstrip("/") for path in upload["with"]["path"].splitlines()}
        assert call["env"]["CADDY_EVIDENCE_DIR"] in paths
        assert not upload.get("continue-on-error")


def test_workflow_service_images_are_pinned():
    for path in WORKFLOWS:
        jobs = yaml.safe_load(path.read_text(encoding="utf-8"))["jobs"]
        for job in jobs.values():
            for service in job.get("services", {}).values():
                image = service["image"]
                assert re.search(r"@sha256:[0-9a-f]{64}$", image), (path.name, image)


def test_artifact_uploaders_share_one_immutable_revision():
    uses = {}
    for path in WORKFLOWS:
        workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
        for job in workflow["jobs"].values():
            for step in job.get("steps", []):
                action, _, revision = step.get("uses", "").partition("@")
                if action == "actions/upload-artifact":
                    uses.setdefault(revision, set()).add(path.name)
    assert len(uses) == 1, uses
    revision, workflows = next(iter(uses.items()))
    assert re.fullmatch(r"[0-9a-f]{40}", revision)
    assert {"ci.yml", "load-security.yml"} <= workflows


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda p: p.name)
def test_workflow_parses_with_triggers_and_jobs(path: pathlib.Path):
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict), path.name
    # PyYAML reads the bare key `on` as the boolean True.
    assert "on" in data or True in data, f"{path.name}: no triggers"
    jobs = data.get("jobs")
    assert isinstance(jobs, dict) and jobs, f"{path.name}: no jobs"
    for name, job in jobs.items():
        assert isinstance(job, dict), f"{path.name}: job {name}"
        assert "steps" in job or "uses" in job, f"{path.name}: job {name} has neither steps nor uses"


def test_ci_gate_waits_for_every_job():
    """«CI gate» is the one required check for main: a job that is not in its `needs` is not waited for.

    A new job in ci.yml must be added to `needs` of `gate` — this test fails until it is.
    """
    ci = pathlib.Path(__file__).resolve().parents[1] / ".github/workflows/ci.yml"
    jobs = yaml.safe_load(ci.read_text(encoding="utf-8"))["jobs"]
    gate = jobs["gate"]
    needs = gate["needs"] if isinstance(gate["needs"], list) else [gate["needs"]]
    others = set(jobs) - {"gate"}
    assert sorted(others - set(needs)) == [], "add these jobs to `needs` of the `gate` job in .github/workflows/ci.yml"
    assert sorted(set(needs) - others) == [], "`gate` needs jobs that do not exist"
    assert len(needs) == len(set(needs))
    assert gate.get("if") == "always()", "the gate must run even when a job above failed, to report it"


def test_ios_ui_restart_uses_the_classifier_and_still_requires_all_four_tests():
    ci = pathlib.Path(__file__).resolve().parents[1] / ".github/workflows/ci.yml"
    job = yaml.safe_load(ci.read_text(encoding="utf-8"))["jobs"]["ios-ui"]
    step = next(step for step in job["steps"] if step.get("name") == "XCUITest on a simulator")
    run = step["run"]
    assert not step.get("continue-on-error")
    classify = run.index('scripts/ci/xcuitest_retry.py" "$RUNNER_TEMP/xcuitest.log" "$result_bundle"')
    erase = run.index('xcrun simctl erase "$device"')
    retry = run.index('result_bundle="$RUNNER_TEMP/xcuitest-retry.xcresult"')
    verify = run.index("scripts/ci/verify_xcuitest_results.py")
    assert classify < erase < retry < verify
    assert run.count('xcrun simctl erase "$device"') == 1
    assert '-destination "id=$device" -parallel-testing-enabled NO' in run
    artifacts = next(step for step in job["steps"] if step.get("name") == "Retain XCUITest summary and logs")
    assert "xcuitest-*.xcresult.summary.json" in artifacts["with"]["path"]
    assert "--expected-tests 4" in run[verify:]


def test_every_action_is_pinned_to_a_commit():
    """A tag of an action can be moved to other code; a commit cannot (master prompt v6, «pin action versions»).

    Every `uses:` names the full commit SHA and keeps the version in a comment, which Dependabot updates together.
    """
    import re

    pinned = re.compile(r"^\s*(?:- )?uses:\s*[\w.-]+/[\w./-]+@[0-9a-f]{40} # v\d[\w.]*$")
    loose = [f"{path.name}: {line.strip()}" for path in WORKFLOWS for line in path.read_text(encoding="utf-8").splitlines()
             if re.match(r"^\s*(?:- )?uses:", line) and not re.match(r"^\s*(?:- )?uses:\s*\./", line) and not pinned.match(line)]
    assert loose == [], "pin these actions to a commit SHA with the version in a comment"


def test_security_scanners_block_the_merge():
    """Secret, dependency and container scanning and the SBOM are part of the required CI (master prompt v6, security)."""
    ci = (pathlib.Path(__file__).resolve().parents[1] / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    jobs = yaml.safe_load(ci)["jobs"]
    security = "\n".join(str(step.get("run", "")) for step in jobs["security"]["steps"])
    sbom = "\n".join(str(step.get("run", "")) for step in jobs["release-sbom"]["steps"])
    containers = "\n".join(str(step.get("run", "")) for step in jobs["containers"]["steps"])
    assert "fs --quiet --scanners vuln,secret --severity HIGH,CRITICAL --exit-code 1" in security
    assert "--format cyclonedx" in security and "android-sbom.py" in sbom
    assert "pip-audit" in security and "bandit" in security and "npm audit" in security
    assert "image --quiet --scanners vuln --severity HIGH,CRITICAL --ignore-unfixed --ignorefile /.trivyignore --exit-code 1" in containers
    # All images share a fresh scanner cache only within this job.
    scan, = [step["run"] for step in jobs["containers"]["steps"] if "aquasec/trivy@" in step.get("run", "")]
    assert scan.index('mktemp -d "$RUNNER_TEMP/trivy.') < scan.index("for image in")
    assert '-v "$scan_cache:/root/.cache/trivy"' in scan
    assert "--skip-db-update" not in scan
    # An empty exception list is valid; each remaining entry still needs an expiry.
    ignored = [line for line in (pathlib.Path(__file__).resolve().parents[1] / ".trivyignore").read_text().splitlines()
               if line.strip() and not line.startswith("#")]
    assert all(" exp:20" in line for line in ignored) and len(ignored) <= 3
    # The scanner itself is pinned: a moved tag must not change what is run.
    assert ci.count("aquasec/trivy@sha256:") == 3 and "aquasec/trivy:" not in ci
    load_workflow = next(path for path in WORKFLOWS if path.name == "load-security.yml")
    assert re.search(r"ghcr\.io/zaproxy/zaproxy:[\w.-]+@sha256:[0-9a-f]{64}\s", load_workflow.read_text())
    for job in ("security", "containers"):
        assert not any(step.get("continue-on-error") for step in jobs[job]["steps"]), job


@pytest.mark.parametrize(("workflow", "entrypoints"), [
    ("android-client.yml", ("client-ui-e2e.sh", "client-vpn-e2e.sh")),
    ("android-vpn-e2e.yml", ("vpn-e2e.sh",)),
])
def test_android_vpn_jobs_cover_their_runner_and_shared_fixture(workflow, entrypoints):
    from fnmatch import fnmatchcase

    path = next(p for p in WORKFLOWS if p.name == workflow)
    triggers = yaml.load(path.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)["on"]
    for event in ("pull_request", "push"):
        patterns = triggers[event]["paths"]
        for script in (*entrypoints, "vpn-e2e-fixture.sh"):
            source = f"scripts/mobile/{script}"
            assert any(fnmatchcase(source, pattern) for pattern in patterns), (event, source)
            assert (path.parents[2] / source).is_file()


def test_autonomous_audit_checks_its_own_outputs_and_retains_failures():
    path = next(p for p in WORKFLOWS if p.name == "autonomous-audit.yml")
    workflow = yaml.load(path.read_text(), Loader=yaml.BaseLoader)
    assert workflow["on"]["push"]["branches"] == ["main"]
    assert workflow["on"]["schedule"] and "workflow_dispatch" in workflow["on"]
    steps = workflow["jobs"]["audit"]["steps"]
    commands = [step.get("run") for step in steps]
    run = commands.index("python scripts/audit/run_full_audit.py")
    verify = commands.index("python scripts/audit/run_full_audit.py --verify-results")
    upload, = [s for s in steps if s.get("uses", "").startswith("actions/upload-artifact@")]
    assert run < verify < steps.index(upload)
    assert all("continue-on-error" not in steps[i] and "if" not in steps[i] for i in [run, verify])
    assert upload["if"] == "always()"
    assert upload["with"]["path"] == "artifacts/audit/"
    assert upload["with"]["if-no-files-found"] == "error"


def test_client_combined_build_preserves_heap_argument_and_all_packages():
    import shlex

    path = next(p for p in WORKFLOWS if p.name == "android-client.yml")
    steps = yaml.load(path.read_text(), Loader=yaml.BaseLoader)["jobs"]["client"]["steps"]
    build, = [s["run"] for s in steps if ":app:assembleDebugAndroidTest" in s.get("run", "")]
    line, = [line for line in build.replace("\\\n", "").splitlines() if "gradle-warm.sh --exec" in line]
    args = shlex.split(line)
    assert args[:5] == ["bash", "scripts/ci/gradle-warm.sh", "--exec", "apps/vpn-client/android", "--"]
    assert "-Dorg.gradle.jvmargs=-Xmx4g -Dfile.encoding=UTF-8" in args[5:]
    assert "--max-workers=2" in args[5:]
    assert {":app:testDebugUnitTest", ":app:assembleDebug", ":app:assembleRelease",
            ":app:bundleRelease", ":app:assembleDebugAndroidTest"} <= set(args[5:])
    assert "build-xray-aar.sh --verify-apk" in build
    assert 'apk/release/*.apk "$bundle"' in build
    assert 'sha256sum app-release.aab > app-release.aab.sha256' in build
    bundle, = [s for s in steps if s.get("with", {}).get("name") == "android-client-unsigned-bundle"]
    assert bundle["with"]["if-no-files-found"] == "error"
    assert bundle["with"]["path"].endswith("/bundle/release/app-release.aab*")
    assert steps.index(bundle) > next(i for i, step in enumerate(steps) if step.get("run") == build)

@pytest.mark.parametrize("shallow", [True, False])
@pytest.mark.parametrize("stale", [True, False])
def test_pr_release_cadence_checks_the_fetched_merge_identity(tmp_path, monkeypatch, shallow, stale):
    import os
    import subprocess

    workflow = next(path for path in WORKFLOWS if path.name == "ci.yml")
    jobs = yaml.safe_load(workflow.read_text(encoding="utf-8"))["jobs"]
    step, = [s for s in jobs["backend"]["steps"] if s.get("name") == "Require a new distribution at five new PASS"]
    origin, checkout, bin_path = (tmp_path / name for name in ("origin", "checkout", "bin"))

    def git(cwd, *args):
        return subprocess.check_output(["git", *args], cwd=cwd, text=True).strip()

    git(tmp_path, "init", "-q", str(origin))
    git(origin, "-c", "user.name=CI", "-c", "user.email=ci@example.com", "commit", "-qm", "Published", "--allow-empty")
    git(origin, "tag", "v29.6.0")
    depth = ["--depth=1"] if shallow else []
    git(tmp_path, "clone", "-q", *depth, origin.as_uri(), str(checkout))
    checked_out = git(checkout, "rev-parse", "HEAD")
    if stale:
        git(origin, "-c", "user.name=CI", "-c", "user.email=ci@example.com", "commit", "-qm", "Fresh merge", "--allow-empty")
    ref = "refs/pull/668/merge"
    git(origin, "update-ref", ref, "HEAD")
    bin_path.mkdir()
    for name, output in {"gh": "v29.6.0", "python": "cadence invoked"}.items():
        executable = bin_path / name
        executable.write_text(f"#!/bin/sh\nprintf '%s\\n' '{output}'\n", encoding="utf-8")
        executable.chmod(0o755)
    monkeypatch.setenv("PATH", str(bin_path) + os.pathsep + os.environ["PATH"])
    monkeypatch.setenv("GITHUB_REF", ref)
    monkeypatch.setenv("GITHUB_REPOSITORY", "booarkz-cpu/shop-by-boo")

    result = subprocess.run(["bash", "-c", step["run"]], cwd=checkout, text=True, capture_output=True)
    assert git(checkout, "rev-parse", "HEAD") == checked_out
    assert result.returncode == int(stale), result.stderr
    if stale:
        assert "Stale PR merge checkout " + checked_out in result.stdout
        assert git(origin, "rev-parse", ref) in result.stdout
        assert "cadence invoked" not in result.stdout
    else:
        assert "cadence invoked" in result.stdout


def test_android_engine_builds_and_sbom_share_one_pinned_go_toolchain():
    jobs = {
        "android-client.yml": "client", "android-vpn-e2e.yml": "vpn", "ci.yml": "android-engine",
        "mobile-release.yml": "android", "build-mobile.yml": "android", "mobile-screenshots.yml": "client",
    }
    versions = set()
    for name, job in jobs.items():
        path = next(p for p in WORKFLOWS if p.name == name)
        workflow = yaml.load(path.read_text(), Loader=yaml.BaseLoader)
        steps = workflow["jobs"][job]["steps"]
        setup, = [s for s in steps if s.get("uses", "").startswith("actions/setup-go@")]
        versions.add(setup["with"]["go-version"])
        key, = [s for s in steps if s.get("id") == "xray_toolchain"]
        cache, = [s for s in steps if s.get("id") == "xray"]
        assert steps.index(setup) < steps.index(key) < steps.index(cache)
        assert "build-xray-aar.sh --toolchain-key" in key["run"]
        assert "steps.xray_toolchain.outputs.key" in cache["with"]["key"]
        if name in {"build-mobile.yml", "mobile-release.yml"}:
            verify, = [line for s in steps for line in s.get("run", "").splitlines() if "--verify-apk" in line]
            assert "corgi_lusi_android_user_*.apk" in verify and "corgi_lusi_android_user_*.aab" in verify
        if name == "ci.yml":
            sbom_steps = workflow["jobs"]["release-sbom"]["steps"]
            versions.update(s["with"]["go-version"] for s in sbom_steps if s.get("uses", "").startswith("actions/setup-go@"))
    assert len(versions) == 1 and re.fullmatch(r"\d+\.\d+\.\d+", versions.pop())


@pytest.mark.parametrize(("scenario", "expected_calls", "expected_code"), [
    ("ok", 1, 0), ("archive", 2, 0), ("seekable-archive", 2, 0), ("seekable-archive-persistent", 3, 7),
    ("timeout", 3, 7), ("license", 1, 7), ("incomplete", 3, 1),
])
def test_android_ui_prepares_only_the_selected_image(tmp_path, monkeypatch, scenario, expected_calls, expected_code):
    import os
    import subprocess

    workflow = next(path for path in WORKFLOWS if path.name == "ci.yml")
    steps = yaml.load(workflow.read_text(), Loader=yaml.BaseLoader)["jobs"]["android-ui"]["steps"]
    prepare, = [s for s in steps if s.get("name") == "Prepare Android emulator image"]
    runner, = [s for s in steps if s.get("uses", "").startswith("reactivecircus/android-emulator-runner@")]
    assert steps.index(prepare) < steps.index(runner)
    assert not prepare.get("continue-on-error") and not runner.get("continue-on-error")
    options = runner["with"]
    image = f"system-images;android-{options['api-level']};{options['target']};{options['arch']}"
    monkeypatch.setenv("ANDROID_HOME", str(tmp_path))
    monkeypatch.setenv("SCENARIO", scenario)
    monkeypatch.setenv("PATH", str(tmp_path) + os.pathsep + os.environ["PATH"])
    sdk = tmp_path / "sdkmanager"
    sdk.write_text(r"""#!/bin/bash
set -eu
[[ "$1" == --install && "$3" == --channel=0 && $# == 3 ]]
echo "$2" >> calls
case "$SCENARIO" in
  license) echo "License not accepted" >&2; exit 7 ;;
  timeout) echo "java.net.SocketTimeoutException: Read timed out" >&2; exit 7 ;;
  archive) if [[ $(wc -l < calls) == 1 ]]; then echo "Error on ZipFile unknown archive" >&2; exit 7; fi ;;
  seekable-archive|seekable-archive-persistent)
    if [[ "$SCENARIO" == seekable-archive-persistent || $(wc -l < calls) == 1 ]]; then
      echo "Warning: An error occurred while preparing SDK package Google APIs Intel x86_64 Atom System Image: Error reading Zip content from a SeekableByteChannel." >&2
      exit 7
    fi ;;
  incomplete) exit 0 ;;
esac
dir="$ANDROID_HOME/${2//;/\/}"
mkdir -p "$dir"
echo metadata > "$dir/package.xml"
echo contents > "$dir/system.img"
""")
    sdk.chmod(0o755)
    sleep = tmp_path / "sleep"
    sleep.write_text('#!/bin/sh\necho "$1" >> delays\n')
    sleep.chmod(0o755)
    result = subprocess.run(["bash", "-eo", "pipefail", "-c", prepare["run"]], cwd=tmp_path,
                            text=True, capture_output=True, timeout=5)
    assert result.returncode == expected_code, result.stderr
    assert (tmp_path / "calls").read_text().splitlines() == [image] * expected_calls
    delays = tmp_path / "delays"
    assert (delays.read_text().splitlines() if delays.exists() else []) == ["2", "4"][:expected_calls - 1]


@pytest.mark.parametrize("reports, missing", [
    ({"vpn-shop": "<testsuite/>", "lucy-admin": "<testsuite/>"}, None),
    ({"vpn-shop": "<testsuite/>"}, "lucy-admin"),
    ({"vpn-shop": "", "lucy-admin": "<testsuite/>"}, "vpn-shop"),
])
def test_android_ui_reports_are_required_after_success_and_retained_after_failure(tmp_path, reports, missing):
    import subprocess

    ci = next(path for path in WORKFLOWS if path.name == "ci.yml")
    steps = yaml.safe_load(ci.read_text(encoding="utf-8"))["jobs"]["android-ui"]["steps"]
    emulator, require, upload = steps[-3:]
    assert emulator["name"] == "Run UI tests on an emulator"
    assert require["name"] == "Check both Android UI reports"
    assert "if" not in require
    assert upload["if"] == "${{ !cancelled() }}"
    assert upload["with"]["name"] == "android-ui-results-${{ github.run_id }}-${{ github.run_attempt }}"
    assert set(upload["with"]["path"].splitlines()) == {
        f"apps/{app}/android/app/build/outputs/androidTest-results/connected/**/TEST-*.xml"
        for app in ("vpn-shop", "lucy-admin")
    }

    for app, content in reports.items():
        path = tmp_path / f"apps/{app}/android/app/build/outputs/androidTest-results/connected/debug/TEST-demo.xml"
        path.parent.mkdir(parents=True)
        path.write_text(content, encoding="utf-8")
    result = subprocess.run(["bash", "-eo", "pipefail", "-c", require["run"]],
                            cwd=tmp_path, text=True, capture_output=True, timeout=5)
    if missing:
        assert result.returncode == 1
        assert f"No nonempty test report for {missing}" in result.stdout
    else:
        assert result.returncode == 0, result.stderr
