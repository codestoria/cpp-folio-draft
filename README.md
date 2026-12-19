<p align="center">
  <img src="assets/images/cpp-folio-banner-dark.jpg" alt="C++ Folio" width="100%" />
</p>

<h1 align="center">C++ Folio</h1>

<p align="center">
  <a href="https://github.com/codestoria/cpp-folio/actions/workflows/deploy.yml">
    <img src="https://github.com/codestoria/cpp-folio/actions/workflows/deploy.yml/badge.svg?branch=main" alt="部署文档" />
  </a>
  <br />
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/MkDocs-Material-526CFE" alt="MkDocs Material" />
  <img src="https://img.shields.io/badge/Languages-English%20%7C%20%E4%B8%AD%E6%96%87-00897B" alt="语言" />
</p>

<p align="center">
  使用 MkDocs Material 构建的中英双语 C++ 学习网站。
</p>

<p align="center">
  📖 <a href="https://codestoria.github.io/cpp-folio/">English Site</a>
  &nbsp;|&nbsp;
  📖 <a href="https://codestoria.github.io/cpp-folio/zh/">简体中文站点</a>
</p>

---

## 内容概览

本项目涵盖：

- C++ 基础
- 面向对象编程
- 现代 C++ 特性
- 标准模板库（STL）
- 常见面试题

## 本地运行

项目需要 Python 3.12，使用 `uv` 管理环境。

1. 安装 [uv](https://docs.astral.sh/uv/getting-started/installation/)。
2. 安装依赖并启动本地开发服务器：

```bash
uv sync --locked
uv run --locked mkdocs serve
```

在浏览器中打开终端显示的本地地址。

构建静态站点：

```bash
uv run --locked mkdocs build --strict
```

生成的文件位于 `site/`。如果部署到其他位置，请将 `mkdocs.yml` 中的 `site_url` 改为对应的公开地址和基础路径。

运行测试：

```bash
uv run --locked python -m unittest discover -s tests -v
```

## PDF 电子书

可以从[站点的 PDF 下载页面](https://codestoria.github.io/cpp-folio/zh/ebook/)下载中英文电子书。

如需在本地生成两种语言的 PDF，请安装 Node.js、npm、WeasyPrint 所需的系统库，以及 Noto Sans CJK 等中文字体，然后运行：

```bash
npm ci
uv sync --locked
uv run --locked python scripts/build_pdf.py
```

脚本会先以严格模式重新构建站点，然后将 PDF 输出到 `ebooks/` 和 `site/ebooks/`。脚本使用 `node_modules` 中的 Mermaid CLI 渲染图表，GitHub Actions 部署时也使用同一构建流程。之后单独运行 `mkdocs build` 或 `mkdocs serve` 会重新构建站点，站点中不再包含 PDF；重新运行 PDF 脚本即可生成带下载文件的静态站点。

## 维护内容

站点内容位于 `docs/`。

| 语言 | 文件命名 | 路由 |
| --- | --- | --- |
| 英文 | `index.md`、`article.md` | 根路径 |
| 中文 | `index.zh.md`、`article.zh.md` | `/zh/` |

页面缺少中文翻译时，会自动回退到英文版本。

导航规则：

- 顶层章节列表在 `mkdocs.yml` 中定义。
- 各章节的 `SUMMARY.md` 控制页面顺序和子章节。
- 导航条目使用英文标题和不带语言后缀的路径。
- 中文导航标题保存在 `translations/zh/` 下的 YAML 文件中。
- 标签翻译保存在 `translations/tags/zh.yml` 中。

新增文章示例：

1. 在 `docs/fundamentals/SUMMARY.md` 中添加 `- [New article](new-article.md)`。
2. 在 `docs/fundamentals/new-article.md` 中编写英文内容。
3. 在 `docs/fundamentals/new-article.zh.md` 中编写中文内容。
4. 在 `translations/zh/` 下的 YAML 文件中添加导航标题的中文翻译。

新增子章节时，在父级 `SUMMARY.md` 中链接对应目录，然后在该目录下添加 `SUMMARY.md`。新增顶层章节时，还需要在 `mkdocs.yml` 中添加条目。

## 格式化

安装 `uv`、Node.js 和 npm 后，在项目根目录运行：

```bash
python3 scripts/format.py
```

仅检查格式，不修改文件：

```bash
python3 scripts/format.py --check
```

格式化脚本使用固定版本的工具，首次运行时可能需要下载依赖。

以下内容不会被格式化：

- Markdown 文件
- 图片
- 锁文件
- 生成目录














```python
uv run --locked python -m unittest discover -s tests -v
```

