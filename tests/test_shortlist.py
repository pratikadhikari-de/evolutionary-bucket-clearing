"""Protect the exploratory selection rules and disjoint validation panel."""

import unittest

from scripts.shortlist import compact_spin, select


class ShortlistTest(unittest.TestCase):
    """Check that safety, genuine collection and complete evidence take precedence."""

    def test_strict_panel(self):
        """Reject missing or unsafe outcomes even when another layout was cleared."""
        def row(index, percent=0, spin=False, boundary=False):
            """Construct a scored validation receipt."""
            return dict(candidate=index, percentage_removed=percent, compact_spin=spin,
                        boundary_violation=boundary, remaining_progress=0)

        rows = [row(0, 100), row(0, boundary=True), row(1, 100),
                dict(candidate=1, infrastructure_error="timeout")]
        self.assertIsNone(select(rows, 2))
        rows.extend([row(2, spin=True), row(2), row(3), row(3)])
        self.assertEqual(select(rows, 2), 3)
        rows.extend([row(4, 20), row(4, spin=True)])
        self.assertEqual(select(rows, 2), 4)

    def test_spin_requires_small_footprint(self):
        """Distinguish sustained local turning from substantial displacement."""
        trace = [dict(robot_xy=[0, 0], wheels=[-1, 1]), dict(robot_xy=[0.1, 0])]
        self.assertTrue(compact_spin(trace))
        trace[-1]["robot_xy"][0] = 0.2
        self.assertFalse(compact_spin(trace))
