"""Exercise fitness on constructed desirable and exploit-like episodes."""

import unittest

from bucket_robot.arena import load_config
from bucket_robot.fitness import DistanceField, direct_distances, score_episode


class FitnessTest(unittest.TestCase):
    """Assess normalized ordering, net motion and detours around the T-wall."""

    @classmethod
    def setUpClass(cls):
        """Build the distance grid once for the tests."""
        config = load_config()
        cls.cfg = config["fitness"]
        cls.sim = config["simulation"]
        cls.field = DistanceField(cls.sim, cls.cfg["spacing_m"])

    def evaluate(self, start, end, collected=(), boundary=False, robot_history=()):
        """Construct only the telemetry needed for score evaluation."""
        return score_episode({"layout": {"buckets": start}, "final_bucket_xy": end,
                              "collections": [{"bucket": index} for index in collected],
                              "boundary_violation": boundary, "trajectory": robot_history},
                             self.field, self.cfg)

    def test_detour_around_t(self):
        """Require a longer path just below the T than direct near-gap metrics."""
        blocked = (0.0, 0.15)
        euclidean, manhattan = direct_distances(blocked, self.sim)
        self.assertGreater(self.field(blocked), max(euclidean, manhattan) + 0.1)
        self.assertAlmostEqual(self.field((0.9, 0)), 0.1)
        self.assertEqual(self.field((1, 0)), 0)

    def test_direct_progress_into_blocked_route(self):
        """Reject a shorter sightline when the collision-free route grew."""
        start, end = (0.18, 0.15), (0.19, 0.20)
        self.assertLess(direct_distances(end, self.sim)[0], direct_distances(start, self.sim)[0])
        self.assertLess(self.evaluate([start], [end])["remaining_progress"], 0)

    def test_net_progress_exploits(self):
        """Ignore spin, wall travel and bucket motion that returns to the start."""
        points = [(0.8, 0), (0.6, 0), (-0.6, 0)]
        for artificial_history in [[(0, 0), (0, 0)], [(0.8, 0.7), (0.8, -0.7)],
                                   [(0.8, 0), (0.98, 0), (0.8, 0)]]:
            self.assertEqual(self.evaluate(points, points, robot_history=artificial_history)["fitness"], 0)
        desired = self.evaluate(points, [(0.9, 0), *points[1:]])
        self.assertGreater(desired["fitness"], 0)
        self.assertEqual(self.evaluate(points, points, boundary=True)["fitness"], -1)

    def test_removal_normalization_and_unique_credit(self):
        """Credit distinct removals, exclude their progress, and penalize exits."""
        points = [(0.8, 0), (0.6, 0), (-0.6, 0)]
        finish = [(1.01, 0), *points[1:]]
        one = self.evaluate(points, finish, [0, 0])
        self.assertEqual(one["remaining_progress"], 0)
        self.assertAlmostEqual(one["fitness"], 1 / 3)
        self.assertEqual(self.evaluate(points, finish, [0, 1, 2])["fitness"], 1)
        self.assertLess(self.evaluate(points, finish, [0, 1, 2], boundary=True)["fitness"], 0)
        for n in range(1, 8):
            self.assertLess(self.cfg["progress_weight"] * (2 * n - 1), 1)
