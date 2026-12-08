"""Load chapter navigation translations before the i18n plugin configures itself."""

from pathlib import Path

import yaml
from mkdocs.exceptions import ConfigurationError


class UniqueKeyLoader(yaml.SafeLoader):
    """Reject duplicate titles even when they appear in the same YAML file."""


def _mapping(loader, node, deep=False):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if not isinstance(key, str) or not key.strip():
            raise ConfigurationError(
                "Navigation translation keys must be nonempty strings"
            )
        if key in result:
            raise ConfigurationError(f"Duplicate navigation translation: {key!r}")
        result[key] = loader.construct_object(value_node, deep=deep)
    return result


UniqueKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping
)


def load_translations(directory):
    merged = {}
    sources = {}
    for path in sorted(directory.rglob("*.yml")):
        try:
            data = yaml.load(path.read_text(encoding="utf-8"), Loader=UniqueKeyLoader)
        except (yaml.YAMLError, ConfigurationError) as exc:
            raise ConfigurationError(
                f"Invalid navigation translations in {path}: {exc}"
            ) from exc
        if not isinstance(data, dict):
            raise ConfigurationError(
                f"Navigation translations must be a mapping: {path}"
            )
        for key, value in data.items():
            if not isinstance(value, str) or not value.strip():
                raise ConfigurationError(
                    f"Translation for {key!r} in {path} must be a nonempty string"
                )
            if key in merged:
                raise ConfigurationError(
                    f"Duplicate navigation translation {key!r} in {sources[key]} and {path}"
                )
            merged[key] = value
            sources[key] = path
    if not sources:
        raise ConfigurationError(
            f"No navigation translation files found in {directory}"
        )
    return merged


def on_config(config):
    directory = Path(config.config_file_path).parent / "translations" / "zh"
    plugin = config.plugins["i18n"]
    for language in plugin.config.languages:
        if language.locale == "zh":
            language.nav_translations = load_translations(directory)
            return config
    raise ConfigurationError("Chinese language is missing from the i18n configuration")
