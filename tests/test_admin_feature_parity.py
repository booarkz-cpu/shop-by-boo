"""The parity document inventories concrete contracts and keeps uncertain clients visible."""
import ast
import re

from scripts.audit import admin_feature_parity as parity


def test_matrix_reconciles_each_openapi_operation_and_sources():
    document = (parity.ROOT / parity.DOC).read_text()
    assert parity.render() == document
    # Read the API table independently of the generator's row matcher.
    catalogue = (parity.ROOT / parity.CATALOGUE).read_text().splitlines()
    operations = set()
    for line in catalogue:
        cells = [cell.strip().strip("`") for cell in line.split("|")]
        if len(cells) > 3 and cells[2].startswith("/api/admin/"):
            operations.add(f"{cells[1]} {cells[2]}")
    found = re.findall(r"^\| [^|]+ \| `([^|\n]+ /api/admin/[^|\n]+)` \|", document.split("## Серверные карточки")[0], re.M)
    assert operations and set(found) == operations
    assert len(found) == len(operations)
    for url in set(re.findall(r"\]\((\.\./[^)]+)\)", document)):
        assert (parity.ROOT / parity.DOC.parent / url).is_file(), url


def test_matrix_distinguishes_ticket_redeem_issue_and_native_card():
    document = (parity.ROOT / parity.DOC).read_text().splitlines()

    def operation(method_and_path):
        return next(line.split("|")[1:-1] for line in document if f"| `{method_and_path}` |" in line)

    issued = operation("POST /api/admin/auth/web-ticket")
    assert "—" in issued[2] and "MainActivity.kt" in issued[3] and "ContentView.swift" in issued[4]
    assert "test_admin_web_ticket.py" in issued[6]
    redeemed = operation("POST /api/admin/auth/ticket")
    assert "main.tsx" in redeemed[2] and redeemed[3].strip() == redeemed[4].strip() == "—"
    routing = operation("PUT /api/admin/payments/methods")
    assert "paymentMethods.tsx" in routing[2] and "Карточка" in routing[3] and "Карточка" in routing[4]
    assert "test_payment_methods.py" in routing[6]


def test_only_the_registered_server_cards_and_direct_calls_count():
    source = ast.parse("""
BUILDERS = [visible]
async def visible(db):
    return {"title": "Example", "actions": [action("Enable", "PUT", "/api/admin/example", {})]}
async def retired(db):
    return {"title": "Old", "actions": [action("Delete", "DELETE", "/api/admin/old", {})]}
""")
    assert list(parity.panel_cards(source)) == [("Example", [("PUT", "/api/admin/example")])]
    code = """
      req('/api/admin/plans');
      req(`/api/admin/plans/${plan.id}/enabled`, {method: 'POST'});
      req('/api/admin/unresolved', options);
      req('/api/admin/static' + suffix);
    """
    assert list(parity.web_calls(code)) == [("GET", "/api/admin/plans"), ("POST", "/api/admin/plans/{}/enabled")]
    android = (parity.ROOT / parity.ANDROID).read_text()
    ios = (parity.ROOT / parity.IOS).read_text()
    assert 'panelAction(act.optString("method"), act.optString("path")' in android
    assert 'call(method, path, body:' in ios and 'runPanelAction(act)' in ios


def test_local_features_record_scope_status_test_and_limit():
    section = (parity.ROOT / parity.DOC).read_text().split("## Действия вне административного HTTP API")[1]
    lines = [line for line in section.split("## Проверка интерфейсов")[0].splitlines() if line.startswith("|")]
    header, _, *rows = lines
    assert [cell.strip() for cell in header.split("|")[1:-1]] == [
        "Функция", "Web", "Android", "iOS", "API", "Статус", "Тест", "Ограничения"
    ]
    assert len(rows) == 4
    for row in rows:
        function, web, android, ios, api, status, test, limitation = [cell.strip() for cell in row.split("|")[1:-1]]
        assert function and api and limitation and test
        assert status == f"{sum(cell != '—' for cell in (web, android, ios))}/3"


def test_incident_actions_link_the_web_client_and_its_http_scenario():
    text = (parity.ROOT / parity.DOC).read_text()
    for method in ("GET", "PATCH"):
        row, = [line for line in text.splitlines() if f"| `{method} /api/admin/v41/incidents/{{incident_id}}` |" in line]
        assert "web/src/incidents.tsx" in row and "e2e/incidents.spec.ts" in row
        assert "1/3" in row


def test_literal_route_constants_preserve_methods_but_ambiguous_constants_stay_unmapped():
    source = """
const endpoint = "/api/admin/example";
const shadowed = "/api/admin/unused";
function elsewhere() { const shadowed = unknown(); request(shadowed); }
request(endpoint, {method: "POST"});
request(`${endpoint}/${record.id}`, {method: "PATCH"});
request(shadowed);
"""
    assert list(parity.web_calls(source)) == [("POST", "/api/admin/example"), ("PATCH", "/api/admin/example/{}")]


def test_web_step_up_confirmation_links_to_its_typescript_request():
    row = next(line for line in parity.render().splitlines() if "| `POST /api/admin/security/step-up` |" in line)
    cells = [cell.strip() for cell in row.split("|")[1:-1]]
    assert cells[2] == "[Вызов](../apps/lucy-admin/web/src/stepUp.ts)"
