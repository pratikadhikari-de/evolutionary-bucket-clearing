"""Freeze validation champions, then evaluate them on the untouched layout split."""

import argparse
from datetime import datetime, timezone
import gzip
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bucket_robot.ann import load_genome
from bucket_robot.arena import load_config
from bucket_robot.evolution import ranking
from bucket_robot.experiment import Evaluators, genome_id, request, write_json


def freeze(study, output, config, *, allow_partial=False):
    """Assign validation-only winners and preserve the original frozen selection."""
    path = output / "frozen.json"
    snapshot = output / "config.json"
    if path.exists():
        if load_config(snapshot) != config:
            raise ValueError("Held-out evaluation config must match the frozen study")
        return load_config(path)
    jobs = load_config(study / "study-plan.json")["jobs"]
    expected = {(variant, seed) for variant in ("mutation", "crossover")
                for seed in config["evolution"]["evolution_seeds"]}
    if len(jobs) != len(expected) or {(job["variant"], job["seed"]) for job in jobs} != expected:
        raise ValueError("Held-out evaluation requires the complete paired study")
    champions, incomplete = [], []
    for job in jobs:
        run = study / job["run"]
        checkpoints = sorted((run / "generations").glob("*.json"))
        if allow_partial and not checkpoints:
            incomplete.append(job["run"])
            continue
        manifest = load_config(run / "manifest.json")
        n = len(manifest["plan"]["generations"])
        if (manifest["plan"]["validation_mode"] != "full"
                or manifest["plan"]["config"] != config
                or manifest["plan"]["evolution_seed"] != job["seed"]
                or manifest["plan"]["variant"] != job["variant"]):
            raise ValueError(f"{run} does not match the full-validation study plan")
        complete = len(checkpoints) == n and (run / "selection.json").exists()
        if complete:
            selected = load_config(run / "selection.json")
            genes = load_genome(run / "best-genome.json", config["ann"]["shape"])
            generation = selected["generation"]
        elif allow_partial:
            incomplete.append(job["run"])
            selected = load_config(checkpoints[-1])["champion"]
            if selected is None:
                continue
            genes, generation = selected["genes"], selected["index"]
        else:
            raise ValueError(f"{run} has no complete validation-selected result")
        if genome_id(genes) != selected["genome_id"]:
            raise ValueError(f"Selected genome hash mismatch in {run}")
        champions.append({**job, "generation": generation, "training_run_complete": complete,
                          "genome_id": genome_id(genes), "validation": selected["validation"], "genes": genes})
    winners = [max((entry for entry in champions if entry["variant"] == variant),
                   key=lambda entry: (entry["training_run_complete"], ranking(entry["validation"])))
               for variant in ["mutation", "crossover"] if any(entry["variant"] == variant for entry in champions)]
    if not winners:
        raise ValueError("No complete validation panel is available to freeze")
    overall = max(winners, key=lambda entry: ranking(entry["validation"]))
    cfg = config["evolution"]
    base = cfg["held_out_seed_base"]
    pairs = [[base + index + 1, base + 1001 + index] for index in range(cfg["held_out_count"])]
    plan = {"primary": [entry["run"] for entry in winners], "demo_candidate": overall["run"],
            "incomplete_at_freeze": incomplete,
            "controllers": champions if cfg["held_out_eval_all_champions"] else winners, "pairs": pairs}
    write_json(snapshot, config)
    write_json(path, {**plan, "frozen_utc": datetime.now(timezone.utc).isoformat()})
    return plan


def write_episode(path, episode):
    """Persist a compressed, complete per-episode JSON before continuing."""
    payload = (json.dumps(episode, allow_nan=False, separators=(",", ":")) + "\n").encode()
    with NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        try:
            handle.write(gzip.compress(payload, mtime=0))
            handle.flush()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def index_episodes(output, tasks):
    """Refresh the metrics index from the already saved held-out records."""
    metrics = []
    for path, _, _, _ in tasks:
        if path.exists():
            with gzip.open(path, "rt", encoding="utf-8") as handle:
                row = json.load(handle)
            row.pop("trajectory", None)
            row["trajectory_file"] = path.relative_to(output).as_posix()
            metrics.append(row)
    write_json(output / "metrics.json", metrics)


def main():
    """Save each unseen episode plus a compact metrics index."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--freeze-only", action="store_true")
    parser.add_argument("--allow-partial", action="store_true",
                        help="freeze available validation candidates when planned runs are incomplete")
    args = parser.parse_args()
    config = load_config(args.study / "config.json")
    args.output.mkdir(parents=True, exist_ok=True)
    plan = freeze(args.study, args.output, config, allow_partial=args.allow_partial)
    if args.freeze_only:
        print(f"Frozen validation selections and {len(plan['pairs'])} held-out pairs in {args.output}")
        return
    episodes = args.output / "episodes"
    episodes.mkdir(exist_ok=True)
    tasks = [(episodes / f"{entry['run']}-{env}.json.gz", entry, env, noise)
             for entry in plan["controllers"] for env, noise in plan["pairs"]]
    pending = [task for task in tasks if not task[0].exists()]
    if pending:
        with Evaluators(args.workers, args.output / "workers", args.output / "config.json", config,
                        retain_timeouts=True) as pool:
            for index in range(0, len(pending), args.workers):
                group = pending[index:index + args.workers]
                raw = pool.run([request("full", entry["genes"], env, noise, trace=True)
                                for _, entry, env, noise in group])
                for row, (path, entry, env, _) in zip(raw, group, strict=True):
                    row.update(split="test", run=entry["run"], evolution_seed=entry["seed"],
                               variant=entry["variant"], genome_id=entry["genome_id"],
                               primary=entry["run"] in plan["primary"])
                    write_episode(path, row)
                    result = (row["infrastructure_error"] if "infrastructure_error" in row else
                              f"{row['removed_buckets']}/{row['initial_buckets']} {row['termination']}")
                    print(f"{entry['run']} layout {env}: {result}", flush=True)
                index_episodes(args.output, tasks)
    index_episodes(args.output, tasks)


if __name__ == "__main__":
    main()
