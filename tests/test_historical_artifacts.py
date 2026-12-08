"""Ensure retired analysis entrypoints cannot overwrite historical artifacts."""
import importlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class HistoricalArtifactTests(unittest.TestCase):
    def test_old_notebooks_are_non_executable(self):
        for name in ("01_ac_explore.ipynb", "02_analysis_findings.ipynb"):
            with self.subTest(name=name):
                notebook = json.loads((ROOT / "notebooks" / name).read_text(encoding="utf-8"))
                self.assertTrue(notebook["cells"])
                self.assertTrue(all(cell["cell_type"] == "markdown" for cell in notebook["cells"]))

    def test_legacy_modules_are_retired(self):
        for name in ("fix_findings", "update_summary", "gc_analysis"):
            with self.subTest(name=name):
                module = importlib.import_module("src." + name)
                with self.assertRaisesRegex(SystemExit, "Retired"):
                    module.main()

    def test_current_notebook_uses_validated_pipeline(self):
        notebook = json.loads((ROOT / "notebooks" / "03_revalidated_findings.ipynb").read_text(encoding="utf-8"))
        code = "\n".join("".join(cell["source"]) for cell in notebook["cells"]
                         if cell["cell_type"] == "code")
        self.assertIn("from src.revalidate_findings import run", code)
        self.assertNotIn("on_bad_lines", code)
        self.assertNotIn("data/processed", code)


if __name__ == "__main__":
    unittest.main()
