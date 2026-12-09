import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mkdocs.config import load_config
from pypdf import PdfReader
from weasyprint import HTML

from scripts.build_pdf import (
    article_html,
    chapter_tree,
    chapter_sources,
    table_of_contents,
    book_document,
)


class BookTests(unittest.TestCase):
    @staticmethod
    def remove_mermaid_from_fixture(project):
        for path in (project / "docs").rglob("*.md"):
            content = path.read_text(encoding="utf-8")
            content = re.sub(
                r"^```mermaid[^\n]*\n.*?^```[ \t]*$",
                "",
                content,
                flags=re.MULTILINE | re.DOTALL,
            )
            path.write_text(content, encoding="utf-8")

    def test_pdf_build_refreshes_changed_content(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)
            for name in (
                "assets",
                "docs",
                "hooks",
                "overrides",
                "scripts",
                "translations",
            ):
                shutil.copytree(root / name, project / name)
            shutil.copy(root / "mkdocs.yml", project / "mkdocs.yml")
            self.remove_mermaid_from_fixture(project)
            subprocess.run(
                [sys.executable, "-m", "mkdocs", "build", "--strict"],
                cwd=project,
                check=True,
                capture_output=True,
            )
            (project / "docs/fundamentals/index.md").write_text(
                "# Freshly edited chapter\n"
            )
            result = subprocess.run(
                [sys.executable, "scripts/build_pdf.py"],
                cwd=project,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(
                "Freshly edited chapter",
                (project / "site/fundamentals/index.html").read_text(),
            )
            for locale in ("en", "zh"):
                self.assertTrue(
                    (project / f"ebooks/cpp-folio-{locale}.pdf")
                    .read_bytes()
                    .startswith(b"%PDF")
                )
                self.assertEqual(
                    (project / f"site/ebooks/cpp-folio-{locale}.pdf").read_bytes(),
                    (project / f"ebooks/cpp-folio-{locale}.pdf").read_bytes(),
                )
            pdf = PdfReader(project / "ebooks/cpp-folio-en.pdf")
            self.assertIn(
                "Freshly edited chapter",
                "\n".join(page.extract_text() for page in pdf.pages),
            )

    def test_failed_second_book_preserves_both_previous_pdfs(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)
            for name in (
                "assets",
                "docs",
                "hooks",
                "overrides",
                "scripts",
                "translations",
            ):
                shutil.copytree(root / name, project / name)
            shutil.copy(root / "mkdocs.yml", project / "mkdocs.yml")
            self.remove_mermaid_from_fixture(project)
            (project / "docs/fundamentals/index.zh.md").write_text(
                "# 中文\n\n```mermaid\ngraph TD\n A-->B\n```\n", encoding="utf-8"
            )
            output = project / "ebooks"
            output.mkdir()
            for locale in ("en", "zh"):
                (output / f"cpp-folio-{locale}.pdf").write_bytes(
                    b"previous " + locale.encode()
                )
            result = subprocess.run(
                [sys.executable, "scripts/build_pdf.py"],
                cwd=project,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Mermaid CLI is missing", result.stderr)
            for locale in ("en", "zh"):
                self.assertEqual(
                    (output / f"cpp-folio-{locale}.pdf").read_bytes(),
                    b"previous " + locale.encode(),
                )

    def test_missing_cover_image_fails_with_actionable_error(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch("scripts.build_pdf.ROOT", Path(temp)):
                with self.assertRaisesRegex(
                    FileNotFoundError, "cpp-folio-banner-light.jpg"
                ):
                    book_document(
                        "en", "C++ Folio", "", "", repo_url="https://example.com/repo"
                    )

    def test_cover_displays_author_and_links_for_both_languages(self):
        for locale in ("en", "zh"):
            html = book_document(
                locale,
                "C++ Folio",
                '<nav class="contents">Contents</nav>',
                '<section class="chapter">Chapter</section>',
                repo_url="https://github.com/codestoria/cpp-folio",
            )
            page = (
                HTML(string=html, base_url=str(Path(__file__).resolve().parents[1]))
                .render()
                .pages[0]
            )
            targets = {link[1] for link in page.links if link[0] == "external"}
            self.assertIn("https://github.com/codestoria", targets)
            self.assertIn("https://github.com/codestoria/cpp-folio", targets)
            self.assertIn("codestoria", html)

    def test_cover_and_page_numbering_across_multiple_pages(self):
        contents = '<nav class="contents"><h1>Contents</h1><a href="#chapter-1">Chapter</a><p style="break-before:page">More contents</p></nav>'
        chapters = '<section class="chapter" id="chapter-1"><h1>First chapter</h1><p style="break-before:page">Continued</p></section>'
        html = book_document(
            "en",
            "C++ Folio",
            contents,
            chapters,
            repo_url="https://github.com/codestoria/cpp-folio",
        )
        document = HTML(
            string=html, base_url=str(Path(__file__).resolve().parents[1])
        ).render()

        def text_of(box):
            result = [box.text] if hasattr(box, "text") else []
            for child in getattr(box, "children", []):
                result.extend(text_of(child))
            return result

        pages = [text_of(page._page_box) for page in document.pages]
        self.assertEqual(len(pages), 5)
        self.assertNotIn("1", pages[0])
        self.assertEqual(pages[1][-1], "i")
        self.assertEqual(pages[2][-1], "ii")
        self.assertEqual(pages[3][-1], "1")
        self.assertEqual(pages[4][-1], "2")
        self.assertTrue(any(text.strip().endswith("1") for text in pages[1]))

    def test_local_svg_view_fragment_is_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            page = root / "index.html"
            image = root / "diagram.svg"
            image.write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
            page.write_text(
                '<main class="md-content__inner"><img src="diagram.svg#detail"></main>'
            )
            result = article_html(
                page,
                "https://example.com/book/",
                site_root=root,
                site_url="https://example.com/book/",
            )
            self.assertIn(image.as_uri() + "#detail", result)

    def test_local_images_use_the_built_site_without_fetching_the_live_site(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            page = root / "current/index.html"
            page.parent.mkdir()
            image = root / "images/diagram.png"
            image.parent.mkdir()
            image.write_bytes(b"image")
            page.write_text(
                '<main class="md-content__inner"><img src="../images/diagram.png"><img src="https://other.test/p.png"></main>'
            )
            result = article_html(
                page,
                "https://example.com/book/current/",
                site_root=root,
                site_url="https://example.com/book/",
            )
            self.assertIn(image.as_uri(), result)
            self.assertIn("https://other.test/p.png", result)

    def test_book_links_and_ids_are_scoped_to_their_chapters(self):
        with tempfile.TemporaryDirectory() as temp:
            page = Path(temp) / "index.html"
            page.write_text(
                '<main class="md-content__inner"><h1 id="intro">Title</h1><a href="#intro">Here</a><a href="../next/#intro">Next</a><a href="../next/">Chapter</a><a href="https://elsewhere.test/">External</a></main>'
            )
            result = article_html(
                page,
                "https://example.com/book/current/",
                chapter_anchor="chapter-1",
                chapter_urls={
                    "https://example.com/book/current/": "chapter-1",
                    "https://example.com/book/next/": "chapter-2",
                },
            )
            self.assertIn('id="chapter-1-intro"', result)
            self.assertIn('href="#chapter-1-intro"', result)
            self.assertIn('href="#chapter-2-intro"', result)
            self.assertIn('href="#chapter-2"', result)
            self.assertIn('href="https://elsewhere.test/"', result)

    def test_chapter_routes_follow_mkdocs_file_destinations(self):
        from scripts.build_pdf import chapter_routes

        root = Path(__file__).resolve().parents[1]
        config = load_config(config_file=str(root / "mkdocs.yml"))
        config.use_directory_urls = False
        config.site_dir = str(root / "custom-site")
        tree = chapter_tree(config)
        routes = chapter_routes(tree, config, "zh")
        page, url = routes[Path("fundamentals/index.md")]
        self.assertEqual(page, root / "custom-site/zh/fundamentals/index.html")
        self.assertEqual(
            url,
            "https://codestoria.github.io/cpp-folio-draft/zh/fundamentals/index.html",
        )

    def test_index_html_link_to_book_chapter_is_internal(self):
        with tempfile.TemporaryDirectory() as temp:
            page = Path(temp) / "index.html"
            page.write_text(
                '<main class="md-content__inner"><a href="../next/index.html#part">Next</a></main>'
            )
            result = article_html(
                page,
                "https://example.com/book/current/",
                chapter_urls={"https://example.com/book/next/": "chapter-2"},
            )
            self.assertIn('href="#chapter-2-part"', result)

    def test_untitled_section_does_not_require_a_source(self):
        self.assertIn(
            '<span class="toc-section"></span>',
            table_of_contents([{"title": "", "children": []}], "en", {}),
        )

    def test_navigation_uses_mkdocs_expansion_and_keeps_top_level_pages(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            docs = root / "docs"
            section = docs / "basics"
            section.mkdir(parents=True)
            (docs / "intro.md").write_text("# Introduction\n")
            (section / "SUMMARY.md").write_text("- [Types](types/)\n")
            sub = section / "types"
            sub.mkdir()
            (sub / "SUMMARY.md").write_text("- *.md\n")
            (sub / "one.md").write_text("# One\n")
            (sub / "two.md").write_text("# Two\n")
            config_file = root / "mkdocs.yml"
            config_file.write_text(
                "site_name: Test\nplugins:\n  - literate-nav\nnav:\n  - Introduction: intro.md\n  - Basics: basics/\n"
            )
            config = load_config(config_file=str(config_file))
            tree = chapter_tree(config)
            self.assertEqual(
                chapter_sources(tree),
                [
                    Path("intro.md"),
                    Path("basics/types/one.md"),
                    Path("basics/types/two.md"),
                ],
            )
            self.assertEqual(tree[1]["children"][0]["title"], "Types")
            html = table_of_contents(
                tree,
                "zh",
                {
                    Path("intro.md"): "chapter-1",
                    Path("basics/types/one.md"): "chapter-2",
                    Path("basics/types/two.md"): "chapter-3",
                },
                {"Basics": "基础", "Types": "类型"},
            )
            self.assertIn("基础", html)
            self.assertIn("类型", html)
            self.assertIn('href="#chapter-3"', html)

    def test_table_of_contents_links_and_escapes_titles(self):
        result = table_of_contents(
            [{"title": "Pointers & References", "source": Path("one.md")}],
            "zh",
            {Path("one.md"): "chapter-1"},
        )
        self.assertIn("目录", result)
        self.assertIn('href="#chapter-1"', result)
        self.assertIn("Pointers &amp; References", result)

    def test_article_links_details_and_diagrams(self):
        with tempfile.TemporaryDirectory() as temp:
            page = Path(temp) / "index.html"
            page.write_text(
                '<main class="md-content__inner"><h1>Title</h1><a href="../next/">Next</a><details><summary>Answer</summary>42</details><pre class="mermaid">A --&gt; B</pre></main>'
            )
            result = article_html(
                page,
                "https://example.com/docs/current/",
                lambda diagram: "data:image/png;base64,dGVzdA==",
            )
            self.assertIn("https://example.com/docs/next/", result)
            self.assertIn("<strong>Answer</strong>42", result)
            self.assertNotIn("<details>", result)
            self.assertIn("data:image/png;base64,dGVzdA==", result)
            self.assertNotIn('class="mermaid"', result)


if __name__ == "__main__":
    unittest.main()
