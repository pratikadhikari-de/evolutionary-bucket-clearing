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


def freeze(study, output, config):
    """Verify all ten runs, assign validation-only winners and snapshot their genes."""
    jobs = load_config(study / "study-plan.json")["jobs"]
    champions = []
    for job in jobs:
        run = study / job["run"]
        manifest = load_config(run / "manifest.json")
        n = len(manifest["plan"]["generations"])
        if (len(list((run / "generations").glob("*.json"))) != n
                or manifest["plan"]["validation_mode"] != "full"
                or manifest["plan"]["config"] != config):
            raise ValueError(f"{run} is not a complete full-validation study run")
        selected = load_config(run / "selection.json")
        genes = load_genome(run / "best-genome.json", config["ann"]["shape"])
        if genome_id(genes) != selected["genome_id"]:
            raise ValueError(f"Selected genome hash mismatch in {run}")
        champions.append({**job, "generation": selected["generation"], "genome_id": genome_id(genes),
                          "validation": selected["validation"], "genes": genes})
    winners = [max((entry for entry in champions if entry["variant"] == variant),
                   key=lambda entry: ranking(entry["validation"]))
               for variant in ["mutation", "crossover"]]
    overall = max(winners, key=lambda entry: ranking(entry["validation"]))
    cfg = config["evolution"]
    base = cfg["held_out_seed_base"]
    pairs = [[base + index + 1, base + 1001 + index] for index in range(cfg["held_out_count"])]
    plan = {"primary": [entry["run"] for entry in winners], "demo_candidate": overall["run"],
            "controllers": champions if cfg["held_out_eval_all_champions"] else winners, "pairs": pairs}
    path = output / "frozen.json"
    if path.exists():
        existing = load_config(path)
        if any(existing[key] != value for key, value in plan.items()):
            raise ValueError("Held-out evaluation is frozen and its selected controllers cannot be replaced")
    else:
        write_json(path, {**plan, "frozen_utc": datetime.now(timezone.utc).isoformat()})
        write_json(output / "config.json", config)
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


def main():
    """Save each unseen episode plus a compact metrics index."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, required=True)
    args = parser.parse_args()
    config = load_config(args.study / "config.json")
    args.output.mkdir(parents=True, exist_ok=True)
    plan = freeze(args.study, args.output, config)
    episodes = args.output / "episodes"
    episodes.mkdir(exist_ok=True)
    tasks = [(episodes / f"{entry['run']}-{env}.json.gz", entry, env, noise)
             for entry in plan["controllers"] for env, noise in plan["pairs"]]
    pending = [task for task in tasks if not task[0].exists()]
    if pending:
        with Evaluators(args.workers, args.output / "workers", args.output / "config.json", config) as pool:
            for index in range(0, len(pending), 2 * args.workers):
                group = pending[index:index + 2 * args.workers]
                raw = pool.run([request("full", entry["genes"], env, noise, trace=True)
                                for _, entry, env, noise in group])
                for row, (path, entry, env, _) in zip(raw, group, strict=True):
                    row.update(split="test", run=entry["run"], evolution_seed=entry["seed"],
                               variant=entry["variant"], genome_id=entry["genome_id"],
                               primary=entry["run"] in plan["primary"])
                    write_episode(path, row)
                    print(f"{entry['run']} layout {env}: {row['removed_buckets']}/{row['initial_buckets']} "
                          f"{row['termination']}", flush=True)
    metrics = []
    for path, _, _, _ in tasks:
        with gzip.open(path, "rt", encoding="utf-8") as handle:
            row = json.load(handle)
        row.pop("trajectory")
        row["trajectory_file"] = path.relative_to(args.output).as_posix()
        metrics.append(row)
    write_json(args.output / "metrics.json", metrics)


if __name__ == "__main__":
    main()
