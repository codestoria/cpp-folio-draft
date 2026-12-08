<p align="center">
  <img src="assets/images/cpp-folio-banner-dark.jpg" alt="C++ Folio" width="100%" />
</p>

<h1 align="center">C++ Folio</h1>

<p align="center">
  <strong>English</strong> | <a href="README.zh.md">简体中文</a>
</p>

<p align="center">
  <a href="https://github.com/codestoria/cpp-folio/actions/workflows/deploy.yml">
    <img src="https://github.com/codestoria/cpp-folio/actions/workflows/deploy.yml/badge.svg?branch=main" alt="Deploy documentation" />
  </a>
  <br />
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/MkDocs-Material-526CFE" alt="MkDocs Material" />
  <img src="https://img.shields.io/badge/Languages-English%20%7C%20%E4%B8%AD%E6%96%87-00897B" alt="Languages" />
</p>

<p align="center">
  A bilingual C++ learning site built with MkDocs Material.
</p>

<p align="center">
  📖 <a href="https://codestoria.github.io/cpp-folio/">English Site</a>
  &nbsp;|&nbsp;
  📖 <a href="https://codestoria.github.io/cpp-folio/zh/">简体中文站点</a>
</p>

---

## Overview

This collection covers:

- C++ fundamentals
- Object-oriented programming
- Modern C++ features
- The STL
- Common interview questions

## Run Locally

This project requires Python 3.12. We use `uv` to manage the environment.

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/).
2. Sync dependencies and start the dev server:

```bash
uv sync --locked
uv run --locked mkdocs serve
```

Open the local address printed in the terminal.

Build static site output:

```bash
uv run --locked mkdocs build --strict
```

Generated files are written to `site/`. If deploying elsewhere, update `site_url` in `mkdocs.yml` to match the public URL and base path.

Run the test suite:

```bash
uv run --locked python -m unittest discover -s tests -v
```

## PDF Ebooks

Download the English or Chinese ebook from the [site's PDF download page](https://codestoria.github.io/cpp-folio/ebook/).

To generate both PDFs locally, install Node.js and npm, along with the system libraries required by WeasyPrint and a Chinese font such as Noto Sans CJK. Then run:

```bash
npm ci
uv sync --locked
uv run --locked python scripts/build_pdf.py
```

The script rebuilds the site in strict mode, then writes the PDFs to both `ebooks/` and `site/ebooks/`. The PDF script uses Mermaid CLI from `node_modules` to render diagrams, and GitHub Actions runs the same build for deployment. A subsequent plain `mkdocs build` or `mkdocs serve` rebuilds the site without the PDFs; rerun the PDF script to prepare a static site with downloads.

## Maintain Content

Site content lives under `docs/`.

| Language | Convention | Route |
| --- | --- | --- |
| English | `index.md`, `article.md` | root path |
| Chinese | `index.zh.md`, `article.zh.md` | `/zh/` |

Pages missing a Chinese translation automatically fall back to the English version.

Navigation rules:

- The top-level section list is defined in `mkdocs.yml`.
- Each section's `SUMMARY.md` controls page ordering and subsections.
- Navigation entries use English titles and paths without language suffixes.
- Chinese display labels are placed in YAML files under `translations/zh/`.
- Tag translations are stored in `translations/tags/zh.yml`.

Example workflow for a new article:

1. Add `- [New article](new-article.md)` to `docs/fundamentals/SUMMARY.md`.
2. Write English content in `docs/fundamentals/new-article.md`.
3. Write Chinese content in `docs/fundamentals/new-article.zh.md`.
4. Add the navigation title's Chinese translation to a YAML file in `translations/zh/`.

For new subsections: link the directory from the parent `SUMMARY.md`, then add a `SUMMARY.md` inside that directory.
New top-level sections also need an entry in `mkdocs.yml`.

## Formatting

With `uv` and Node.js / npm available, run the formatter from the project root:

```bash
python3 scripts/format.py
```

Dry-run (check only, no file modification):

```bash
python3 scripts/format.py --check
```

The formatter uses pinned tool versions. It may fetch dependencies on its first run.

Excluded from formatting:

- Markdown files
- Images
- Lock files
- Generated directories
