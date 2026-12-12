"""Verify seeded geometry, crossing semantics and camera feature order."""

import math
import unittest

import numpy as np

from bucket_robot.arena import crossed_gap, load_config, sample_layout, walls
from bucket_robot.sensor_model import zero_lookup_noise
from bucket_robot.sensors import orange_features


class SimulationTest(unittest.TestCase):
    """Deterministic simulator tests which do not require a Webots process."""

    @classmethod
    def setUpClass(cls):
        """Share the checked-in defaults between the tests."""
        cls.config = load_config()
        cls.cfg = cls.config["simulation"]

    def test_seeded_layouts_have_clearance(self):
        """Exercise bucket counts, geometry, and bounded sampling across seeds."""
        cfg = self.cfg
        sizes = set()
        for seed in range(100):
            layout = sample_layout(cfg, "full", seed)
            self.assertEqual(layout, sample_layout(cfg, "full", seed))
            self.assertLessEqual(abs(layout.yaw), math.pi)
            sizes.add(len(layout.buckets))
            placed = []
            objects = [(layout.robot_xy, cfg["robot_clearance_radius_m"])]
            objects += [(point, cfg["bucket_radius_m"]) for point in layout.buckets]
            for point, radius in objects:
                self.assertLess(max(map(abs, point)) + radius, cfg["half_width_m"])
                self.assertGreaterEqual(min(wall.distance(point) for wall in walls(cfg)), radius)
                self.assertTrue(all(math.dist(point, prev) >= radius + size for prev, size in placed))
                placed.append((point, radius))
        self.assertEqual(sizes, {3, 4, 5, 6, 7})
        self.assertEqual(len(sample_layout(cfg, "single", 12).buckets), 1)
        with self.assertRaisesRegex(ValueError, "seed 12"):
            sample_layout(dict(cfg, placement_attempts=0), "single", 12)

    def test_crossing_uses_bucket_clearance_at_boundary(self):
        """Check each gap, clipping at the crossing point and rejecting recrossing inward."""
        for point, side in [((1.1, 0), "east"), ((-1.1, 0), "west"),
                            ((0, 1.1), "north"), ((0, -1.1), "south")]:
            self.assertEqual(crossed_gap((0, 0), point, self.cfg), side)
            self.assertIsNone(crossed_gap(point, (0, 0), self.cfg))
        self.assertIsNone(crossed_gap((0.99, 0.11), (1.01, 0.11), self.cfg))
        self.assertEqual(crossed_gap((0.99, 0.02), (1.01, 0.14), self.cfg), "east")
        self.assertIsNone(crossed_gap((0, 0), (1.1, 1.2), self.cfg))

    def test_camera_preserves_left_center_right_order(self):
        """Check isolated orange patches and reject bright neutral and red pixels."""
        pixels = np.full((3, 12, 4), 170, dtype=np.uint8)
        for index in range(3):
            x = index * 4
            pixels[:, x:x + 4] = [20, 100, 240, 255]
            expected = np.eye(3)[index]
            actual = orange_features(pixels.tobytes(), 12, 3, self.config["sensors"])
            np.testing.assert_array_equal(actual, expected)
            pixels[:, x:x + 4] = [0, 0, 240, 255]

    def test_lookup_calibration_is_preserved(self):
        """Remove sensor lookup noise while retaining measured scale points."""
        derived = zero_lookup_noise("lookupTable [1 4095 0.01 2 0 0.01]", 1)
        self.assertIn("1 4095 0 2 0 0", derived)


if __name__ == "__main__":
    unittest.main()
