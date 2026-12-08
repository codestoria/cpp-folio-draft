"""Resolve ebook links against the output route of each download page."""

from mkdocs.utils import get_relative_url


def on_page_content(html, *, page, config, files):
    if page.file.norm_src_uri == "ebook.md":
        for locale in ("en", "zh"):
            target = get_relative_url(f"ebooks/cpp-folio-{locale}.pdf", page.url)
            html = html.replace(f"ebook-download:{locale}", target)
    return html
