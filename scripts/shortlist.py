"""Screen saved offspring on new full layouts, independently of the original freeze."""

import argparse
from datetime import datetime, timezone
import gzip
import json
from math import dist
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bucket_robot.ann import save_genome
from bucket_robot.arena import load_config
from bucket_robot.experiment import Evaluators, genome_id, request, write_json
sys.path.insert(0, str(Path(__file__).resolve().parent))
from held_out import write_episode


def candidates(root):
    """Take four distinct offspring per task using safe training outcomes only."""
    pool = []
    for study, mode in [("final", "full"), ("tuning", "fixed")]:
        choices = {}
        for folder in sorted((root / study).glob("*/generations")):
            if study == "final" and not (folder.parent / "selection.json").exists():
                continue
            initial = load_config(folder / "000.json")
            for path in sorted(folder.glob("*.json"))[1:]:
                gen = load_config(path)
                if gen["mode"] != mode:
                    continue
                for member, genes in enumerate(gen["population"]):
                    key = genome_id(genes)
                    if key in initial["genome_ids"]:
                        continue
                    rows = [r for r in gen["episodes"] if r["member"] == member]
                    if any("infrastructure_error" in r or r["boundary_violation"] for r in rows):
                        continue
                    score = [sum(r["percentage_removed"] for r in rows),
                             sum(r["remaining_progress"] for r in rows),
                             sum(dist(r["layout"]["robot_xy"], r["final_robot_xy"]) for r in rows)]
                    if key not in choices or score > choices[key]["training"]:
                        choices[key] = dict(source=str(path.relative_to(root)), member=member,
                                            genome_id=key, training=score, genes=genes)
        pool.extend(sorted(choices.values(), key=lambda c: c["training"], reverse=True)[:4])
    return pool


def compact_spin(trace):
    """Apply the same opposite-command and footprint criterion as in the original study."""
    xy = [s["robot_xy"] for s in trace]
    wheels = [s["wheels"] for s in trace if "wheels" in s]
    return (sum(a*b < 0 for a, b in wheels) >= 0.8 * len(wheels)
            and dist(list(map(min, zip(*xy))), list(map(max, zip(*xy)))) <= 0.15)


def panel(pool, directory, entries, pairs, split):
    """Store every raw trajectory and separate simulator errors from physical outcomes."""
    table = []
    jobs = [(directory / f"{split}-{i}-{env}.json.gz", i, e, env, noise)
            for env, noise in pairs for i, e in entries]
    for start in range(0, len(jobs), len(pool.workers)):
        batch = jobs[start:start + len(pool.workers)]
        pending = [job for job in batch if not job[0].exists()]
        if pending:
            results = pool.run([request("full", e["genes"], env, noise, trace=True)
                                for _, _, e, env, noise in pending])
            for (path, _, entry, _, _), row in zip(pending, results, strict=True):
                row.update(genome_id=entry["genome_id"], split=split)
                if "infrastructure_error" not in row:
                    row["compact_spin"] = compact_spin(row["trajectory"])
                write_episode(path, row)
        for path, i, entry, env, noise in batch:
            with gzip.open(path, "rt") as handle:
                row = json.load(handle)
            if (row["genome_id"] != entry["genome_id"] or row["request"]["noise_seed"] != noise
                    or row["request"]["environment_seed"] != env):
                raise ValueError(f"Stale record at {path}")
            row.pop("trajectory", None)
            table.append(dict(row, candidate=i, file=path.name))
        write_json(directory / f"{split}.json", table)
        print(split, "saved", len(table), flush=True)
    return table


def select(rows, count):
    """Require a complete safe panel. Prefer removal, then fewer spins and net progress."""
    ranks = {}
    for i in {row["candidate"] for row in rows}:
        group = [r for r in rows if r["candidate"] == i and not r.get("infrastructure_error")
                 and not r["boundary_violation"]]
        if len(group) == count:
            ranks[i] = (sum(r["percentage_removed"] for r in group),
                        -sum(r["compact_spin"] for r in group),
                        sum(r["remaining_progress"] for r in group))
    return max(ranks, key=ranks.get, default=None)


def main():
    """Lock a training shortlist before validation and freeze one winner before testing."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path("results"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--plan-only", action="store_true")
    args = parser.parse_args()
    out = args.output
    out.mkdir(exist_ok=True, parents=True)
    config = args.results / "deadline-config.json"
    cfg = load_config(config)
    if not (out / "plan.json").exists():
        write_json(out / "plan.json", dict(candidates=candidates(args.results),
                   validation=[[4000001+i, 4001001+i] for i in range(5)],
                   test=[[4100001+i, 4101001+i] for i in range(8)]))
    plan = load_config(out / "plan.json")
    entries = list(enumerate(plan["candidates"]))
    if args.plan_only:
        print(len(entries), "candidates")
        return
    with Evaluators(args.workers, out / "workers", config, cfg, retain_timeouts=True) as pool:
        rows = panel(pool, out, entries, plan["validation"], "validation")
        winner = select(rows, len(plan["validation"]))
        if winner is None:
            print("No eligible safe controller")
            return
        chosen = entries[winner][1]
        if not (out / "frozen.json").exists():
            save_genome(out / "genome.json", chosen["genes"], cfg["ann"]["shape"])
            write_json(out / "frozen.json", dict(candidate=winner, genome_id=chosen["genome_id"],
                                                 utc=datetime.now(timezone.utc).isoformat()))
        if load_config(out / "frozen.json")["genome_id"] != chosen["genome_id"]:
            raise ValueError("Frozen winner differs from current validation selection")
        panel(pool, out, [entries[winner]], plan["test"], "test")


if __name__ == "__main__":
    main()
