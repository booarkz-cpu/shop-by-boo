"""Migration readiness unit regressions; real PostgreSQL moves run in container CI.

The Docker CLI double models the official image's socket-only initializer, then
the final TCP server. It does not simulate a successful dump or restore.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS = [
    ("upgrade-postgres.sh", 16, 18, "PG_UPGRADE_SPEC"),
    ("upgrade-postgres19.sh", 18, 19, "PG19_UPGRADE_SPEC"),
]

DOCKER_DOUBLE = r'''
import json
import os
import sys
from pathlib import Path

args = sys.argv[1:]
log = Path(os.environ["READINESS_DOCKER_LOG"])
with log.open("a") as output:
    output.write(json.dumps(args) + "\n")
state_file = Path(os.environ["READINESS_DOCKER_STATE"])
state = json.loads(state_file.read_text()) if state_file.exists() else {"probes": 0, "ready": False}

if args == ["compose", "config", "--format", "json"]:
    print(json.dumps({"name": "shop", "services": {"db": {"environment": {"POSTGRES_PASSWORD": "readiness-test"}}}}))
elif args == ["compose", "config", "--services"]:
    print("db")
elif args[:2] == ["volume", "inspect"]:
    sys.exit(0 if args[2] == "shop_old" else 1)
elif args[:4] == ["run", "--rm", "--entrypoint", "cat"]:
    print(os.environ["READINESS_SOURCE_MAJOR"])
elif args[:4] == ["run", "--rm", "--entrypoint", "du"]:
    print("1024 /old")
elif args[:3] == ["run", "-d", "--name"]:
    print(args[3])
elif args[:1] == ["exec"] and args[2] == "pg_isready":
    # The initializer accepts Unix socket connections but never opens TCP.
    if "-h" not in args:
        sys.exit(0)
    if args[args.index("-h") + 1] != "127.0.0.1":
        sys.exit(1)
    state["probes"] += 1
    state["ready"] = state["probes"] >= 2 and os.environ["READINESS_NEVER_READY"] != "1"
    state_file.write_text(json.dumps(state))
    sys.exit(0 if state["ready"] else 1)
elif args[:1] == ["exec"] and args[2:4] == ["df", "-Pk"]:
    print("Filesystem 1024-blocks Used Available Capacity Mounted")
    print("/dev/test 100000 1 99999 1% /var/lib/postgresql")
elif args[:1] == ["exec"] and args[2] == "psql":
    if not state["ready"]:
        print("FATAL: the database system is shutting down", file=sys.stderr)
        sys.exit(2)
    # Stop at the existing-data guard, before any dump or restore is needed.
    print("1")
elif args[:2] == ["logs", "--tail=50"]:
    print("PostgreSQL is still running its socket-only initializer")
elif args == ["compose", "down", "--remove-orphans"] or args[:2] == ["rm", "-f"]:
    pass
else:
    print("Unexpected Docker CLI request: " + repr(args), file=sys.stderr)
    sys.exit(99)
'''


def run_migration(tmp_path, migration, never_ready=False):
    script, source, _, spec = migration
    bindir = tmp_path / "bin"
    bindir.mkdir()
    docker = bindir / "docker"
    docker.write_text(f"#!{sys.executable}\n" + DOCKER_DOUBLE)
    docker.chmod(0o755)
    sleep = bindir / "sleep"
    sleep.write_text("#!/bin/sh\nexit 0\n")
    sleep.chmod(0o755)
    (tmp_path / "docker-compose.yml").write_text((ROOT / "docker-compose.yml").read_text())
    log = tmp_path / "docker.jsonl"
    result = subprocess.run(
        ["bash", str(ROOT / "scripts" / script)],
        env={
            **os.environ,
            "APP_DIR": str(tmp_path),
            "ROLLBACK_DIR": str(tmp_path / "rollback"),
            "PATH": f"{bindir}:{os.environ['PATH']}",
            "READINESS_DOCKER_LOG": str(log),
            "READINESS_DOCKER_STATE": str(tmp_path / "state.json"),
            "READINESS_SOURCE_MAJOR": str(source),
            "READINESS_NEVER_READY": "1" if never_ready else "0",
            "PG_UPGRADE_FORCE": "0",
            "PG19_ROLLBACK": "0",
            "PG19_MIN_FREE_BYTES": "0",
            spec: "db:old:new:vpnshop:vpnshop",
        },
        capture_output=True,
        text=True,
        timeout=15,
    )
    commands = [json.loads(line) for line in log.read_text().splitlines()]
    return result, commands


@pytest.mark.parametrize("migration", MIGRATIONS, ids=["postgres18", "postgres19"])
def test_migration_waits_past_socket_only_initialization(tmp_path, migration):
    result, commands = run_migration(tmp_path, migration)
    target = migration[2]
    assert result.returncode == 1, (result.stdout, result.stderr)
    assert f"PostgreSQL {target} already contains 1" in result.stderr, result.stderr
    assert "the database system is shutting down" not in result.stderr
    assert any("psql" in command for command in commands)
    assert not any("pg_dump" in command or "pg_restore" in command for command in commands)


@pytest.mark.parametrize("migration", MIGRATIONS, ids=["postgres18", "postgres19"])
def test_migration_fails_closed_when_only_the_initializer_starts(tmp_path, migration):
    result, commands = run_migration(tmp_path, migration, never_ready=True)
    target = migration[2]
    assert result.returncode == 1, (result.stdout, result.stderr)
    assert f"PostgreSQL {target} did not start" in result.stderr, result.stderr
    assert "still running its socket-only initializer" in result.stderr
    probes = [command for command in commands if "pg_isready" in command]
    assert 1 < len(probes) <= 61
    assert not any("psql" in command or "pg_dump" in command or "pg_restore" in command for command in commands)
    assert any(command[:2] == ["rm", "-f"] for command in commands)
