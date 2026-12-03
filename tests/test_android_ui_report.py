"""Collect actionable diagnostics without publishing arbitrary emulator output."""
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/ci/android_ui_report.py'


def run_report(root, product, contents):
    inputs = root / 'results/device'
    inputs.mkdir(parents=True)
    (inputs / 'TEST-emulator.xml').write_text(contents)
    path = root / 'artifacts' / f'{product}.xml'
    output = subprocess.run([sys.executable, SCRIPT, product, inputs.parent, path],
                            check=True, capture_output=True, text=True).stdout
    return output, path.read_text()


def test_retain_class_method_and_stack_without_device_logs_or_assertion_values(tmp_path):
    out, report = run_report(tmp_path, 'vpn-shop', '''<testsuites><testsuite>
      <properties><property name="device" value="private-device"/></properties>
      <testcase classname="shop.remnawave.user.AppScreensTest" name="tabBarOpensPremiumWithPlans">
        <failure>java.lang.ArrayIndexOutOfBoundsException: private-value
    at androidx.compose.runtime.SlotWriter.removeSlots(SlotTable.kt:3162)
Caused by: java.lang.IllegalStateException: private-value
    at shop.remnawave.user.AppScreensTest.tabBarOpensPremiumWithPlans(AppScreensTest.kt:119)
private-value</failure><system-out>private-device</system-out>
      </testcase><testcase classname="unused" name="passing"/>
    </testsuite></testsuites>''')
    suite = ET.fromstring(report)
    case, = suite.findall('testcase')
    assert (suite.get('name'), case.get('classname'), case.get('name')) == (
        'vpn-shop', 'shop.remnawave.user.AppScreensTest', 'tabBarOpensPremiumWithPlans')
    assert 'vpn-shop' in out and 'AppScreensTest.tabBarOpensPremiumWithPlans' in out
    failure = case.find('failure').text
    assert 'java.lang.ArrayIndexOutOfBoundsException' in failure
    assert 'removeSlots(SlotTable.kt:3162)' in failure
    assert 'Caused by: java.lang.IllegalStateException' in failure
    assert 'AppScreensTest.kt:119' in failure
    assert 'private-' not in out + report and 'passing' not in report


def test_an_incomplete_xml_does_not_imply_a_specific_test_failed(tmp_path):
    out, report = run_report(tmp_path, 'lucy-admin', '<testsuite><testcase>')
    assert 'lucy-admin' in out and ET.fromstring(report).find('testcase') is None
    assert 'incomplete' in out


def test_retain_valid_failure_and_partial_result_when_sibling_reports_are_unreadable(tmp_path):
    results = tmp_path / 'results'
    results.mkdir()
    for name, content in {
        'truncated': '<testsuite><testcase>',
        'unknown': '<?xml version="1.0" encoding="unavailable"?><testsuite/>',
        'multibyte': '<?xml version="1.0" encoding="shift_jis"?><testsuite/>',
    }.items():
        (results / f'TEST-{name}.xml').write_text(content)
    out, report = run_report(tmp_path, 'vpn-shop', '''<testsuite><testcase name="openPlans">
        <error type="java.lang.AssertionError">private-value</error></testcase></testsuite>''')
    suite = ET.fromstring(report)
    case, = suite.findall('testcase')
    assert case.get('name') == 'openPlans' and case.find('error').get('type') == 'java.lang.AssertionError'
    assert suite.findtext('system-err') == 'Unreadable or incomplete JUnit XML files: 3.'
    assert 'private-value' not in out + report


def test_missing_results_directory_still_produces_a_downloadable_report(tmp_path):
    artifact = tmp_path / 'artifacts/lucy-admin.xml'
    subprocess.run([sys.executable, SCRIPT, 'lucy-admin', tmp_path / 'missing', artifact], check=True)
    suite = ET.parse(artifact).getroot()
    assert suite.find('testcase') is None
    assert suite.findtext('system-err') == 'Instrumentation command failed without a readable JUnit failure.'


def test_report_an_instrumentation_crash_without_inventing_a_test_name(tmp_path):
    _, report = run_report(tmp_path, 'lucy-admin', '''<testsuite><testcase>
        <failure>Test run failed to complete. Instrumentation run failed due to Process crashed.</failure>
        </testcase></testsuite>''')
    case = ET.fromstring(report).find('testcase')
    assert case.get('name') == 'unidentified' and case.get('classname') is None
    assert case.find('failure').text == 'Instrumentation process crashed.'
