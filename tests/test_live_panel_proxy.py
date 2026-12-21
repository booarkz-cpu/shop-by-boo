"""Regression checks for the loopback transport in the panel live contracts."""

from subprocess import CompletedProcess

import pytest
import yaml

from app import rw_plan
from live import panel_proxy_fixture


PANEL = "panel.corgi-ci.example.com"
AUTH = "auth.corgi-ci.example.com"


def test_rebinding_tinyauth_leaves_the_wizards_hosts_and_routes_intact():
    source = {
        "Caddyfile": rw_plan.caddyfile({PANEL: 3000, AUTH: rw_plan.TINYAUTH_PORT}, "internal", None,
                                     guard={PANEL: rw_plan.TINYAUTH_PORT}),
        "docker-compose.yml": rw_plan.caddy_compose(tinyauth=True),
        ".env": f"TINYAUTH_APPURL=https://{AUTH}\n",
    }
    adapted = panel_proxy_fixture.fixture_files(source, http_port=38201, https_port=38202,
                                                panel_port=38203, tinyauth_port=38204)
    options, sites = adapted["Caddyfile"].split("\n\n", 1)
    assert "\tadmin off\n" in options
    assert "\tdefault_bind 127.0.0.1\n" in options
    assert "\thttp_port 38201\n" in options and "\thttps_port 38202\n" in options
    assert sites == (source["Caddyfile"].replace("127.0.0.1:3000", "127.0.0.1:38203")
                     .replace(f"127.0.0.1:{rw_plan.TINYAUTH_PORT}", "127.0.0.1:38204"))
    services = yaml.safe_load(adapted["docker-compose.yml"])["services"]
    original = yaml.safe_load(source["docker-compose.yml"])["services"]
    assert services["caddy"]["network_mode"] == original["caddy"]["network_mode"] == "host"
    assert services["tinyauth"]["ports"] == ["127.0.0.1:38204:3000"]
    for service, config in services.items():
        assert config["image"] == original[service]["image"]
        assert "container_name" not in config and "restart" not in config
    assert adapted[".env"] == source[".env"]


def test_curl_keeps_the_public_url_and_moves_the_tcp_connection(monkeypatch):
    commands = []
    replies = iter(["PANEL GET /api/users\n200 ", "\n302 https://auth.corgi-ci.example.com/login", "\n000 "])

    def run(command, **_):
        commands.append(command)
        return CompletedProcess(command, 0, stdout=next(replies))

    monkeypatch.setattr(panel_proxy_fixture.subprocess, "run", run)
    url = f"https://{PANEL}/api/users"
    assert panel_proxy_fixture.curl(38202, "test-ca.crt", url) == ("200", "", "PANEL GET /api/users")
    assert panel_proxy_fixture.curl(38202, "test-ca.crt", url) == ("302", f"https://{AUTH}/login", "")
    assert panel_proxy_fixture.curl(38202, "test-ca.crt", url) == ("000", "", "")
    for command in commands:
        assert command[command.index("--connect-to") + 1] == f"{PANEL}:443:127.0.0.1:38202"
        assert command[command.index("--noproxy") + 1] == "*"
        assert command[command.index("--cacert") + 1] == "test-ca.crt"
        assert "-k" not in command and "--insecure" not in command
        assert command[-1] == url


@pytest.mark.parametrize("started", [True, False])
def test_compose_uses_the_same_private_project_for_start_and_cleanup(tmp_path, monkeypatch, started):
    commands = []
    ca_pem = "-----BEGIN CERTIFICATE-----\ntest public certificate\n-----END CERTIFICATE-----\n"

    def run(command, **kwargs):
        commands.append(command)
        assert kwargs["cwd"] == tmp_path
        if command[4] == "up" and not started:
            return CompletedProcess(command, 1, stdout="", stderr="Could not start fixture")
        return CompletedProcess(command, 0, stdout=ca_pem if command[4] == "exec" else "", stderr="")

    monkeypatch.setattr(panel_proxy_fixture.subprocess, "run", run)
    files = {"Caddyfile": rw_plan.caddyfile({PANEL: 3000}, "internal", None), "docker-compose.yml": rw_plan.caddy_compose()}
    if started:
        with panel_proxy_fixture.running_proxy(tmp_path, files, 38203) as (tls_port, root_ca):
            assert tls_port not in {80, 443, 38203}
            assert f"https_port {tls_port}" in (tmp_path / "Caddyfile").read_text()
            assert root_ca.read_text() == ca_pem
        assert commands[1][4:] == ["exec", "-T", "caddy", "cat", panel_proxy_fixture.CADDY_ROOT_CERT]
    else:
        with pytest.raises(AssertionError, match="Could not start fixture"):
            with panel_proxy_fixture.running_proxy(tmp_path, files, 38203):
                pytest.fail("The fixture must stop when Compose fails to start")
    project_name = commands[0][3]
    assert project_name.startswith("panel-live-")
    assert all(c[:4] == ["docker", "compose", "--project-name", project_name] for c in commands)
    assert [c[4] for c in commands] == (["up", "exec", "logs", "down"] if started else ["up", "logs", "down"])
    assert commands[-1][4:] == ["down", "-v"]
