"""Evaluate real Webots episodes in a persistent, isolated process pool."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from functools import partial
import hashlib
import json
import os
from pathlib import Path
import sys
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

    def __init__(self, count, directory, config_path, config, *, retain_timeouts=False):
        """Construct host-only score geometry once per training process."""
        self.settings = config["fitness"]
        self.retain_timeouts = retain_timeouts
        self.distance = DistanceField(config["simulation"], self.settings["spacing_m"])
        self.stack = ExitStack()
        self.workers = [Worker(Path(directory) / f"worker-{index:02}.log", config_path=config_path)
                        for index in range(count)]

    def __enter__(self):
        """Open isolated workers and create a small dispatch thread pool."""
        with ExitStack() as opening:
            for slot, worker in enumerate(self.workers):
                worker.__enter__()
                opening.push(partial(self.close_worker, slot))
            self.executor = opening.enter_context(ThreadPoolExecutor(max_workers=len(self.workers)))
            self.stack = opening.pop_all()
        return self

    def close_worker(self, slot, *exc):
        """Close the current Webots process assigned to one worker slot."""
        self.workers[slot].__exit__(*exc)

    def __exit__(self, *exc):
        """Release Webots processes even when one episode fails."""
        return self.stack.__exit__(*exc)

    def evaluate(self, slot, episode):
        """Retry one timed-out episode from its original seeds on a fresh Webots process."""
        worker = self.workers[slot]
        try:
            return worker.evaluate(episode)
        except TimeoutError:
            print(f"Webots timeout in {worker.log} for {episode['mode']} "
                  f"environment={episode['environment_seed']} noise={episode['noise_seed']}; "
                  "retrying once with a fresh process", file=sys.stderr, flush=True)
            self.close_worker(slot, *sys.exc_info())
        log = worker.log.with_name(f"{worker.log.stem}-retry.log")
        fresh = Worker(log, config_path=worker.config_path)
        self.workers[slot] = fresh
        fresh.__enter__()
        result = fresh.evaluate(episode)
        result["worker_retries"] = 1
        return result

    def run(self, requests):
        """Return scored results in the input order regardless of run times."""
        def batch(slot, indices):
            """Query one worker sequentially and retain original task indices."""
            results = []
            for index in indices:
                episode = requests[index]
                try:
                    result = self.evaluate(slot, episode)
                except TimeoutError:
                    if not self.retain_timeouts:
                        raise
                    worker = self.workers[slot]
                    self.close_worker(slot, *sys.exc_info())
                    print(f"Webots failed twice for {episode['mode']} "
                          f"environment={episode['environment_seed']} noise={episode['noise_seed']}; "
                          "recording a missing measurement", file=sys.stderr, flush=True)
                    result = {"infrastructure_error": "worker_socket_timeout_after_retry",
                              "request": {key: value for key, value in episode.items() if key != "genome"}}
                    replacement = Worker(worker.log.with_name(f"worker-{slot:02}-after-{index:03}.log"),
                                         config_path=worker.config_path)
                    self.workers[slot] = replacement
                    replacement.__enter__()
                else:
                    result["request"].pop("genome")
                    result.update(score_episode(result, self.distance, self.settings))
                results.append((index, result))
            return results

        jobs = [self.executor.submit(batch, slot, range(slot, len(requests), len(self.workers)))
                for slot in range(min(len(self.workers), len(requests)))]
        results = [None] * len(requests)
        for job in jobs:
            for index, result in job.result():
                results[index] = result
        return results
