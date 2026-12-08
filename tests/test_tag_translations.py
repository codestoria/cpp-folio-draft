import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from hooks.tag_translations import load_tag_translations, on_page_markdown, on_pre_build
from mkdocs.exceptions import ConfigurationError


class TagTranslationTests(unittest.TestCase):
    def test_rejects_untranslated_tag_that_collides_with_translated_label(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / "translations/tags/zh.yml"
            path.parent.mkdir(parents=True)
            path.write_text("Type System: 类型系统\n", encoding="utf-8")
            config = SimpleNamespace(
                config_file_path=str(root / "mkdocs.yml"),
                plugins={"i18n": SimpleNamespace(current_language="zh")},
            )
            page = SimpleNamespace(
                file=SimpleNamespace(alternates={}), meta={"tags": ["类型系统"]}
            )
            on_pre_build(config)
            with self.assertRaises(ConfigurationError):
                on_page_markdown("", page=page, config=config, files=None)

    def test_translation_cache_is_refreshed_each_build(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / "translations/tags/zh.yml"
            path.parent.mkdir(parents=True)
            path.write_text("One: 第一\n", encoding="utf-8")
            config = SimpleNamespace(
                config_file_path=str(root / "mkdocs.yml"),
                plugins={"i18n": SimpleNamespace(current_language="zh")},
            )
            page = SimpleNamespace(
                file=SimpleNamespace(alternates={}), meta={"tags": ["One"]}
            )
            on_pre_build(config)
            with patch(
                "hooks.tag_translations.load_tag_translations",
                wraps=load_tag_translations,
            ) as load:
                on_page_markdown("", page=page, config=config, files=None)
                page.meta["tags"] = ["One"]
                on_page_markdown("", page=page, config=config, files=None)
                self.assertEqual(load.call_count, 1)
                path.write_text("One: 更新\n", encoding="utf-8")
                on_pre_build(config)
                page.meta["tags"] = ["One"]
                on_page_markdown("", page=page, config=config, files=None)
                self.assertEqual(page.meta["tags"], ["更新"])
                self.assertEqual(load.call_count, 2)

    def test_chinese_page_uses_english_source_tags_and_localizes_them(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "translations/tags").mkdir(parents=True)
            (root / "translations/tags/zh.yml").write_text(
                "Type System: 类型系统\n", encoding="utf-8"
            )
            source = root / "article.md"
            source.write_text(
                "---\ntags:\n  - Type System\n  - C++17\n---\n# Article\n",
                encoding="utf-8",
            )
            file = SimpleNamespace(
                alternates={"en": SimpleNamespace(abs_src_path=str(source))}
            )
            page = SimpleNamespace(file=file, meta={"tags": ["outdated"]})
            config = SimpleNamespace(
                config_file_path=str(root / "mkdocs.yml"),
                plugins={"i18n": SimpleNamespace(current_language="zh")},
            )
            on_page_markdown("body", page=page, config=config, files=None)
            self.assertEqual(page.meta["tags"], ["类型系统", "C++17"])

    def test_duplicate_translations_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "zh.yml"
            path.write_text("One: 相同\nTwo: 相同\n", encoding="utf-8")
            with self.assertRaisesRegex(ConfigurationError, "same translated label"):
                load_tag_translations(path)

    def test_default_language_keeps_canonical_tags(self):
        page = SimpleNamespace(meta={"tags": ["Type System"]})
        config = SimpleNamespace(
            plugins={"i18n": SimpleNamespace(current_language="en")}
        )
        on_page_markdown("body", page=page, config=config, files=None)
        self.assertEqual(page.meta["tags"], ["Type System"])


if __name__ == "__main__":
    unittest.main()
