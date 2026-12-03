#!/usr/bin/env python3
"""Save JUnit test identities and Java stack frames after a failed instrumentation command."""
import argparse
import re
import xml.etree.ElementTree as ET
from pathlib import Path


IDENTIFIER = re.compile(r'[A-Za-z_$][\w.$-]*', re.ASCII)
EXCEPTION = re.compile(r'((?:Caused by: |Suppressed: )?(?:[\w$]+\.)*[\w$]*(?:Exception|Error|Throwable))(?::.*)?', re.ASCII)
FRAME = re.compile(r'at [\w.$<>-]+\((?:[\w$.-]+(?::\d+)?|Native Method|Unknown Source)\)', re.ASCII)


def stack_trace(failure):
    # Messages, standard output and properties can contain account or device data.
    lines = []
    for line in (failure.text or failure.get('message', '')).splitlines():
        line = line.strip()
        exception = EXCEPTION.fullmatch(line)
        if exception:
            lines.append(exception[1])
        elif FRAME.fullmatch(line):
            lines.append(line)
        elif line.startswith('Test run failed to complete. Instrumentation run failed due to Process crashed.'):
            lines.append('Instrumentation process crashed.')
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('product', choices=['vpn-shop', 'lucy-admin'])
    parser.add_argument('results', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    suite = ET.Element('testsuite', name=args.product)
    incomplete = 0
    for path in sorted(args.results.rglob('TEST-*.xml')):
        try:
            tests = ET.parse(path)
        except (OSError, ET.ParseError, LookupError, ValueError):
            # Expat can reject the declared encoding before it parses any elements.
            incomplete += 1
            continue
        for case in tests.iter('testcase'):
            failures = [entry for entry in case if entry.tag in {'failure', 'error'}]
            if not failures:
                continue
            identifiers = {key: value for key in ('classname', 'name')
                           if (value := case.get(key)) and IDENTIFIER.fullmatch(value)}
            identifiers.setdefault('name', 'unidentified')
            output_case = ET.SubElement(suite, 'testcase', identifiers)
            identity = '.'.join(identifiers.values())
            print(f'{args.product}: {identity}')
            for failure in failures:
                entry = ET.SubElement(output_case, failure.tag)
                kind = failure.get('type', '')
                if EXCEPTION.fullmatch(kind) and IDENTIFIER.fullmatch(kind):
                    entry.set('type', kind)
                entry.text = stack_trace(failure)
    messages = []
    if incomplete:
        messages.append(f'Unreadable or incomplete JUnit XML files: {incomplete}.')
    if not len(suite):
        messages.append('Instrumentation command failed without a readable JUnit failure.')
    if messages:
        message = '\n'.join(messages)
        ET.SubElement(suite, 'system-err').text = message
        print(f'{args.product}: {message}')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(suite)
    ET.ElementTree(suite).write(args.output, encoding='utf-8', xml_declaration=True)


if __name__ == '__main__':
    main()
