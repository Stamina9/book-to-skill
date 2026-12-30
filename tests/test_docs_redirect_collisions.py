"""Exercise redirects using the actual output filesystem."""

import os
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from tools import docs_redirects


class RedirectCollisionTests(unittest.TestCase):
    def test_real_filesystem_and_case_rules_independent_of_platform(self):
        with tempfile.TemporaryDirectory() as directory:
            site = Path(directory) / "site"
            site.mkdir()
            probe = site / "caseprobe"
            probe.touch()
            case_insensitive = (site / "CASEPROBE").exists()
            probe.unlink()
            redirects = {"USAGE.md": "usage.md", "OTHER.md": "other-page.md"}
            config = SimpleNamespace(
                site_dir=str(site), plugins={"redirects": SimpleNamespace(redirects=redirects)}
            )
            # Simulate the POSIX path normalization used on macOS; this must
            # not change what the actual output filesystem tells the hook.
            with patch.object(os.path, "normcase", side_effect=lambda p: p):
                docs_redirects.on_files([], config)
            self.assertEqual("USAGE.md" in redirects, not case_insensitive)
            self.assertIn("OTHER.md", redirects)
            self.assertEqual(list(site.iterdir()), [])

    @unittest.skipUnless(importlib.util.find_spec("mkdocs"), "MkDocs not installed")
    def test_mkdocs_build_preserves_usage_page(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            docs = root / "docs"
            docs.mkdir()
            (docs / "usage.md").write_text("# Actual Usage Content\n", encoding="utf-8")
            (docs / "index.md").write_text("# Home\n", encoding="utf-8")
            hook = Path(docs_redirects.__file__).resolve()
            config = root / "mkdocs.yml"
            config.write_text(
                "site_name: Test\n"
                f"hooks:\n  - {json.dumps(str(hook))}\n"
                "plugins:\n  - redirects:\n"
                "      redirect_maps:\n        USAGE.md: usage.md\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [sys.executable, "-m", "mkdocs", "build", "-f", str(config)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=True,
            )
            content = (root / "site" / "usage" / "index.html").read_text(encoding="utf-8")
            self.assertIn("Actual Usage Content", content)
            probe = root / "site" / "caseprobe"
            probe.touch()
            case_insensitive = (root / "site" / "CASEPROBE").exists()
            self.assertEqual("Skipping case-colliding redirect" in result.stderr, case_insensitive)
            if not case_insensitive:
                self.assertIn("Redirecting", (root / "site" / "USAGE" / "index.html").read_text(encoding="utf-8"))

