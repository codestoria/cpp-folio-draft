#!/usr/bin/env python3
"""Format project source and configuration files without touching Markdown."""

import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {
    ".git",
    ".venv",
    ".cache",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".tox",
    "__pycache__",
    "node_modules",
    "ebooks",
    "site",
}
SKIP_FILES = {
    "package-lock.json",
    "npm-shrinkwrap.json",
    "pnpm-lock.yaml",
    "uv.lock",
    "yarn.lock",
}
PRETTIER_SUFFIXES = {
    ".yml",
    ".yaml",
    ".css",
    ".scss",
    ".json",
    ".js",
    ".mjs",
    ".cjs",
    ".jsx",
    ".ts",
    ".tsx",
}


def collect_files(root):
    groups = {"python": [], "prettier": [], "toml": [], "jinja": []}
    for directory, subdirs, filenames in os.walk(root):
        subdirs[:] = sorted(name for name in subdirs if name not in SKIP_DIRS)
        for name in sorted(filenames):
            if name in SKIP_FILES or name.endswith(".min.js"):
                continue
            path = Path(directory) / name
            if path.is_symlink():
                continue
            suffix = path.suffix.lower()
            if suffix == ".py":
                groups["python"].append(path)
            elif suffix in PRETTIER_SUFFIXES:
                groups["prettier"].append(path)
            elif suffix == ".toml":
                groups["toml"].append(path)
            elif suffix in {".html", ".jinja", ".jinja2", ".j2"}:
                groups["jinja"].append(path)
    return groups


def commands_for(groups, check=False):
    commands = {
        "python": ["uvx", "--from", "black==26.3.1", "black"]
        + (["--check"] if check else []),
        "prettier": [
            "npx",
            "--yes",
            "--package=prettier@3.10.1",
            "prettier",
            "--check" if check else "--write",
        ],
        "toml": ["npx", "--yes", "--package=@taplo/cli@0.7.0", "taplo", "fmt"]
        + (["--check"] if check else []),
        "jinja": [
            "uvx",
            "--from",
            "djlint==1.54.5",
            "djlint",
            "--profile",
            "jinja",
            "--check" if check else "--reformat",
        ],
    }
    for kind, files in groups.items():
        if files:
            yield commands[kind] + [str(path) for path in files]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="check formatting without changing files"
    )
    args = parser.parse_args()
    try:
        for command in commands_for(collect_files(ROOT), check=args.check):
            print(f"Running {command[0]} ({len(command)} arguments)", flush=True)
            subprocess.run(command, cwd=ROOT, check=True)
    except FileNotFoundError as exc:
        print(
            f"Missing command: {exc.filename}. Install uv and Node.js/npm first.",
            file=sys.stderr,
        )
        return 1
    except subprocess.CalledProcessError as exc:
        return exc.returncode or 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
