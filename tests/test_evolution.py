"""Verify exact ranking, paired schedules and stable real-valued operators."""

from argparse import Namespace
import contextlib
from io import StringIO
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

import numpy as np

from bucket_robot.arena import load_config
from bucket_robot.evolution import initialize_population, next_population, random_streams, ranking
from bucket_robot.experiment import Evaluators
from scripts.train import plan_run


class EvolutionTest(unittest.TestCase):
    """Test policy selection independently of Webots timing."""

    def test_safety_and_genuine_collection_dominate(self):
        """Check exact mixed-size ordering and worst possible shaping."""
        def episode(removed, count, progress=0, boundary=False):
            """Construct minimal telemetry for population ranking."""
            return {"removed_buckets": removed, "initial_buckets": count,
                    "remaining_progress": progress, "boundary_violation": boundary}

        stationary = [episode(0, 3), episode(0, 7)]
        unsafe = [episode(3, 3), episode(7, 7, boundary=True)]
        better = [episode(1, 3, -1), episode(0, 7, -1)]
        worse = [episode(0, 3, 1), episode(2, 7, 1)]
        self.assertGreater(ranking(stationary), ranking(unsafe))
        self.assertGreater(ranking(better), ranking(worse))
        self.assertEqual(ranking([episode(1, 3), episode(2, 6)]),
                         ranking([episode(2, 6), episode(1, 3)]))

    def test_reproduction_and_checkpoint_rng(self):
        """Check deterministic initialization, arithmetic mixing and bounded mutation."""
        cfg = load_config()
        init, operator, _ = random_streams(20)
        again, _, _ = random_streams(20)
        population = initialize_population(cfg["ann"], 8, init)
        np.testing.assert_array_equal(population, initialize_population(cfg["ann"], 8, again))
        ranks = list(range(8))
        settings = dict(cfg["evolution"], mutation_probability=0, crossover_probability=1)
        state = operator.bit_generator.state
        bounds = cfg["ann"]["gene_bounds"]
        offspring = next_population(population, ranks, settings, bounds, operator)
        np.testing.assert_array_equal(offspring[0], population[-1])
        self.assertTrue(any(not np.any(np.all(population == child, axis=1)) for child in offspring[1:]))
        for child in offspring[1:]:
            self.assertTrue(any(np.allclose(child, a)
                or (0 <= (alpha := (child[0] - b[0]) / (a[0] - b[0])) <= 1
                    and np.allclose(child, alpha * a + (1 - alpha) * b))
                for a in population for b in population if a[0] != b[0]))
        operator.bit_generator.state = state
        np.testing.assert_array_equal(offspring,
                                     next_population(population, ranks, settings, bounds, operator))
        settings.update(crossover_probability=0, mutation_probability=1, mutation_sigma=100)
        mutated = next_population(population, ranks, settings, bounds, operator)
        self.assertTrue(np.all((mutated >= bounds[0]) & (mutated <= bounds[1])))
        self.assertTrue(np.any(np.abs(mutated[1:]) == bounds[1]))
        np.testing.assert_array_equal(mutated[0], population[-1])

    def test_training_schedules_are_paired_and_disjoint(self):
        """Topology of seeds is fixed in advance across both final variants."""
        config = load_config()
        args = Namespace(population=None, episodes=None, sigma=None, curriculum=None,
                         seed=23, variant="mutation", workers=1, validation_mode="full")
        mutation = plan_run(args, config, random_streams(args.seed)[2])
        args.variant = "crossover"
        crossover = plan_run(args, config, random_streams(args.seed)[2])
        self.assertEqual(mutation["generations"], crossover["generations"])
        self.assertEqual(mutation["settings"]["crossover_probability"], 0)
        self.assertEqual(crossover["settings"]["crossover_probability"], 0.5)
        seeds = {seed for generation in mutation["generations"] for pair in generation["pairs"]
                 for seed in pair}
        self.assertEqual(len(seeds), 2 * len(mutation["generations"]) * config["evolution"]["episodes_per_genome"])
        self.assertTrue(seeds.isdisjoint(seed for pair in config["evolution"]["validation_pairs"] for seed in pair))
        self.assertLess(max(seeds), config["evolution"]["held_out_seed_base"])

    def test_incomplete_pairs_cannot_reproduce(self):
        """Never select a genome whose simulator timeout prevented a paired measurement."""
        conf = load_config()
        init, operator, _ = random_streams(20)
        population = initialize_population(conf["ann"], 8, init)
        settings = dict(conf["evolution"], mutation_probability=0, crossover_probability=0)
        offspring = next_population(population, [None, None, 1, None, None, None, None, None],
                                    settings, conf["ann"]["gene_bounds"], operator)
        np.testing.assert_array_equal(offspring, np.broadcast_to(population[2], population.shape))

    def test_worker_timeout_reuses_identical_episode_once(self):
        """Replace only the failed worker and preserve all inputs on retry."""
        config = load_config()
        pool = Evaluators(1, Path("/tmp"), Path("test-config.json"), config)
        original = Mock(log=Path("worker-00.log"), config_path=Path("test-config.json"))
        original.evaluate.side_effect = TimeoutError
        pool.workers[0] = original
        episode = {"mode": "full", "environment_seed": 1, "noise_seed": 2}
        with patch("bucket_robot.experiment.Worker") as instantiate:
            with patch.object(pool, "close_worker") as close:
                with contextlib.redirect_stderr(StringIO()) as log:
                    replacement = instantiate.return_value
                    replacement.evaluate.return_value = {"removed_buckets": 1}
                    result = pool.evaluate(0, episode)
        self.assertIn("environment=1 noise=2", log.getvalue())
        close.assert_called_once()
        self.assertEqual(close.call_args.args[0], 0)
        instantiate.assert_called_once_with(Path("worker-00-retry.log"), config_path=original.config_path)
        original.evaluate.assert_called_once_with(episode)
        replacement.evaluate.assert_called_once_with(episode)
        self.assertIs(pool.workers[0], replacement)
        self.assertEqual(result, {"removed_buckets": 1, "worker_retries": 1})
