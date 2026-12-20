"""Exercise the Wiki publication command on the repository's actual documentation."""

import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import unquote, urlsplit

from scripts.export_wiki import PublicPage, check_live, export, public_page

ROOT = Path(__file__).resolve().parents[1]
COMMAND = [sys.executable, str(ROOT / "scripts/export_wiki.py")]
WIKI = "https://github.com/booarkz-cpu/shop-by-boo/wiki/"
BLOB = "https://github.com/booarkz-cpu/shop-by-boo/blob/main/"
LANGUAGES = ("ru", "en", "uk")


class WikiExportTests(unittest.TestCase):
    def test_guest_redirect_to_repository_is_not_a_wiki(self):
        with patch("scripts.export_wiki.urlopen") as request:
            response = request.return_value.__enter__.return_value
            response.status = 200
            response.url = WIKI.removesuffix("/wiki/")
            with self.assertRaisesRegex(ValueError, "unexpected destination"):
                public_page(WIKI.rstrip("/"))

    def test_guest_check_requires_each_locale_and_its_rendered_article(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            home = WIKI.rstrip("/")
            pages = {home: PublicPage(home)}
            for locale in LANGUAGES:
                index = WIKI + locale + "-Home"
                pages[home].feed(f'<a href="{index}">{locale}</a>')
                source = root / "docs/wiki" / locale / "Installation.md"
                source.parent.mkdir(parents=True)
                source.write_text(f"# Install {locale}\n")
                article = BLOB + source.relative_to(root).as_posix()
                pages[index] = PublicPage(index)
                pages[index].feed(f'<a href="../releases/latest">Release</a><a href="{article}">Install</a>')
                pages[article] = PublicPage(article)
                pages[article].feed(f"<h1>Repository</h1><article><h1>Install <em>{locale}</em></h1></article>")
            with patch("scripts.export_wiki.public_page", side_effect=pages.__getitem__):
                self.assertEqual(check_live(root), len(LANGUAGES))
                pages[article].heading = "Install ru"
                with self.assertRaisesRegex(ValueError, "expected heading"):
                    check_live(root)
                pages[index].links.remove(article)
                with self.assertRaisesRegex(ValueError, "missing"):
                    check_live(root)
                pages[home].links.remove(index)
                with self.assertRaisesRegex(ValueError, "Missing language"):
                    check_live(root)

    def test_each_translation_keeps_its_identity_and_navigation(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "pages"
            subprocess.run([*COMMAND, output], check=True, capture_output=True)
            expected = {"Home.md", "_Sidebar.md"}
            home = (output / "Home.md").read_text()
            sidebar = (output / "_Sidebar.md").read_text()
            for lang in LANGUAGES:
                self.assertIn(WIKI + lang + "-Home)", home)
                for source in (ROOT / "docs/wiki" / lang).glob("*.md"):
                    if source.name == "_Sidebar.md":
                        continue
                    name = lang + "-" + source.name
                    expected.add(name)
                    translated = (output / name).read_text()
                    self.assertEqual(translated.splitlines()[0], source.read_text().splitlines()[0])
                    self.assertIn(WIKI + lang + "-" + source.stem + ")", sidebar)
                start = (output / f"{lang}-Home.md").read_text()
                self.assertIn(BLOB + "docs/INDEX.md#руководства-по-задачам)", start)
                self.assertIn(WIKI + lang + "-Installation)", start)
                readme = "README.md" if lang == "ru" else f"README.{lang}.md"
                mobile = (output / f"{lang}-Mobile.md").read_text()
                self.assertIn(BLOB + readme + "#ios)", mobile)
                self.assertIn(BLOB + "docs/SBOM_AND_LICENSES.md)", mobile)
                self.assertIn("\n### iOS\n", (ROOT / readme).read_text())
                for other in set(LANGUAGES) - {lang}:
                    self.assertIn(WIKI + other + "-Home)", start)
            self.assertEqual(expected, {page.name for page in output.iterdir()})
            for lang in ("en", "uk"):
                self.assertIn(BLOB + f"docs/{lang}/guides/README.md", (output / f"{lang}-Home.md").read_text())
            for page in output.iterdir():
                for target in re.findall(r"\]\(([^)\s]+)\)", page.read_text()):
                    if target.startswith(WIKI):
                        slug = unquote(urlsplit(target).path.rsplit("/", 1)[1])
                        self.assertTrue((output / (slug + ".md")).is_file(), (page.name, target))
                    elif target.startswith(BLOB):
                        relative = unquote(urlsplit(target[len(BLOB):]).path)
                        self.assertTrue((ROOT / relative).is_file(), (page.name, target))
                    else:
                        self.assertTrue(target.startswith(("https://", "http://", "mailto:", "#")), (page.name, target))

    def test_page_in_only_one_language_stops_publication(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for lang in LANGUAGES:
                folder = root / "docs/wiki" / lang
                folder.mkdir(parents=True)
                (folder / "Home.md").write_text("# Home")
                (folder / "_Sidebar.md").write_text("[Home](Home.md)")
            (root / "docs/wiki/uk/Receipts.md").write_text("# Чеки")
            output = root / "pages"
            with self.assertRaises(ValueError) as error:
                export(output, root)
            for missing in ("ru/Receipts.md", "en/Receipts.md"):
                self.assertIn(missing, str(error.exception))
            self.assertFalse(output.exists())

    def test_existing_directory_is_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            home = output / "Home.md"
            home.write_text("Existing wiki home\n")
            attempt = subprocess.run([*COMMAND, output], capture_output=True, text=True)
            self.assertNotEqual(attempt.returncode, 0)
            self.assertIn("File exists", attempt.stderr)
            self.assertEqual(list(output.iterdir()), [home])
            self.assertEqual(home.read_text(), "Existing wiki home\n")

    def test_anchors_and_code_examples_survive_and_missing_pages_stop_export(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            shutil.copytree(ROOT / "docs", root / "docs")
            for name in ("README.md", "README.en.md", "README.uk.md"):
                shutil.copyfile(ROOT / name, root / name)
            page = root / "docs/wiki/en/Backup.md"
            example = "`[sample](not-a-page.md)`\n\n```md\n[sample](not-a-page.md)\n```\n"
            page.write_text(page.read_text() + "\n[Start](Home.md#start)\n" + example)
            export(root / "pages", root)
            result = (root / "pages/en-Backup.md").read_text()
            self.assertIn(WIKI + "en-Home#start)", result)
            self.assertIn(example, result)
            page.write_text(page.read_text() + "\n[Gone](no-such-guide.md)\n")
            with self.assertRaisesRegex(ValueError, "no-such-guide"):
                export(root / "incomplete", root)
            self.assertFalse((root / "incomplete").exists())
