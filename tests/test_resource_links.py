import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as ET

from bs4 import BeautifulSoup


class ResourceLinksTests(unittest.TestCase):
    def test_resource_menu_resolves_for_both_locales_and_route_styles(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)
            for name in ("docs", "hooks", "overrides", "translations"):
                shutil.copytree(root / name, project / name)
            config = (root / "mkdocs.yml").read_text()
            for directory_urls in (True, False):
                (project / "mkdocs.yml").write_text(
                    config + f"\nuse_directory_urls: {str(directory_urls).lower()}\n"
                )
                subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "mkdocs",
                        "build",
                        "--strict",
                        "-f",
                        str(project / "mkdocs.yml"),
                    ],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                site = project / "site"
                for locale in ("", "zh/"):
                    page = locale + (
                        "ebook/index.html" if directory_urls else "ebook.html"
                    )
                    soup = BeautifulSoup((site / page).read_text(), "html.parser")
                    targets = {
                        urlsplit(
                            urljoin(
                                "https://example.com/cpp-folio-draft/" + page,
                                link["href"],
                            )
                        ).path
                        for link in soup.select("article a[href$='.pdf']")
                    }
                    self.assertEqual(
                        targets,
                        {
                            "/cpp-folio-draft/ebooks/cpp-folio-en.pdf",
                            "/cpp-folio-draft/ebooks/cpp-folio-zh.pdf",
                        },
                    )
                error = BeautifulSoup((site / "404.html").read_text(), "html.parser")
                self.assertEqual(error.html.get("lang"), "en")
                homes = {
                    a.get("hreflang"): a.get("href")
                    for a in error.select("a[hreflang]")
                }
                self.assertEqual(set(homes), {"en", "zh"})
                for locale, expected in (
                    ("en", "/cpp-folio-draft/"),
                    ("zh", "/cpp-folio-draft/zh/"),
                ):
                    target = urlsplit(
                        urljoin(
                            "https://codestoria.github.io/cpp-folio-draft/404.html",
                            homes[locale],
                        )
                    ).path
                    self.assertEqual(target.removesuffix("index.html"), expected)
                sitemap = ET.parse(site / "sitemap.xml")
                namespace = {
                    "sm": "http://www.sitemaps.org/schemas/sitemap/0.9",
                    "xhtml": "http://www.w3.org/1999/xhtml",
                }
                entries = sitemap.findall("sm:url", namespace)
                self.assertTrue(
                    any(
                        len(entry.findall("xhtml:link", namespace)) >= 2
                        for entry in entries
                    )
                )
                for locale in ("", "zh/"):
                    for page in ("index.html", "fundamentals/index.html"):
                        html = (site / locale / page).read_text()
                        soup = BeautifulSoup(html, "html.parser")
                        switches = soup.select("a.md-select__link[hreflang]")
                        self.assertEqual(
                            {link["hreflang"] for link in switches}, {"en", "zh"}
                        )
                        for link in switches:
                            url = urljoin(
                                "https://codestoria.github.io/cpp-folio-draft/"
                                + locale
                                + page,
                                link["href"],
                            )
                            target = site / urlsplit(url).path.removeprefix(
                                "/cpp-folio-draft/"
                            )
                            if target.is_dir():
                                target /= "index.html"
                            self.assertTrue(
                                target.is_file(),
                                f"Broken language link {link['href']} in {locale}{page}",
                            )
                        links = soup.select(".header-resources__menu a")
                        self.assertEqual(len(links), 2)
                        for link in links:
                            url = urljoin(
                                "https://codestoria.github.io/cpp-folio-draft/"
                                + locale
                                + page,
                                link["href"],
                            )
                            target = site / urlsplit(url).path.removeprefix(
                                "/cpp-folio-draft/"
                            )
                            if target.is_dir():
                                target /= "index.html"
                            self.assertTrue(
                                target.is_file(),
                                f"Broken {link['href']} in {locale}{page}",
                            )


if __name__ == "__main__":
    unittest.main()
