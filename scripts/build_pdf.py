"""Rebuild the MkDocs site and generate bilingual PDF books."""

from pathlib import Path
from html import escape
import base64
from functools import lru_cache
import os
import shutil
import subprocess
import tempfile
import sys
from urllib.parse import urldefrag, unquote, urljoin, urlsplit

from bs4 import BeautifulSoup
from mkdocs.config import load_config
from mkdocs.structure.files import get_files
from mkdocs.structure.nav import get_navigation, Section
from mkdocs.structure.pages import Page
from weasyprint import HTML

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hooks.nav_translations import load_translations

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "ebooks"


def chapter_tree(config):
    """Use MkDocs' resolved navigation, including literate-nav expansion."""
    config = config.plugins.on_config(config)
    files = get_files(config)
    files = config.plugins.on_files(files, config=config)
    nav = get_navigation(files, config)
    nav = config.plugins.on_nav(nav, config=config, files=files)
    seen = set()
    # These are site utility pages, rather than book chapters.
    excluded = {"index.md", "tags.md", "ebook.md"}

    def convert(items):
        nodes = []
        for item in items:
            if isinstance(item, Section):
                children = convert(item.children)
                if children:
                    nodes.append({"title": item.title, "children": children})
            elif isinstance(item, Page):
                source = item.file.src_uri
                if source not in excluded and source not in seen:
                    seen.add(source)
                    nodes.append(
                        {"title": item.title, "source": Path(source), "file": item.file}
                    )
        return nodes

    return convert(nav.items)


def chapter_sources(tree):
    """Flatten navigation leaves in their original order."""

    def leaves(nodes):
        for node in nodes:
            if "source" in node:
                yield node["source"]
            if "children" in node:
                yield from leaves(node["children"])

    pages = list(leaves(tree))
    if not pages:
        raise ValueError("No chapters found in navigation")
    return pages


def chapter_routes(tree, config, locale):
    """Resolve chapter paths and URLs from MkDocs and its i18n plugin."""
    routes = {}

    def visit(nodes):
        for node in nodes:
            if "source" in node:
                file = node["file"]
                localized = getattr(file, "alternates", {}).get(locale)
                if localized is None:
                    raise ValueError(f"Missing {locale} output for {file.src_uri}")
                routes[node["source"]] = (
                    Path(config.site_dir) / localized.dest_uri,
                    urljoin(config.site_url, localized.url),
                )
            visit(node.get("children", []))

    visit(tree)
    return routes


@lru_cache(maxsize=256)
def render_mermaid(source):
    """Render a Mermaid definition to an embedded PNG for PDF output."""
    executable = ROOT / "node_modules" / ".bin" / "mmdc"
    if not executable.is_file():
        raise RuntimeError("Mermaid CLI is missing; run npm ci before generating PDFs")
    with tempfile.TemporaryDirectory(prefix="cpp-folio-mermaid-") as directory:
        diagram = Path(directory) / "diagram.mmd"
        image = Path(directory) / "diagram.png"
        diagram.write_text(source, encoding="utf-8")
        command = [
            str(executable),
            "-i",
            str(diagram),
            "-o",
            str(image),
            "-b",
            "white",
            "-s",
            "2",
        ]
        puppeteer_config = os.environ.get("MERMAID_PUPPETEER_CONFIG")
        if puppeteer_config:
            command.extend(["-p", puppeteer_config])
        try:
            subprocess.run(
                command,
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
                timeout=90,
            )
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
            detail = getattr(exc, "stderr", "") or str(exc)
            raise RuntimeError(f"Failed to render Mermaid diagram: {detail}") from exc
        return "data:image/png;base64," + base64.b64encode(image.read_bytes()).decode(
            "ascii"
        )


def article_html(
    page,
    page_url,
    diagram_renderer=render_mermaid,
    *,
    chapter_anchor=None,
    chapter_urls=None,
    site_root=None,
    site_url=None,
):
    soup = BeautifulSoup(page.read_text(encoding="utf-8"), "html.parser")
    article = soup.select_one(".md-content__inner")
    if article is None:
        raise ValueError(f"Article content not found: {page}")
    for element in article.select(
        ".md-content__button, .headerlink, .md-source-file, script, style"
    ):
        element.decompose()
    if chapter_anchor:
        for element in article.select("[id]"):
            element["id"] = f'{chapter_anchor}-{element["id"]}'
    for link in article.select("a[href]"):
        absolute = urljoin(page_url, link["href"])
        target, fragment = urldefrag(absolute)
        anchor = (chapter_urls or {}).get(target)
        if (
            anchor is None
            and not urlsplit(target).query
            and target.endswith("/index.html")
        ):
            anchor = (chapter_urls or {}).get(target[: -len("index.html")])
        link["href"] = (
            f"#{anchor}" + (f"-{unquote(fragment)}" if fragment else "")
            if anchor
            else absolute
        )
    for image in article.select("img[src]"):
        absolute = urljoin(page_url, image["src"])
        if site_root is not None and site_url:
            target = urlsplit(absolute)
            base = urlsplit(site_url)
            prefix = base.path.rstrip("/") + "/"
            if (target.scheme, target.netloc) == (
                base.scheme,
                base.netloc,
            ) and target.path.startswith(prefix):
                root = Path(site_root).resolve()
                local = (root / unquote(target.path[len(prefix) :])).resolve()
                if not local.is_relative_to(root) or not local.is_file():
                    raise ValueError(f"Site image not found: {absolute}")
                absolute = local.as_uri() + (
                    f"#{target.fragment}" if target.fragment else ""
                )
        image["src"] = absolute
    # Expand answers and other collapsible blocks for offline reading.
    for details in article.select("details"):
        details.name = "div"
        for summary in details.select("summary"):
            summary.name = "strong"
    # Render diagrams before handing HTML to the JavaScript-free PDF renderer.
    for diagram in article.select(".mermaid"):
        image = soup.new_tag(
            "img", src=diagram_renderer(diagram.get_text()), alt="Mermaid diagram"
        )
        image["class"] = "pdf-diagram"
        diagram.replace_with(image)
    return str(article)


def table_of_contents(tree, locale, anchors, translations=None, page_titles=None):
    """Render nested sections and link each article to its page."""
    translations = translations or {}
    page_titles = page_titles or {}

    def render(nodes):
        items = []
        for node in nodes:
            title = node["title"]
            if not title and "source" in node:
                title = page_titles.get(node["source"], node["source"].stem)
            label = escape(translations.get(title, title))
            if "source" in node:
                anchor = escape(anchors[node["source"]], quote=True)
                children = render(node["children"]) if "children" in node else ""
                items.append(f'<li><a href="#{anchor}">{label}</a>{children}</li>')
            else:
                items.append(
                    f'<li><span class="toc-section">{label}</span>{render(node["children"])}</li>'
                )
        return "<ol>" + "".join(items) + "</ol>"

    title = "目录" if locale == "zh" else "Contents"
    return f'<nav class="contents"><h1>{title}</h1>{render(tree)}</nav>'


def book_document(locale, title, contents, chapters, *, repo_url):
    css = """@page { size: A4; margin: 20mm; @bottom-center { content: counter(page); } }
    @page cover { @bottom-center { content: none; } }
    @page contents { @bottom-center { content: counter(page, lower-roman); } }
    @page contents:nth(1 of contents) { counter-reset: page 1; }
    @page book-body:nth(1 of book-body) { counter-reset: page 1; }
    body { font-family: 'Noto Sans CJK SC', 'Droid Sans Fallback', sans-serif; font-size: 10pt; line-height: 1.55; color: #202b3a; }
    .cover { page: cover; text-align: center; padding-top: 18mm; }
    .cover-kicker { color: #3157b7; font-size: 10pt; font-weight: bold; letter-spacing: .14em; }
    .cover-image { display: block; width: 100%; margin: 22mm auto 18mm; }
    .cover-motto { color: #304461; font-size: 15pt; line-height: 1.8; }
    .cover-rule { width: 25mm; height: 1px; margin: 13mm auto; background: #8ba6d4; }
    .cover-footer { color: #70829c; font-size: 9pt; letter-spacing: .08em; }
    .cover-author { margin-top: 12mm; color: #304461; font-size: 10pt; }
    .cover-links { margin-top: 4mm; font-size: 8pt; line-height: 1.8; }
    .cover-links a { color: #526b92; text-decoration: none; }
    h1 { color: #3157b7; font-size: 22pt; } h2 { color: #3157b7; font-size: 16pt; }
    .contents { page: contents; break-before: page; }
    .book-body { page: book-body; }
    .contents ol { list-style: none; padding-left: 1.2em; }
    .contents > ol { padding-left: 0; }
    .contents li { margin: 5pt 0; }
    .toc-section { font-weight: bold; }
    .contents a { color: inherit; text-decoration: none; }
    .contents a::after { content: "  ···  " target-counter(attr(href), page); }
    .chapter { break-before: page; } pre { white-space: pre-wrap; overflow-wrap: anywhere; background: #f2f4f8; padding: 9pt; }
    code { font-family: monospace; } img { max-width: 100%; }
    .pdf-diagram { display: block; max-height: 200mm; object-fit: contain; margin: 1em auto; } a { color: #3157b7; }
    table { border-collapse: collapse; width: 100%; } th, td { border: 1px solid #ccd2df; padding: 4pt; }
    .admonition, details { border-left: 3px solid #6383cf; padding-left: 10pt; }
    """
    if locale == "zh":
        kicker, motto, footer = (
            "现代 C++ 学习手册",
            "理解原理，写出清晰可靠的 C++。",
            "从基础到实践 · 持续精进",
        )
    else:
        kicker, motto, footer = (
            "A GUIDE TO MODERN C++",
            "Understand the foundations. Build with confidence.",
            "FROM FIRST PRINCIPLES TO PRACTICE",
        )
    image_path = ROOT / "assets/images/cpp-folio-banner-light.jpg"
    if not image_path.is_file():
        raise FileNotFoundError(f"Book cover image not found: {image_path}")
    image = image_path.as_uri()
    author_url = "https://github.com/codestoria"
    author_label = "作者" if locale == "zh" else "Author"
    repo_label = "项目仓库" if locale == "zh" else "Repository"
    cover = (
        '<section class="cover">'
        f'<div class="cover-kicker">{escape(kicker)}</div>'
        f'<img class="cover-image" src="{escape(image, quote=True)}" alt="C++ Folio">'
        f'<div class="cover-motto">{escape(motto)}</div>'
        f'<div class="cover-rule"></div><div class="cover-footer">{escape(footer)}</div>'
        f'<div class="cover-author">{author_label} · codestoria</div>'
        f'<div class="cover-links">GitHub: <a href="{escape(author_url, quote=True)}">{escape(author_url)}</a><br>'
        f'{repo_label}: <a href="{escape(repo_url, quote=True)}">{escape(repo_url)}</a></div>'
        "</section>"
    )
    return (
        f'<!doctype html><html lang="{escape(locale, quote=True)}"><head><meta charset="utf-8"><meta name="author" content="codestoria"><title>{escape(title)}</title><style>{css}</style></head><body>'
        + cover
        + contents
        + '<main class="book-body">'
        + chapters
        + "</main></body></html>"
    )


def main():
    subprocess.run(
        [
            sys.executable,
            "-m",
            "mkdocs",
            "build",
            "--strict",
            "--config-file",
            str(ROOT / "mkdocs.yml"),
        ],
        cwd=ROOT,
        check=True,
    )
    config = load_config(config_file=str(ROOT / "mkdocs.yml"))
    tree = chapter_tree(config)
    chapters = chapter_sources(tree)
    translations = load_translations(ROOT / "translations" / "zh")
    output = OUTPUT
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".pdf-build-", dir=output) as directory:
        staging = Path(directory)
        for locale, title in (("en", "C++ Folio"), ("zh", "C++ Folio · 中文")):
            sections = []
            anchors = {
                source: f"chapter-{number}"
                for number, source in enumerate(chapters, start=1)
            }
            chapter_paths = chapter_routes(tree, config, locale)
            chapter_urls = {
                url: anchors[source] for source, (_, url) in chapter_paths.items()
            }
            page_titles = {}
            for source in chapters:
                page, page_url = chapter_paths[source]
                anchor = anchors[source]
                content = article_html(
                    page,
                    page_url,
                    chapter_anchor=anchor,
                    chapter_urls=chapter_urls,
                    site_root=config.site_dir,
                    site_url=config.site_url,
                )
                heading = BeautifulSoup(content, "html.parser").find("h1")
                if heading is None:
                    raise ValueError(f"Article title not found: {page}")
                page_titles[source] = heading.get_text(" ", strip=True)
                sections.append(
                    f'<section class="chapter" id="{anchor}">' + content + "</section>"
                )
            html = book_document(
                locale,
                title,
                table_of_contents(
                    tree,
                    locale,
                    anchors,
                    translations if locale == "zh" else {},
                    page_titles,
                ),
                "".join(sections),
                repo_url=config.repo_url,
            )
            target = staging / f"cpp-folio-{locale}.pdf"
            HTML(string=html, base_url=str(ROOT)).write_pdf(target)

        site_ebooks = Path(config.site_dir) / "ebooks"
        site_ebooks.mkdir(parents=True, exist_ok=True)
        for locale in ("en", "zh"):
            name = f"cpp-folio-{locale}.pdf"
            (staging / name).replace(output / name)
            shutil.copyfile(output / name, site_ebooks / name)
            print(
                f"Generated {(output / name).relative_to(ROOT)} with {len(chapters)} chapters"
            )


if __name__ == "__main__":
    main()
