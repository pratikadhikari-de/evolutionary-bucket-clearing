"""Measure persistent worker scaling and verify noisy Webots repeatability."""

import argparse
from copy import deepcopy
import os
from pathlib import Path
import statistics
import sys
from threading import Event, Thread
from time import perf_counter

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bucket_robot.arena import CONFIG_PATH, load_config
from bucket_robot.evolution import initialize_population, random_streams
from bucket_robot.experiment import Evaluators, request, write_json


def resources(pids):
    """Sum current RSS and user/system CPU time for the worker process trees on Linux."""
    rss, cpu = 0, 0
    pending = list(pids)
    while pending:
        pid = pending.pop()
        directory = Path("/proc") / str(pid)
        try:
            stat = (directory / "stat").read_text().rsplit(")", 1)[1].split()
            descendants = (directory / "task" / str(pid) / "children").read_text().split()
        except (FileNotFoundError, ProcessLookupError):
            continue
        pending.extend(descendants)
        cpu += int(stat[11]) + int(stat[12])
        rss += int(stat[21])
    return rss * os.sysconf("SC_PAGE_SIZE"), cpu / os.sysconf("SC_CLK_TCK")


def comparable(row):
    """Strip only wall-clock timing fields from an episode before comparison."""
    return {key: value for key, value in row.items()
            if key not in {"camera_seconds", "episode_wall_seconds", "sensor_seconds", "policy_seconds"}}


def measure(count, directory, config_path, config, requests):
    """Run one batch after startup and log process resources and all episode results."""
    startup = perf_counter()
    with Evaluators(count, directory, config_path, config) as pool:
        pids = [worker.process.pid for worker in pool.workers]
        start = perf_counter()
        startup_seconds = start - startup
        _, initial_cpu = resources(pids)
        stop = Event()
        sampled_rss = []

        def sample_resources():
            """Record aggregate process-tree RSS until the episode batch completes."""
            while not stop.is_set():
                sampled_rss.append(resources(pids)[0])
                stop.wait(0.25)

        sampler = Thread(target=sample_resources)
        sampler.start()
        try:
            results = pool.run(requests)
        finally:
            stop.set()
            sampler.join()
        elapsed = perf_counter() - start
        _, final_cpu = resources(pids)
    total = sum(row["elapsed_simulated_seconds"] for row in results)
    return {"workers": count, "startup_seconds": startup_seconds, "batch_seconds": elapsed,
            "episodes_per_hour": len(results) * 3600 / elapsed,
            "sim_seconds_per_wall_second": total / elapsed,
            "median_episode_seconds": statistics.median(row["episode_wall_seconds"] for row in results),
            "tree_peak_sampled_rss_bytes": max(sampled_rss), "tree_cpu_seconds": final_cpu - initial_cpu,
            "policy_seconds": sum(row["policy_seconds"] for row in results),
            "camera_feature_seconds": sum(row["camera_seconds"] for row in results),
            "sensor_seconds": sum(row["sensor_seconds"] for row in results),
            "episode_records": results}


def main():
    """Replay the same full-layout workload at each requested parallelism level."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=CONFIG_PATH)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, nargs="+", default=[1, 2, 4, 6, 8])
    args = parser.parse_args()
    config = load_config(args.config)
    args.output.mkdir(parents=True, exist_ok=False)
    population = initialize_population(config["ann"], 8, random_streams(302)[0])
    witness = request("full", population[0], 4000001, 4000101, trace=True)
    diverse = [request("full", genes, 4000002 + i, 4000102 + i)
               for i, genes in enumerate(population)]
    width = max(args.workers)
    requests = [deepcopy(witness) for _ in range(width)] + diverse + [deepcopy(witness) for _ in range(width)]
    serial = None
    for count in args.workers:
        result = measure(count, args.output / f"workers-{count}", args.config, config, requests)
        rows = [comparable(row) for row in result["episode_records"]]
        witness_indices = [*range(width), *range(len(rows) - width, len(rows))]
        result["witness_exact_matches"] = sum(rows[i] == rows[0] for i in witness_indices)
        result["witness_repeats"] = len(witness_indices)
        if serial is None:
            serial = rows
        result["reference_exact_matches"] = sum(left == right for left, right in zip(serial, rows, strict=True))
        write_json(args.output / f"workers-{count}.json", result)
        print(f"{count} workers: {result['episodes_per_hour']:.0f} episodes/h, "
              f"median episode {result['median_episode_seconds']:.2f} s, "
              f"{result['tree_peak_sampled_rss_bytes'] / 2**30:.2f} GiB RSS, "
              f"{result['reference_exact_matches']}/{len(rows)} exact reference matches", flush=True)


if __name__ == "__main__":
    main()
