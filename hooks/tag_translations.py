"""Use default-language tags as canonical IDs and localize their display."""

from pathlib import Path
from functools import lru_cache

import yaml
from mkdocs.exceptions import ConfigurationError
from mkdocs.utils.meta import get_data


def load_tag_translations(path):
    """Read a one-to-one map so distinct tags never collapse into one label."""

    class UniqueKeyLoader(yaml.SafeLoader):
        pass

    def construct_mapping(loader, node, deep=False):
        result = {}
        for key_node, value_node in node.value:
            key = loader.construct_object(key_node, deep=deep)
            if not isinstance(key, str) or not key.strip() or key in result:
                raise ConfigurationError(
                    f"Duplicate or invalid tag ID in {path}: {key!r}"
                )
            result[key] = loader.construct_object(value_node, deep=deep)
        return result

    UniqueKeyLoader.add_constructor(
        yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, construct_mapping
    )
    try:
        mapping = yaml.load(path.read_text(encoding="utf-8"), Loader=UniqueKeyLoader)
    except yaml.YAMLError as exc:
        raise ConfigurationError(f"Invalid tag translations in {path}: {exc}") from exc
    if not isinstance(mapping, dict) or any(
        not isinstance(k, str) or not isinstance(v, str) or not v.strip()
        for k, v in mapping.items()
    ):
        raise ConfigurationError(
            f"Tag translations must be a mapping of nonempty strings: {path}"
        )
    if len(set(mapping.values())) != len(mapping):
        raise ConfigurationError(f"Two tag IDs have the same translated label: {path}")
    return mapping


@lru_cache(maxsize=1)
def _translations_for_build(path):
    return load_tag_translations(path)


def on_pre_build(config):
    _translations_for_build.cache_clear()


def on_page_markdown(markdown, *, page, config, files):
    if config.plugins["i18n"].current_language != "zh":
        return markdown

    alternate = getattr(page.file, "alternates", {}).get("en")
    if alternate and alternate.abs_src_path:
        _, metadata = get_data(
            Path(alternate.abs_src_path).read_text(encoding="utf-8-sig")
        )
        canonical = metadata.get("tags", [])
    else:
        canonical = page.meta.get("tags", [])

    if not canonical:
        page.meta.pop("tags", None)
        return markdown
    if not isinstance(canonical, list) or any(
        not isinstance(tag, str) for tag in canonical
    ):
        raise ConfigurationError("Canonical tags must be a list of strings")

    path = Path(config.config_file_path).resolve().parent / "translations/tags/zh.yml"
    mapping = _translations_for_build(path)
    reverse = {label: tag for tag, label in mapping.items()}
    for tag in canonical:
        if tag not in mapping and tag in reverse:
            raise ConfigurationError(
                f"Untranslated tag {tag!r} collides with the translation of {reverse[tag]!r}"
            )
    page.meta["tags"] = [mapping.get(tag, tag) for tag in canonical]
    return markdown
