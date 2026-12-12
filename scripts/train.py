"""Train a seeded curriculum with actual Webots physics and resumable generations."""

import argparse
from copy import deepcopy
from datetime import datetime, timezone
import fcntl
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bucket_robot.arena import CONFIG_PATH, ROOT, load_config
from bucket_robot.evolution import initialize_population, next_population, random_streams, ranking
from bucket_robot.experiment import Evaluators, genome_id, request, write_json


def parse_stage(value):
    """Parse a mode and positive generation count, for example fixed:2."""
    mode, separator, count = value.partition(":")
    if not separator or mode not in {"fixed", "single", "full"} or not count.isdecimal() or int(count) < 1:
        raise argparse.ArgumentTypeError("Expected fixed:N, single:N or full:N with N >= 1")
    return [mode, int(count)]


def options():
    """Read run identity and optional documented pilot overrides."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=CONFIG_PATH)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--variant", choices=["mutation", "crossover"], required=True)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--population", type=int)
    parser.add_argument("--episodes", type=int)
    parser.add_argument("--sigma", type=float)
    parser.add_argument("--curriculum", type=parse_stage, nargs="+")
    parser.add_argument("--validation-mode", choices=["fixed", "single", "full"], default="full")
    parser.add_argument("--stop-after", type=int)
    parser.add_argument("--resume", action="store_true")
    return parser.parse_args()


def plan_run(args, config, layout_rng):
    """Precompute paired training seeds from a namespace disjoint from validation and test."""
    settings = deepcopy(config["evolution"])
    for field, value in (("population", args.population), ("episodes_per_genome", args.episodes),
                         ("mutation_sigma", args.sigma), ("curriculum", args.curriculum)):
        if value is not None:
            settings[field] = value
    settings["crossover_probability"] *= args.variant == "crossover"
    if (args.workers < 1 or settings["episodes_per_genome"] < 1
            or settings["population"] < settings["tournament_size"]
            or not np.isfinite(settings["mutation_sigma"]) or settings["mutation_sigma"] < 0):
        raise ValueError("Invalid worker count, population, episode count or mutation scale")
    modes = [mode for mode, count in settings["curriculum"] for _ in range(count)]
    n = len(modes) * settings["episodes_per_genome"]
    pairs = zip(layout_rng.choice(999999, n, replace=False) + 1,
                layout_rng.choice(999999, n, replace=False) + 1000001, strict=True)
    schedule = iter([[int(env), int(noise)] for env, noise in pairs])
    return {"version": 1, "evolution_seed": args.seed, "variant": args.variant,
            "settings": settings, "config": config, "validation_mode": args.validation_mode,
            "generations": [{"mode": mode, "pairs": [next(schedule)
                             for _ in range(settings["episodes_per_genome"])]} for mode in modes]}


def run_generation(pool, plan, index, population, operator_rng, previous):
    """Evaluate every member, validate the winner and build the next generation."""
    training = plan["generations"][index]
    settings, ann = plan["settings"], plan["config"]["ann"]
    episode_count = settings["episodes_per_genome"]
    ids = [genome_id(genes) for genes in population]
    requests = [request(training["mode"], genes, env, noise)
                for genes in population for env, noise in training["pairs"]]
    episodes = pool.run(requests)
    for slot, episode in enumerate(episodes):
        member = slot // episode_count
        episode.update(member=member, genome_id=ids[member], generation=index,
                       evolution_seed=plan["evolution_seed"], split="training")
    members = [episodes[start:start + episode_count]
               for start in range(0, len(episodes), episode_count)]
    eligible = [index for index, group in enumerate(members)
                if all("infrastructure_error" not in row for row in group)]
    if not eligible:
        raise RuntimeError("No candidate has a complete paired training measurement")
    ranks = [ranking(group) if index in eligible else None for index, group in enumerate(members)]
    winner = max(eligible, key=ranks.__getitem__)
    validation = pool.run([request(plan["validation_mode"], population[winner], env, noise)
                           for env, noise in settings["validation_pairs"]])
    for episode in validation:
        episode.update(member=winner, genome_id=ids[winner], generation=index,
                       evolution_seed=plan["evolution_seed"], split="validation")
    validation_rank = (None if any("infrastructure_error" in row for row in validation)
                       else ranking(validation))
    if validation_rank is not None and (previous is None or validation_rank > ranking(previous["validation"])):
        previous = {"index": index, "genome_id": ids[winner], "genes": population[winner].tolist(),
                    "validation": validation}
    member_fitness = {index: float(np.mean([row["fitness"] for row in members[index]]))
                      for index in eligible}
    statistics = {"mean_fitness": float(np.mean(list(member_fitness.values()))),
                  "best_fitness": max(member_fitness.values()),
                  "selected_fitness": member_fitness[winner], "selected_member": winner,
                  "selected_removal": float(ranks[winner][1]),
                  "population_removal": float(np.mean([float(ranks[i][1]) for i in eligible])),
                  "eligible_members": len(eligible),
                  "validation_removal": float(validation_rank[1]) if validation_rank is not None else None,
                  "validation_fitness": (float(np.mean([row["fitness"] for row in validation]))
                                         if validation_rank is not None else None)}
    offspring = next_population(population, ranks, settings, ann["gene_bounds"], operator_rng)
    return {"index": index, "mode": training["mode"], "population": population.tolist(),
            "genome_ids": ids, "episodes": episodes, "validation": validation, "stats": statistics,
            "champion": previous, "next_population": offspring.tolist(),
            "rng": operator_rng.bit_generator.state}


def source_provenance():
    """Record Git provenance when available and support a standalone source archive."""
    git = ["git", "-C", str(ROOT)]
    if not (ROOT / ".git").exists():
        return {"git_revision": None, "source_modified": None}
    return {"git_revision": subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip(),
            "source_modified": bool(subprocess.check_output(
                [*git, "status", "--porcelain", "--untracked-files=normal", "--",
                 "src", "scripts", "controllers", "configs", "protos"], text=True).strip())}


def train(args, directory):
    """Run or resume an output directory while holding its exclusive lock."""
    initial, operator, layouts = random_streams(args.seed)
    source = load_config(args.config)
    plan = plan_run(args, source, layouts)
    manifest_path = directory / "manifest.json"
    configuration = directory / "config.json"
    if args.resume:
        manifest = load_config(manifest_path)
        if manifest["plan"] != plan or load_config(configuration) != source:
            raise ValueError("Resume must use the original run settings and simulation configuration")
    else:
        if manifest_path.exists():
            raise FileExistsError("Output is already a run. Use --resume with its original settings")
        manifest = {"plan": plan, **source_provenance(),
            "started_utc": datetime.now(timezone.utc).isoformat(),
            "initial_workers": args.workers, "webots_release": "R2025a",
            "python": sys.version.split()[0], "numpy": np.__version__}
        write_json(configuration, source)
        write_json(manifest_path, manifest)
    checkpoint_dir = directory / "generations"
    checkpoint_dir.mkdir(exist_ok=True)
    checkpoints = sorted(checkpoint_dir.glob("*.json"))
    if checkpoints:
        last = load_config(checkpoints[-1])
        population = np.asarray(last["next_population"])
        operator.bit_generator.state = last["rng"]
        start, champion = last["index"] + 1, last["champion"]
    else:
        population = initialize_population(source["ann"], plan["settings"]["population"], initial)
        start, champion = 0, None
    stop = len(plan["generations"])
    if args.stop_after is not None:
        stop = min(stop, args.stop_after)
    if start < stop:
        session = perf_counter()
        logs = directory / f"workers-from-{start:03}"
        with Evaluators(args.workers, logs, configuration, source, retain_timeouts=True) as pool:
            ready = perf_counter()
            for index in range(start, stop):
                begin = perf_counter()
                record = run_generation(pool, plan, index, population, operator, champion)
                record["wall_seconds"] = perf_counter() - begin
                record["startup_seconds"] = ready - session if index == start else 0
                record["workers"] = args.workers
                write_json(checkpoint_dir / f"{index:03}.json", record)
                population, champion = np.asarray(record["next_population"]), record["champion"]
                print(f"{index:02} {record['mode']:6} max F={record['stats']['best_fitness']:.4f} "
                      f"selected R={record['stats']['selected_removal']:.3f} "
                      f"validation R={record['stats']['validation_removal']} "
                      f"{record['wall_seconds']:.2f}s", flush=True)
    if champion is not None:
        write_json(directory / "best-genome.json", {"architecture": source["ann"]["shape"],
                   "version": 1, "genome": champion["genes"]})
        write_json(directory / "selection.json", {"generation": champion["index"],
                   "genome_id": champion["genome_id"], "validation": champion["validation"]})


def main():
    """Create the run directory and prevent concurrent writers to its checkpoints."""
    args = options()
    directory = args.output.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "run.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        train(args, directory)


if __name__ == "__main__":
    main()
