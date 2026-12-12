"""Run matched Webots tuning or the ten final evolutionary replicates."""

import argparse
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bucket_robot.arena import CONFIG_PATH, load_config
from bucket_robot.evolution import ranking
from bucket_robot.experiment import write_json


def build_jobs(kind, settings):
    """Keep A/B budgets and layout schedules paired for each independent seed."""
    if kind == "final":
        return [{"run": f"{variant}-{seed}", "seed": seed, "variant": variant}
                for seed in settings["evolution_seeds"] for variant in ["mutation", "crossover"]]
    tuning = settings["tuning"]
    return [{"run": f"sigma-{sigma:.2f}", "seed": tuning["seed"], "variant": "mutation",
             "options": ["--population", str(tuning["population"]),
                         "--episodes", str(tuning["episodes_per_genome"]),
                         "--sigma", str(sigma), "--curriculum",
                         *[f"{mode}:{n}" for mode, n in tuning["curriculum"]]]}
            for sigma in tuning["sigmas"]]


def summarize(output, jobs, config, kind):
    """Report each real run and write a validation-based sigma choice for the final study."""
    rows = []
    for job in jobs:
        run = output / job["run"]
        rows.append({"run": job["run"], "seed": job["seed"], "variant": job["variant"],
                     "manifest": load_config(run / "manifest.json"),
                     "selection": load_config(run / "selection.json")})
    write_json(output / "summary.json", rows)
    if kind == "tuning":
        default = config["evolution"]["mutation_sigma"]
        sigmas = config["evolution"]["tuning"]["sigmas"]
        victor = max(range(len(rows)), key=lambda index: (
            ranking(rows[index]["selection"]["validation"]), -abs(sigmas[index] - default)))
        final = deepcopy(config)
        final["evolution"]["mutation_sigma"] = sigmas[victor]
        write_json(output / "final-config.json", final)
        print(f"Validation selected mutation sigma={sigmas[victor]:.2f}", flush=True)


def main():
    """Snapshot a study schedule and resume its independent run directories if requested."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=["tuning", "final"])
    parser.add_argument("--config", type=Path, default=CONFIG_PATH)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, required=True)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--keep-going", action="store_true",
                        help="record a failed run and proceed to the remaining independent runs")
    args = parser.parse_args()
    output = args.output.resolve()
    config = load_config(args.config)
    jobs = build_jobs(args.kind, config["evolution"])
    output.mkdir(parents=True, exist_ok=args.resume)
    snapshot, plan_file = output / "config.json", output / "study-plan.json"
    if args.resume:
        plan = load_config(plan_file)
        if load_config(snapshot) != config or plan["jobs"] != jobs or plan["kind"] != args.kind:
            raise ValueError("Study config and job schedule must match the initial study")
    else:
        write_json(snapshot, config)
        write_json(plan_file, {"kind": args.kind, "jobs": jobs,
                              "started_utc": datetime.now(timezone.utc).isoformat()})
    completed, failures = [], []
    for job in jobs:
        run = output / job["run"]
        command = [sys.executable, str(Path(__file__).with_name("train.py")),
                   "--output", str(run), "--config", str(snapshot), "--seed", str(job["seed"]),
                   "--variant", job["variant"], "--workers", str(args.workers), *job.get("options", [])]
        if (run / "manifest.json").is_file():
            command.append("--resume")
        print(f"Start {job['run']}", flush=True)
        with (output / f"{job['run']}.log").open("a", encoding="utf-8") as log:
            result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=False)
        if result.returncode:
            failures.append({"run": job["run"], "exit_code": result.returncode})
            write_json(output / "failures.json", failures)
            if not args.keep_going:
                result.check_returncode()
            print(f"Failed {job['run']}; checkpoint and log retained", flush=True)
            continue
        completed.append(job)
        print(f"Finished {job['run']}", flush=True)
    if args.kind == "final" or not failures:
        summarize(output, completed, config, args.kind)


if __name__ == "__main__":
    main()
