"""Verify that different checkpoint schemas can share one metrics table."""

import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.plots import csv_file


class PlotTableTest(unittest.TestCase):
    """Exercise CSV export with saved generations from different code revisions."""

    def test_preserves_fields_added_to_later_checkpoints(self):
        """Retain the new column while leaving pre-change cells empty."""
        with TemporaryDirectory() as work:
            path = Path(work) / "metrics.csv"
            csv_file(path, [{"generation": 0}, {"generation": 1, "eligible_members": 7}])
            with path.open(newline="", encoding="utf-8") as handle:
                self.assertEqual(list(csv.DictReader(handle)), [
                    {"generation": "0", "eligible_members": ""},
                    {"generation": "1", "eligible_members": "7"},
                ])
