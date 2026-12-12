"""Run targeted physical regressions when a Webots installation is available."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from bucket_robot.worker import Worker


@unittest.skipUnless(os.environ.get("TEST_WEBOTS"), "Set TEST_WEBOTS=1 to run Webots")
class WebotsTest(unittest.TestCase):
    """Exercise reset, collection, noise and sensors in one persistent process."""

    def test_physical_reset_and_sensors(self):
        """Repeat a noisy push around a randomized episode in the same worker."""
        request = {"mode": "fixed", "policy": "straight-baseline", "environment_seed": 42,
                   "noise_seed": 2, "noise": True, "trace": True}
        with TemporaryDirectory() as path, Worker(Path(path) / "webots.log") as worker:
            first = worker.evaluate(request)
            away = worker.evaluate(dict(request, mode="single", policy="stop", noise=False))
            facing = worker.evaluate(dict(request, mode="single", policy="stop",
                                          noise=False, environment_seed=9))
            boundary = worker.evaluate(dict(request, mode="single", noise=False,
                                            environment_seed=246))
            last = worker.evaluate(request)
        for result in (first, last):
            self.assertTrue(result["complete"])
            self.assertEqual(result["removed_buckets"], 1)
            self.assertFalse(result["boundary_violation"])
            self.assertEqual(result["collections"][0]["side"], "east")
        self.assertEqual(first["collections"], last["collections"])
        np.testing.assert_allclose(first["final_bucket_xy"], last["final_bucket_xy"], atol=1e-6)
        np.testing.assert_allclose(first["trajectory"][0]["observation"],
                                   last["trajectory"][0]["observation"], atol=1e-4)
        self.assertGreater(first["trajectory"][0]["clean"][11], 0.5)
        self.assertGreater(max(facing["trajectory"][0]["clean"][8:10]),
                           max(away["trajectory"][0]["clean"][8:10]) + 0.05)
        self.assertEqual(boundary["termination"], "boundary")
        self.assertFalse(boundary["complete"])


if __name__ == "__main__":
    unittest.main()
