"""Exercise the deploy workflow's actual selection step without production credentials."""
import json
import subprocess
from pathlib import Path

import pytest
import yaml


WORKFLOW = Path(__file__).resolve().parents[1] / ".github/workflows/deploy.yml"
SHA = "a" * 40
TAG = "v29.2.0"
RUN = """
const fs = require('node:fs');
const {source, scenario} = JSON.parse(fs.readFileSync(0, 'utf8'));
const outputs = {};
const archive = 'remnawave_vpn_shop_v29_2_0_full_release.zip';
const release = {tag_name: 'v29.2.0', id: 20, draft: false, prerelease: false,
  assets: [archive, archive + '.sha256'].map(name => ({name, state: 'uploaded'})), ...scenario.release};
const github = {rest: {repos: {
  getLatestRelease: async () => {
    if (scenario.manual) throw Error('Manual deployment must use the requested tag');
    return {data: release};
  },
  getReleaseByTag: async ({tag}) => {
    if (tag !== release.tag_name) throw Error('Unexpected tag');
    return {data: release};
  }
}, git: {getRef: async ({ref}) => {
  if (ref !== 'tags/' + release.tag_name) throw Error('Unexpected tag ref');
  return {data: {object: {type: 'commit', sha: scenario.tagSha}}};
}}}};
const core = {setOutput: (key, value) => {outputs[key] = value}, notice: () => {}};
const AsyncFunction = Object.getPrototypeOf(async function() {}).constructor;
new AsyncFunction('github', 'core', 'context', 'process', source)(github, core,
  {repo: {owner: 'test', repo: 'repo'}}, {env: scenario.env})
  .then(() => console.log(JSON.stringify({outputs})), error => console.log(JSON.stringify({error: error.message})));
"""


def run(*, manual=False, tag_sha=SHA, receipt_sha=SHA, receipt_id="20", **release):
    workflow = yaml.safe_load(WORKFLOW.read_text())
    step = next(step for step in workflow["jobs"]["deploy"]["steps"] if step.get("id") == "release")
    scenario = {"manual": manual, "tagSha": tag_sha, "release": release,
                "env": {"MANUAL_DEPLOY": str(manual).lower(), "RELEASE_TAG": TAG,
                        "PROMOTION_RELEASE_ID": "" if manual else receipt_id,
                        "PROMOTION_RELEASE_SHA": "" if manual else receipt_sha}}
    data = json.dumps({"scenario": scenario, "source": step["with"]["script"]})
    result = subprocess.run(["node", "-e", RUN], input=data, capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def test_deploy_has_explicit_manual_and_reusable_entry_points():
    workflow = yaml.safe_load(WORKFLOW.read_text())
    triggers = workflow[True]  # YAML 1.1 reads the unquoted "on" key as true.
    assert set(triggers) == {"workflow_dispatch", "workflow_call"}
    assert set(triggers["workflow_dispatch"]["inputs"]) == {"release_tag"}
    required = triggers["workflow_call"]["inputs"]
    assert set(required) == {"release_tag", "promotion_release_id", "promotion_release_sha"}
    assert all(spec["required"] and spec["type"] == "string" for spec in required.values())
    assert workflow["jobs"]["deploy"]["environment"] == "production"


def test_deploy_accepts_verified_current_promotion_and_explicit_manual_rollback():
    assert run()["outputs"]["tag"] == TAG
    assert run(manual=True)["outputs"]["tag"] == TAG


def test_historical_promotion_does_not_deploy_the_newer_latest():
    assert run(tag_name="v29.3.0", id=21)["outputs"] == {"skip": "true"}


@pytest.mark.parametrize("change", [
    {"receipt_id": ""}, {"receipt_sha": ""}, {"id": 21},
    {"tag_sha": "b" * 40}, {"draft": True}, {"prerelease": True}, {"assets": []},
])
def test_unverified_promotion_stops_before_deployment(change):
    assert "error" in run(**change)


def test_both_mobile_uploaders_trigger_promotion_and_only_a_change_triggers_deployment():
    workflow = yaml.load(WORKFLOW.with_name("promote-distribution.yml").read_text(), Loader=yaml.BaseLoader)
    assert set(workflow["on"]["workflow_run"]["workflows"]) == {"Mobile packages", "Build mobile apps for a release"}
    assert workflow["on"]["workflow_run"]["branches"] == ["main"]
    promote = workflow["jobs"]["promote"]
    assert promote["concurrency"]["cancel-in-progress"] == "false"
    assert promote["outputs"]["promoted"] == "${{ steps.publish.outputs.promoted }}"
    deploy = workflow["jobs"]["deploy"]
    assert deploy["needs"] == "promote"
    assert deploy["uses"] == "./.github/workflows/deploy.yml"
    assert "needs.promote.outputs.promoted == 'true'" in deploy["if"]
    assert "vars.AUTO_DEPLOY == 'true'" in deploy["if"]
    assert "needs.promote.outputs.production_ready == 'true'" in deploy["if"]
    assert promote["outputs"]["production_ready"] == "${{ steps.publish.outputs.production_ready }}"
    assert deploy["with"] == {
        "release_tag": "${{ needs.promote.outputs.tag }}",
        "promotion_release_id": "${{ needs.promote.outputs.release_id }}",
        "promotion_release_sha": "${{ needs.promote.outputs.release_sha }}",
    }


def test_installed_feed_and_promotion_queue_for_the_same_latest_release():
    def workflow(name):
        return yaml.load(WORKFLOW.with_name(name).read_text(), Loader=yaml.BaseLoader)

    mobile = workflow("mobile-channel.yml")
    promotion = workflow("promote-distribution.yml")
    feed = mobile["jobs"]["installed-feed"]
    writers = [
        (feed, "await advanceInstalledFeed("),
        (promotion["jobs"]["promote"], "await promote("),
    ]
    lock = promotion["jobs"]["promote"]["concurrency"]
    assert lock["group"] and "${{" not in lock["group"]
    for job, call in writers:
        assert any(call in step.get("with", {}).get("script", "") for step in job["steps"])
        assert job["concurrency"] == lock
        assert job["concurrency"]["queue"] == "max"
        assert job["concurrency"]["cancel-in-progress"] == "false"
    # The mobile workflow holds its own lock while its installed-feed job waits.
    assert mobile["concurrency"]["group"] != lock["group"]
    assert mobile["concurrency"]["queue"] == "max"
