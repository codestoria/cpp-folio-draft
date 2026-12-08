import tempfile
import unittest
from pathlib import Path

from scripts.format import collect_files, commands_for


class FormatTests(unittest.TestCase):
    def test_discovers_supported_files_without_generated_content(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in (
                "src/code.py",
                "docs/style.css",
                "config.yml",
                "settings.toml",
                "overrides/header.html",
                "config.json",
                "docs/readme.md",
                "package-lock.json",
                "uv.lock",
                "site/built.css",
                "ebooks/generated.css",
                "node_modules/pkg/index.py",
                ".venv/bin/script.py",
            ):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()
            groups = collect_files(root)
            flattened = {
                path.relative_to(root).as_posix()
                for files in groups.values()
                for path in files
            }
            self.assertEqual(
                flattened,
                {
                    "src/code.py",
                    "docs/style.css",
                    "config.yml",
                    "settings.toml",
                    "overrides/header.html",
                    "config.json",
                },
            )

    def test_check_and_write_modes_use_expected_flags(self):
        groups = {
            "python": [Path("a.py")],
            "prettier": [Path("a.yml")],
            "toml": [Path("a.toml")],
            "jinja": [Path("a.html")],
        }
        check = list(commands_for(groups, check=True))
        write = list(commands_for(groups, check=False))
        self.assertTrue(all("--check" in command for command in check))
        self.assertTrue(any("--write" in command for command in write))
        self.assertTrue(any("--reformat" in command for command in write))


if __name__ == "__main__":
    unittest.main()
