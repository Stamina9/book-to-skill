"""Protect canonical pages on case-insensitive output filesystems."""

import logging
import tempfile
from pathlib import Path


def _case_insensitive(site_dir):
    """Probe the actual destination, which need not follow OS defaults."""
    site_dir = Path(site_dir)
    site_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="b2s-case-", dir=site_dir) as directory:
        probe = Path(directory) / "caseprobe"
        probe.touch()
        return (Path(directory) / "CASEPROBE").exists()


def on_files(files, config):
    redirects = config.plugins["redirects"].redirects
    if not any(
        old != target and old.casefold() == target.casefold()
        for old, target in redirects.items()
    ):
        return files
    if not _case_insensitive(config.site_dir):
        return files
    for old, target in list(redirects.items()):
        if old != target and old.casefold() == target.casefold():
            logging.getLogger("mkdocs").warning(
                "Skipping case-colliding redirect %s -> %s on this filesystem", old, target
            )
            del redirects[old]
    return files

