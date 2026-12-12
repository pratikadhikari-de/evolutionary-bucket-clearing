"""Evaluate real Webots episodes in a persistent, isolated process pool."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np

from .fitness import DistanceField, score_episode
from .worker import Worker


def write_json(path, value):
    """Atomically publish a complete evidence or checkpoint file."""
    path = Path(path)
    with NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as handle:
        temporary = Path(handle.name)
        try:
            json.dump(value, handle, allow_nan=False, separators=(",", ":"))
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def genome_id(genes):
    """Hash ordered float64 weights using little-endian bytes on any host."""
    return hashlib.sha256(np.asarray(genes, dtype="<f8").tobytes()).hexdigest()


def request(mode, genes, environment_seed, noise_seed, trace=False):
    """Build the same sensor-only episode request for training and evaluation."""
    return {"mode": mode, "policy": "ann", "genome": np.asarray(genes).tolist(),
            "environment_seed": environment_seed, "noise_seed": noise_seed,
            "noise": True, "trace": trace}


class Evaluators:
    """Assign fixed-order batches to one serial queue per Webots instance."""

    def __init__(self, count, directory, config_path, config):
        """Construct host-only score geometry once per training process."""
        self.settings = config["fitness"]
        self.distance = DistanceField(config["simulation"], self.settings["spacing_m"])
        self.stack = ExitStack()
        self.workers = [Worker(Path(directory) / f"worker-{index:02}.log", config_path=config_path)
                        for index in range(count)]

    def __enter__(self):
        """Open isolated workers and create a small dispatch thread pool."""
        with ExitStack() as opening:
            self.executor = opening.enter_context(ThreadPoolExecutor(max_workers=len(self.workers)))
            for worker in self.workers:
                opening.enter_context(worker)
            self.stack = opening.pop_all()
        return self

    def __exit__(self, *exc):
        """Release Webots processes even when one episode fails."""
        return self.stack.__exit__(*exc)

    def run(self, requests):
        """Return scored results in the input order regardless of run times."""
        def batch(worker, indices):
            """Query one worker sequentially and retain original task indices."""
            results = []
            for index in indices:
                result = worker.evaluate(requests[index])
                result["request"].pop("genome")
                result.update(score_episode(result, self.distance, self.settings))
                results.append((index, result))
            return results

        jobs = [self.executor.submit(batch, worker, range(slot, len(requests), len(self.workers)))
                for slot, worker in enumerate(self.workers) if slot < len(requests)]
        results = [None] * len(requests)
        for job in jobs:
            for index, result in job.result():
                results[index] = result
        return results
