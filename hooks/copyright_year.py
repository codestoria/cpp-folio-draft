"""Insert the build year into the site-wide copyright notice."""

from datetime import datetime, timezone


def on_config(config):
    config.copyright = config.copyright.replace(
        "{year}", str(datetime.now(timezone.utc).year)
    )
    return config
