"""Ensure the analysis notebook uses the validated pipeline."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class HistoricalArtifactTests(unittest.TestCase):
    def test_current_notebook_uses_validated_pipeline(self):
        notebook = json.loads((ROOT / "notebooks" / "03_revalidated_findings.ipynb").read_text(encoding="utf-8"))
        code = "\n".join("".join(cell["source"]) for cell in notebook["cells"]
                         if cell["cell_type"] == "code")
        self.assertIn("from src.revalidate_findings import run", code)
        self.assertNotIn("on_bad_lines", code)
        self.assertNotIn("data/processed", code)


if __name__ == "__main__":
    unittest.main()
