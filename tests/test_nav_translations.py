import tempfile
import unittest
from pathlib import Path

from mkdocs.exceptions import ConfigurationError

from hooks.nav_translations import load_translations
from mkdocs.config import load_config
from scripts.build_pdf import chapter_tree


class NavigationTranslationsTests(unittest.TestCase):
    def test_all_navigation_titles_have_chinese_translations(self):
        root = Path(__file__).resolve().parents[1]
        config = load_config(config_file=str(root / "mkdocs.yml"))
        translations = load_translations(root / "translations" / "zh")

        def titles(nodes):
            for node in nodes:
                yield node["title"]
                yield from titles(node.get("children", []))

        self.assertEqual(
            sorted(set(titles(chapter_tree(config))) - translations.keys()), []
        )

    def test_merges_chapter_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "common.yml").write_text("Home: 首页\n", encoding="utf-8")
            (root / "basics.yml").write_text(
                "Type System: 类型系统\n", encoding="utf-8"
            )
            self.assertEqual(
                load_translations(root), {"Home": "首页", "Type System": "类型系统"}
            )

    def test_rejects_duplicate_titles_across_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "a.yml").write_text("Home: 首页\n", encoding="utf-8")
            (root / "b.yml").write_text("Home: 主页\n", encoding="utf-8")
            with self.assertRaisesRegex(
                ConfigurationError, "Duplicate navigation translation"
            ):
                load_translations(root)

    def test_loads_nested_translation_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            nested = root / "fundamentals" / "qualifiers"
            nested.mkdir(parents=True)
            (root / "common.yml").write_text("Home: 首页\n", encoding="utf-8")
            (nested / "titles.yml").write_text("const: 常量\n", encoding="utf-8")
            self.assertEqual(load_translations(root), {"Home": "首页", "const": "常量"})

    def test_rejects_duplicate_titles_in_nested_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            nested = root / "fundamentals"
            nested.mkdir()
            (root / "common.yml").write_text("Home: 首页\n", encoding="utf-8")
            (nested / "titles.yml").write_text("Home: 主页\n", encoding="utf-8")
            with self.assertRaisesRegex(
                ConfigurationError, "Duplicate navigation translation"
            ):
                load_translations(root)

    def test_rejects_duplicate_titles_in_one_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "a.yml").write_text("Home: 首页\nHome: 主页\n", encoding="utf-8")
            with self.assertRaisesRegex(
                ConfigurationError, "Duplicate navigation translation"
            ):
                load_translations(root)

    def test_rejects_whitespace_translation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "a.yml").write_text('Home: "   "\n')
            with self.assertRaisesRegex(ConfigurationError, "nonempty string"):
                load_translations(root)

    def test_rejects_empty_translation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "a.yml").write_text("Home:\n", encoding="utf-8")
            with self.assertRaisesRegex(ConfigurationError, "nonempty string"):
                load_translations(root)


if __name__ == "__main__":
    unittest.main()
