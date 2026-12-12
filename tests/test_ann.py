"""Verify genome indexing and the numerical observation-to-wheel mapping."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from bucket_robot.ann import Network, genome_length, load_genome, save_genome
from bucket_robot.arena import load_config


class ANNTest(unittest.TestCase):
    """Cover dimensions, one hand-computed pass and saved-genome inference."""

    def test_default_genome_and_sensor_order(self):
        """Check the default layout, including left and right wheel rows."""
        cfg = load_config()
        shape = cfg["ann"]["shape"]
        self.assertEqual(genome_length(shape), 130)
        self.assertEqual(cfg["sensors"]["proximity_names"], [f"ps{i}" for i in range(8)])
        self.assertEqual(cfg["sensors"]["light_names"], ["ls7", "ls0"])
        g = np.zeros(130)
        g[10:13] = [1, 2, 3]
        g[104] = -0.5
        g[112] = 0.7
        g[120] = -0.4
        g[128] = 0.1
        network = Network(g, shape, [-5, 5], 6.28)
        self.assertEqual([x.shape for x in (network.w1, network.b1, network.w2, network.b2)],
                         [(8, 13), (8,), (2, 8), (2,)])
        observation = np.zeros(13)
        observation[10:13] = [0.2, 0.3, 0.4]
        hidden = np.tanh(0.2 + 0.6 + 1.2 - 0.5)
        expected = 6.28 * np.tanh([0.7 * hidden + 0.1, -0.4 * hidden])
        np.testing.assert_allclose(network(observation), expected, atol=1e-14)

    def test_round_trip_and_bounds(self):
        """Reproduce inference from a saved genome and reject invalid inputs."""
        shape = (13, 8, 2)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "genome.json"
            original = np.random.default_rng(42).uniform(-5, 5, 130)
            save_genome(path, original, shape)
            restored = load_genome(path, shape)
        network = Network(original, shape, (-5, 5), 6.28)
        replay = Network(restored, shape, (-5, 5), 6.28)
        observations = np.random.default_rng(2).random((20, 13))
        for sample in observations:
            np.testing.assert_array_equal(network(sample), replay(sample))
            self.assertLessEqual(np.max(abs(replay(sample))), 6.28)
        for invalid in [np.zeros(129), np.full(130, np.nan), np.full(130, 5.01)]:
            with self.assertRaises(ValueError):
                Network(invalid, shape, (-5, 5), 6.28)
