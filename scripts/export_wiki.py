"""Export the project's three Markdown guides as uniquely named GitHub Wiki pages."""

import argparse
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlsplit
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = "https://github.com/booarkz-cpu/shop-by-boo"
LANGUAGES = {"ru": "Русский", "en": "English", "uk": "Українська"}
LINK_OR_CODE = re.compile(
    r"(?P<ticks>`+).*?(?P=ticks)|"
    r"(?P<label>!?\[[^\]\n]*\]\(\s*)(?P<target>[^()\s<>]+)(?=\s*(?:\"[^\"\n]*\"\s*)?\))"
)
FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")


class PublicPage(HTMLParser):
    """Read links and the first rendered article heading without using a GitHub session."""

    def __init__(self, url: str):
        super().__init__()
        self.url = url
        self.links = set()
        self.in_article = self.in_heading = False
        self.heading = ""

    def handle_starttag(self, tag, attrs):
        href = dict(attrs).get("href")
        if tag == "a" and href:
            self.links.add(urljoin(self.url, href))
        if tag == "article":
            self.in_article = True
        if tag == "h1" and self.in_article and not self.heading:
            self.in_heading = True

    def handle_endtag(self, tag):
        if tag == "article":
            self.in_article = False
        if tag == "h1":
            self.in_heading = False

    def handle_data(self, data):
        if self.in_heading:
            self.heading += data


def public_page(url: str) -> PublicPage:
    page = PublicPage(url)
    with urlopen(url, timeout=20) as response:
        if response.status != 200 or response.url != url:
            raise ValueError(f"{url}: unexpected destination {response.url} ({response.status})")
        page.feed(response.read().decode("utf-8"))
    page.close()
    return page


def check_live(root: Path = ROOT) -> int:
    """Verify the published portal against the sources on main, one language at a time."""
    wiki = f"{REPOSITORY}/wiki"
    home = public_page(wiki)
    count = 0
    for code in LANGUAGES:
        url = f"{wiki}/{code}-Home"
        if url not in home.links:
            raise ValueError(f"Missing language link: {url}")
        index = public_page(url)
        if f"{REPOSITORY}/releases/latest" not in index.links:
            raise ValueError(f"Missing latest release link: {url}")
        for source in sorted((root / "docs/wiki" / code).glob("*.md")):
            if source.name in {"Home.md", "_Sidebar.md"}:
                continue
            article = f"{REPOSITORY}/blob/main/{quote(source.relative_to(root).as_posix())}"
            if article not in index.links:
                raise ValueError(f"{url}: missing {article}")
            heading = source.read_text(encoding="utf-8").splitlines()[0]
            if not heading.startswith("# ") or public_page(article).heading.strip() != heading[2:]:
                raise ValueError(f"{article}: expected heading {heading!r}")
            count += 1
    return count


def render(source: Path, root: Path, pages: dict[Path, str]) -> str:
    def replace(match: re.Match) -> str:
        link = match["target"]
        if link is None:
            return match[0]
        target = urlsplit(link)
        if target.scheme or target.netloc or not target.path:
            return match[0]
        path = (source.parent / unquote(target.path)).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError(f"{source.relative_to(root)}: missing repository target {link}")
        if path in pages:
            url = f"{REPOSITORY}/wiki/{quote(pages[path])}"
        else:
            url = f"{REPOSITORY}/blob/main/{quote(path.relative_to(root).as_posix())}"
        return match["label"] + url + link[len(target.path):]

    output = []
    fence = ""
    for line in source.read_text(encoding="utf-8").splitlines(keepends=True):
        marker = FENCE.fullmatch(line.rstrip("\r\n"))
        if marker and not fence:
            fence = marker[1]
        elif marker and fence and marker[1].startswith(fence) and not marker[2].strip():
            fence = ""
        elif not fence:
            line = LINK_OR_CODE.sub(replace, line)
        output.append(line)
    return "".join(output)


def export(destination: Path, root: Path = ROOT) -> int:
    root = root.resolve()
    wiki = root / "docs/wiki"
    pages = {}
    homes = []
    sidebars = []
    for code, language in LANGUAGES.items():
        folder = wiki / code
        if not (folder / "Home.md").is_file():
            raise ValueError(f"Missing {code}/Home.md")
        for source in sorted(folder.glob("*.md")):
            if source.name != "_Sidebar.md":
                pages[source] = f"{code}-{source.stem.replace(' ', '-')}"
        homes.append(f"- [{language}]({REPOSITORY}/wiki/{code}-Home)")
        sidebars.append(folder / "_Sidebar.md")
    names = sorted({page.name for page in pages})
    missing = [f"{code}/{name}" for code in LANGUAGES for name in names if wiki / code / name not in pages]
    if missing:
        raise ValueError("Missing Wiki translations: " + ", ".join(missing))
    if len({slug.casefold() for slug in pages.values()}) != len(pages):
        raise ValueError("Two source pages would share a GitHub Wiki URL")

    files = {slug + ".md": render(source, root, pages) for source, slug in pages.items()}
    files["Home.md"] = "# VPN Shop by Corgi Lucy\n\n" + "\n".join(homes) + "\n"
    files["_Sidebar.md"] = "\n\n---\n\n".join(render(path, root, pages).strip() for path in sidebars) + "\n"
    destination.mkdir()
    for name, content in files.items():
        (destination / name).write_text(content, encoding="utf-8")
    return len(files)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-live", action="store_true", help="also check the public language indexes and main articles")
    parser.add_argument("destination", type=Path, help="new directory for the exported Markdown files")
    args = parser.parse_args()
    try:
        count = export(args.destination)
        if args.check_live:
            print(f"Verified {check_live()} public articles across {len(LANGUAGES)} language indexes")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Wiki export failed: {error}\n")
    print(f"Exported {count} Markdown files to {args.destination}")
