"""Loading a Support Pro router must never build the ASGI application."""
import subprocess
import sys
from pathlib import Path

from app import main


def test_routers_can_be_imported_before_the_application():
    # conftest has already imported main in this interpreter.
    subprocess.run(
        [
            sys.executable, "-c",
            "import sys; from app import portal, operations, email_admin, "
            "email_inbound, helpdesk_admin; assert 'app.main' not in sys.modules",
        ],
        cwd=Path(__file__).resolve().parents[1],
        check=True,
        timeout=30,
    )


def test_router_endpoints_are_reachable_by_name():
    for endpoint, path in {
        "operations": "/operations",
        "home": "/portal",
        "email_page": "/email",
        "helpdesk_page": "/helpdesk",
        "email_inbound": "/email/inbound",
    }.items():
        assert main.app.url_path_for(endpoint) == path
