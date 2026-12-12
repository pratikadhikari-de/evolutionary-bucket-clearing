"""Reproduce a population of real-valued policies with seeded variation."""

from fractions import Fraction

import numpy as np

from .ann import genome_length


def random_streams(seed):
    """Keep initial genes, operators and paired layout sampling independent."""
    return tuple(np.random.default_rng(child) for child in np.random.SeedSequence(seed).spawn(3))


def initialize_population(ann, count, rng):
    """Sample zero-centred genomes and clip to their permitted range."""
    return np.clip(rng.normal(0, ann["initial_sd"], (count, genome_length(ann["shape"]))),
                   *ann["gene_bounds"])


def ranking(episodes):
    """Prefer fewer violations, then exact mean removal, then net shaping."""
    return (-sum(row["boundary_violation"] for row in episodes),
            sum(Fraction(row["removed_buckets"], row["initial_buckets"])
                for row in episodes) / len(episodes),
            float(np.mean([row["remaining_progress"] for row in episodes])))


def next_population(population, ranks, settings, bounds, rng):
    """Reproduce candidates with complete measurements, filling the original population size."""
    eligible = [index for index, rank in enumerate(ranks) if rank is not None]
    if not eligible:
        raise ValueError("No complete candidate rank is available")
    order = sorted(eligible, key=ranks.__getitem__, reverse=True)

    def parent():
        """Return the strongest of distinct, randomly sampled candidates."""
        candidates = rng.choice(eligible, min(len(eligible), settings["tournament_size"]), replace=False)
        return population[max(candidates, key=ranks.__getitem__)]

    children = [population[index].copy() for index in order[:settings["elites"]]]
    for _ in range(len(children), len(population)):
        child = parent().copy()
        if settings["crossover_probability"] and rng.random() < settings["crossover_probability"]:
            alpha = rng.random()
            child = alpha * child + (1 - alpha) * parent()
        mask = rng.random(len(child)) < settings["mutation_probability"]
        child[mask] += rng.normal(0, settings["mutation_sigma"], mask.sum())
        children.append(np.clip(child, *bounds))
    return np.stack(children)
