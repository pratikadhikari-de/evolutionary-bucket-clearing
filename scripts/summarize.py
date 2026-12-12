"""Generate the course evidence handoff from saved checkpoints and episode records."""

import argparse
from collections import Counter
import csv
import gzip
import json
from math import dist, hypot
from pathlib import Path
from statistics import mean, stdev


VARIANTS = ("mutation", "crossover")
MODES = ("fixed", "single", "full")


def read(path, default=None):
    """Load an atomic JSON record, allowing evidence that has yet to be collected."""
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else default


def checkpoints(directory):
    """Load committed generations in their original order."""
    return [read(path) for path in sorted((directory / "generations").glob("*.json"))]


def measurements(rows):
    """Yield physical measurements, omitting failed infrastructure requests."""
    return [row for row in rows if "infrastructure_error" not in row]


def stats(rows):
    """Summarize physical collection, safety and contact episodes."""
    rows = measurements(rows)
    if not rows:
        return "—"
    percentages = [row["percentage_removed"] for row in rows]
    outcome = Counter(row["termination"] for row in rows)
    return (
        f"{len(rows)} | {sum(row['removed_buckets'] > 0 for row in rows)} | "
        f"{mean(percentages):.2f}% | {f'{stdev(percentages):.2f}' if len(rows) > 1 else '—'} | "
        f"{sum(row['complete'] for row in rows)} | {outcome['timeout']} | {outcome['boundary']} | "
        f"{sum(row['collisions'] for row in rows)}"
    )


def write_episode_table(results, runs, held_out):
    """Write all train, validation and test episode receipts with their seed pairs."""
    fields = ("run", "variant", "evolution_seed", "generation", "split", "member", "genome_id",
              "mode", "environment_seed", "noise_seed", "initial_buckets", "removed_buckets",
              "percentage_removed", "elapsed_simulated_seconds", "termination", "complete",
              "boundary_violation", "collisions", "fitness", "remaining_progress",
              "episode_wall_seconds", "infrastructure_error", "trajectory_file")
    endpoint = results / "figures" / "episode-summary.csv"
    endpoint.parent.mkdir(parents=True, exist_ok=True)
    with endpoint.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        for job, generations, _ in runs:
            for generation in generations:
                for episode in generation["episodes"] + generation["validation"]:
                    writer.writerow({**episode, **episode["request"], "run": job["run"],
                                     "variant": job["variant"], "evolution_seed": job["seed"],
                                     "generation": generation["index"] + 1})
        for episode in held_out:
            writer.writerow({**episode, **episode["request"]})


def describe_tuning(results):
    """Describe pilot coverage and observed final pilot checkpoints for each sigma."""
    pilots = []
    for folder in sorted((results / "tuning").glob("sigma-*")):
        generations = checkpoints(folder)
        if not generations:
            continue
        last = generations[-1]
        population = 100 * last["stats"]["population_removal"]
        validation = last["stats"]["validation_removal"]
        val_text = f"{100 * validation:.2f}%" if validation is not None else "incomplete panel"
        pilots.append(f"{folder.name.removeprefix('sigma-')} ({len(generations)} saved generations, "
                      f"{population:.2f}% mean training removal and {val_text} validation removal "
                      "in the last generation)")
    return " · ".join(pilots) if pilots else "no saved pilot checkpoints"


def held_out_motion(results, held_out):
    """Measure turning commands and footprint travel from sampled episode trajectories."""
    rows = []
    for episode in measurements(held_out):
        relative = episode["trajectory_file"]
        with gzip.open(results / "held-out" / relative, "rt", encoding="utf-8") as handle:
            samples = json.load(handle)["trajectory"]
        xy = [sample["robot_xy"] for sample in samples]
        wheels = [sample["wheels"] for sample in samples if "wheels" in sample]
        x, y = zip(*xy, strict=True)
        rows.append({"variant": episode["variant"], "run": episode["run"],
                     "environment_seed": episode["request"]["environment_seed"],
                     "noise_seed": episode["request"]["noise_seed"],
                     "samples": len(wheels), "opposite_wheels_fraction":
                     sum(left * right < 0 for left, right in wheels) / len(wheels),
                     "position_bounds_diagonal_m": hypot(max(x) - min(x), max(y) - min(y)),
                     "sampled_path_m": sum(dist(a, b) for a, b in zip(xy, xy[1:])),
                     "net_displacement_m": dist(xy[0], xy[-1]),
                     "removed_buckets": episode["removed_buckets"], "termination": episode["termination"]})
    if rows:
        with (results / "figures/held-out-motion.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    return rows


def screening(results):
    """Report the supplementary search without pooling it with the original split."""
    folder = results / "shortlist"
    plan = read(folder / "plan.json")
    if not plan:
        return []
    lines = ["", "## Exploratory screen of saved offspring", "",
             "The [plan](shortlist/plan.json) lists four full-layout and four fixed-layout "
             "offspring ranked within their task by training removal, net bucket progress "
             "and robot displacement. Each source generation had complete, boundary-free "
             "training measurements for that member. Initial genomes were excluded. "
             "The robot displacement criterion only breaks screening ties. "
             "The original fitness and held-out selection remain unchanged.", "",
             "Five shared new validation layouts per candidate. Eligibility requires five "
             "measurements without boundary violations. Selection prefers removal, then "
             "fewer compact spins, then net progress. A timeout is incomplete.", "",
             "| Split and candidate | Valid | Missing receipts | Safe removals (buckets) | "
             "Boundary | Compact spin | Complete | Timeout | Contacts |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for split in ("validation", "test"):
        rows = read(folder / f"{split}.json", [])
        for i in sorted({r["candidate"] for r in rows}):
            group = [r for r in rows if r["candidate"] == i]
            good = measurements(group)
            removed = sum(r["removed_buckets"] for r in good if not r["boundary_violation"])
            lines.append(f"| {split} {i} | {len(good)} | {len(group)-len(good)} | {removed} | "
                         f"{sum(r['boundary_violation'] for r in good)} | "
                         f"{sum(r['compact_spin'] for r in good)} | {sum(r['complete'] for r in good)} | "
                         f"{sum(r['termination']=='timeout' for r in good)} | "
                         f"{sum(r['collisions'] for r in good)} |")
    validation = read(folder / "validation.json", [])
    good = measurements(validation)
    unsafe = sum(row["removed_buckets"] for row in good if row["boundary_violation"])
    lines += ["", f"Validation produced {len(good)} physical measurements and "
              f"{len(validation)-len(good)} infrastructure errors. "
              f"Buckets removed in unsafe episodes received no success credit ({unsafe} total). "
              "The [worker log](shortlist.log) lists retry attempts."]
    frozen = read(folder / "frozen.json")
    if frozen:
        i = frozen["candidate"]
        candidate = plan["candidates"][i]
        lines += ["", f"Candidate {i}, member {candidate['member']} of "
                  f"[{candidate['source']}]({candidate['source']}), was "
                  "[frozen](shortlist/frozen.json) before testing. "
                  "[Saved ANN](shortlist/genome.json) · [Validation](shortlist/validation.json) · "
                  "[Fresh test](shortlist/test.json)."]
        test = measurements(read(folder / "test.json", []))
        if test:
            lines += ["", f"Across {len(test)} measured unseen episodes, mean raw removal was "
                      f"{mean(r['percentage_removed'] for r in test):.2f}%. "
                      f"{sum(r['removed_buckets'] for r in test if r['boundary_violation'])} "
                      "buckets were collected in boundary-violating trials. "
                      "Different layouts prevent a paired comparison with the original freeze."]
            traces = []
            for row in test:
                stem = row["file"].split(".")[0]
                plot = folder / "figures" / f"trajectory-{stem}.png"
                if plot.exists():
                    label = "compact turning" if row["compact_spin"] else row["termination"]
                    traces.append(f"[{label}, {row['request']['environment_seed']}]"
                                  f"(shortlist/figures/{plot.name})")
            if traces:
                lines += ["", "Fresh test trajectories · " + " · ".join(traces)]
    else:
        lines += ["", "No frozen exploratory test selection is available."]
    return lines


def report(results, held_out, frozen, runs, motion):
    """Describe available cohort coverage and answer the eleven analysis questions."""
    training = [row for _, generations, _ in runs for g in generations for row in g["episodes"]]
    validation = [row for _, generations, _ in runs for g in generations for row in g["validation"]]
    primary = {v: measurements([row for row in held_out if row["variant"] == v and row["primary"]])
               for v in VARIANTS}
    complete_seeds = {v: {job["seed"] for job, _, complete in runs
                         if complete and job["variant"] == v} for v in VARIANTS}
    paired_seeds = sorted(complete_seeds["mutation"] & complete_seeds["crossover"])
    comparison = read(results / "figures/paired-comparison.json", {})
    wall_replay = read(results / "scenarios/wall-timeout/replay.json")
    test_good = measurements(held_out)
    wall = sum(g["wall_seconds"] + g["startup_seconds"] for _, gs, _ in runs for g in gs)
    simulation = sum(row["elapsed_simulated_seconds"] for row in measurements(training + validation))
    lines = [
        "# Final experiment summary", "",
        "Webots R2025a physics with a 13–8–2 feedforward neural controller. The deadline configuration "
        "allocates 8 genomes, 4 generations (fixed, single, full, full) and 2 episodes per genome. "
        "Each generation winner is eligible for selection after five independent full-environment "
        "validation trials. Both variants use the same initial populations, layouts and noise seeds "
        "within each evolutionary seed. Values below are generated from saved receipts.", "",
        "## Development study", "",
        "| Run | Saved/evaluated generations | Valid training episodes | Valid validation episodes | "
        "Infrastructure errors in checkpoints | Best-genome file |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for job, generations, complete in runs:
        tr = [row for g in generations for row in g["episodes"]]
        va = [row for g in generations for row in g["validation"]]
        good_tr, good_va = len(measurements(tr)), len(measurements(va))
        missing = len(tr) + len(va) - good_tr - good_va
        run = job["run"]
        genome = f"[saved](final/{run}/best-genome.json)" if complete else "pending"
        lines.append(f"| {run} | {len(generations)}/4 | {good_tr} | {good_va} | {missing} | {genome} |")
    lines += [
        "",
        "| Training phase | Valid episodes | Any removal | Mean removed | Sample SD (pp) | "
        "Full clearance | Time limit | Boundary exits | Collision events |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for variant in VARIANTS:
        variant_episodes = [row for job, gs, _ in runs if job["variant"] == variant
                            for g in gs for row in g["episodes"]]
        for mode in MODES:
            rows = [row for row in variant_episodes if row["request"]["mode"] == mode]
            if measurements(rows):
                lines.append(f"| {variant}, {mode} | {stats(rows)} |")
    lines += ["", f"Saved generation time totals {wall / 60:.2f} wall minutes across the study. "
              f"Valid training and validation episodes account for {simulation / 60:.2f} simulated "
              f"minutes. Checkpoints contain {len(training) + len(validation) - len(measurements(training + validation))} "
              "infrastructure errors. Wall time covers generation work, including retries, and excludes "
              "aborted work that had no written checkpoint. Logs preserve that work separately.", "",
              "## Held-out evaluation", ""]
    if frozen:
        lines.append(f"A validation-only freeze selected {', '.join(frozen['primary'])} at "
                     f"{frozen['frozen_utc']}, for {len(frozen['pairs'])} predefined environment/noise pairs. "
                     f"The freeze lists {len(frozen['incomplete_at_freeze'])} runs incomplete at selection.")
    if test_good:
        lines += ["", "| Selected configuration | Valid episodes | Any removal | Mean removed | Sample SD (pp) | "
                  "Full clearance | Time limit | Boundary exits | Collision events |",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for variant in VARIANTS:
            if primary[variant]:
                lines.append(f"| {variant} | {stats(primary[variant])} |")
        lines += ["", f"Recorded held-out infrastructure errors: {len(held_out) - len(test_good)}. "
                  "Simulator termination on the time limit is a measured incomplete episode. "
                  "Infrastructure errors carry no performance score.", "",
                  "[Removal distribution](figures/held-out-removal.pdf) · "
                  "[Episode duration](figures/held-out-times.pdf) · "
                  "[Boundary exits and contacts](figures/held-out-safety.pdf).", ""]
        for variant in VARIANTS:
            samples = [row for row in motion if row["variant"] == variant]
            if samples:
                compact = sum(row["opposite_wheels_fraction"] >= 0.8
                              and row["position_bounds_diagonal_m"] <= 0.15 for row in samples)
                lines.append(f"- {variant}: {compact}/{len(samples)} episodes met the descriptive "
                             "turning-in-place criterion, with opposite wheel commands in at least 80% "
                             "of samples and a position bounding-box diagonal of at most 0.15 m. "
                             f"Mean opposite-command fraction was "
                             f"{100 * mean(row['opposite_wheels_fraction'] for row in samples):.1f}%. "
                             "[Motion measurements](figures/held-out-motion.csv).")
    else:
        lines.append("No held-out physical measurements were available when this summary was built.")
    full_train = [row for row in measurements(training) if row["request"]["mode"] == "full"]
    removed_full = [row for row in full_train if row["removed_buckets"]]
    safe_full = [row for row in removed_full if not row["boundary_violation"]]
    full_validation = measurements(validation)
    complete_test = sum(row["complete"] for row in test_good)
    lines += [
        "", "## Technical conclusions", "",
        f"1. **Removal versus shaping.** Among {len(full_train)} valid full-layout training episodes, "
        f"{len(removed_full)} collected at least one bucket and {len(safe_full)} did so within the arena. "
        f"Full validation recorded {sum(row['removed_buckets'] > 0 for row in full_validation)} episodes "
        f"with any removal out of {len(full_validation)}. Use the per-stage table when comparing "
        "generations. The task changes between generations 1, 2 and 3. In the fixed-layout sigma 0.10 "
        "pilot, removal rose from 1/8 individuals at generation 1 to 3/8 at generation 2 under the "
        "recorded seed schedule. A changed genome safely removed the bucket in 6.096 s.", "",
        f"2. **Evolutionary configurations.** Completed runs: {len(complete_seeds['mutation'])}/5 mutation, "
        f"{len(complete_seeds['crossover'])}/5 crossover; {len(paired_seeds)} matched evolutionary seeds "
        "had both runs reach their final checkpoint. Consult the run table for realized budget and the "
        "held-out results for the selected individual controllers.", "",
        ("3. **Crossover effect.** The paired validation difference (crossover minus mutation) on "
         f"{len(paired_seeds)} complete pairs was {comparison['mean_difference_percentage_points']:+.2f} "
         f"percentage points (two-sided exact sign-flip p={comparison['two_sided_exact_sign_flip_p']:.3f}). "
         "Given the realized sample and missing simulator receipts, this is inconclusive."
         if comparison.get("seeds") == paired_seeds and paired_seeds else
         "3. **Crossover effect.** The comparison remains inconclusive. A paired effect estimate needs "
         "complete validation selections in both configurations for the same seeds."), "",
        f"4. **Mutation setting.** The pilot receipts by sigma are {describe_tuning(results)}. "
        "The final configuration uses the prechosen sigma 0.20. "
        "The pilots provide no empirical optimum for unseen multi-bucket layouts.", "",
        f"5. **Generalization.** There were {complete_test} full held-out clearances across "
        f"{len(test_good)} valid trials on "
        f"{len({row['request']['environment_seed'] for row in test_good})} unseen layouts. "
        "The table above reports the observed removal percentage, "
        "sample standard deviation and coverage separately for each frozen controller.", "",
        "6. **Emergent behaviour.** In the fixed replay the robot drove toward the bucket, then pushed "
        "it through the east opening in 6.048 s of graphical replay. Close wheel speeds averaged "
        "2.987/2.968 rad/s and central camera response was 1.0 at all 32 clean sampled observations. "
        "An evolved training individual pushed one of seven buckets through the north opening at "
        "7.248 s and left the arena at 8.064 s. [Graphical receipts](scenarios/README.md).", "",
        "7. **Light.** Both clean light channels were zero at all 32 samples in the fixed successful "
        "replay. That episode cannot establish use of the light. The light sensor was independently "
        "verified during Phase B. A controlled light intervention would be needed to infer causal use.", "",
        "8. **T-wall.** The two documented bucket pushes occurred outside the T-wall area. Their "
        "trajectories do not establish obstacle avoidance or a successful maneuver around the T-wall. "
        "At (0, 0.15) m below its bar, Euclidean and Manhattan distances to a feasible exit are "
        "0.850 m, and the clearance-aware grid gives 1.031 m. Moving (0.18, 0.15) to (0.19, 0.20) m "
        "reduces Euclidean distance from 0.822 to 0.805 m while raising the grid estimate from "
        "0.851 to 0.882 m. See the [distance fields](figures/distance-metrics.pdf).", "",
        f"9. **Failure modes.** Full-layout training recorded "
        f"{sum(row['termination'] == 'timeout' for row in full_train)} time-limit stops and "
        f"{sum(row['termination'] == 'boundary' for row in full_train)} boundary exits across "
        f"{len(full_train)} valid episodes. Timeout and wall/jamb contact can co-occur. The contact "
        "metric counts contact episodes and does not identify which object was hit. "
        + (f"The graphical wall replay had {wall_replay['collisions']} contact events, "
           f"{wall_replay['removed_buckets']}/{wall_replay['initial_buckets']} buckets removed and "
           f"termination '{wall_replay['termination']}' after {wall_replay['elapsed_simulated_seconds']:.3f} s. "
           "[Wall-contact trajectory and replay](scenarios/README.md#full-layout-wall-contact-failure)."
           if wall_replay else ""), "",
        "10. **Limits.** Sparse safe collections and the gap between the fixed and random tasks restrict "
        "the conclusions. The controller has 13 instantaneous sensor features and no recurrent state. "
        "Whether memory would improve these observed failures remains untested. "
        "[Held-out turning replay](scenarios/README.md#held-out-turning-in-place-failure).", "",
        "11. **Evidence-supported follow-up.** The north-exit replay maintained forward motion through "
        "the opening after a collection. Test safe gap recovery and recovery from persistent "
        "turning in the training curriculum. More paired evolution seeds and independent noisy "
        "validation layouts would narrow uncertainty. These are hypotheses for future experiments.", "",
        "## Evidence index", "",
        "- [Final configuration](deadline-config.json), [study plan](final/study-plan.json), "
        "[study logs and checkpoints](final/).",
        "- [Episode metrics CSV](figures/episode-summary.csv), [generation metrics](figures/generations.csv), "
        "[best fitness](figures/fitness-best.pdf), [mean fitness](figures/fitness-mean.pdf), "
        "[distance metrics](figures/distance-metrics.pdf), [compute](figures/compute.pdf).",
        "- [Held-out freeze and raw trajectories](held-out/) when available, "
        "[tuning checkpoints](tuning/), [photographic replay index](scenarios/README.md).",
        "- [Mutation pilot table](figures/mutation-tuning.csv) and "
        "[paired crossover effect](figures/paired-comparison.json).",
        "- The 1/2/4/6/8 persistent-worker benchmark measured 437/829/1254/1926/2539 "
        "episodes per hour. Eight workers reached 4.50 GiB aggregate peak sampled RSS. "
        "The 24 benchmark cases reproduced exactly across all five worker counts.",
        "- Task 7 documentation currently includes one replayed, fully successful evolved curriculum "
        "scenario. The partial full-layout replay is recorded as a boundary violation. "
        "The scenario index identifies the test distribution status for each replay.",
    ]
    lines.extend(screening(results))
    missing = [job["run"] for job, _, complete in runs if not complete]
    lines += ["", "## Submission limitations", ""]
    if missing:
        lines.append("- Task 6 lacks these runs for the five-pair comparison: " + ", ".join(missing) + ".")
    lines += ["- The short sigma pilots do not establish an optimum. The original freeze predates "
              "completion of all available runs. Missing measurements remain unscored.",
              "- Task 7 lacks three distinct demonstrated full-arena successes. The fixed curriculum "
              "success is outside the random test distribution.",
              "- Student explanation and code review, individual-submission approval, the final "
              "report and the live presentation require separate confirmation."]
    return "\n".join(lines) + "\n"


def main():
    """Build the human-readable handoff and a machine-readable scalar episode table."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path("results"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    study = args.results / "final"
    runs = []
    for job in read(study / "study-plan.json")["jobs"]:
        directory = study / job["run"]
        generations = checkpoints(directory)
        runs.append((job, generations, len(generations) == 4 and (directory / "selection.json").exists()))
    held_out = read(args.results / "held-out/metrics.json", [])
    frozen = read(args.results / "held-out/frozen.json")
    write_episode_table(args.results, runs, held_out)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(report(args.results, held_out, frozen, runs,
                                  held_out_motion(args.results, held_out)), encoding="utf-8")


if __name__ == "__main__":
    main()
