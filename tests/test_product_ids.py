"""The product identifiers from the master prompt are the application directories."""
from pathlib import Path

ROOT = Path(__file__).parents[1]


def test_product_identifiers_match_the_application_directories():
    overview = (ROOT / "docs/architecture/SYSTEM_OVERVIEW.md").read_text()
    for product in ("vpn-shop", "lucy-admin", "vpn-client"):
        assert f"| `{product}` | `apps/{product}` |" in overview
        assert (ROOT / "apps" / product).is_dir()
