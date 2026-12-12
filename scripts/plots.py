"""Regenerate report figures and tabular metrics from saved Webots evidence."""

import argparse
import csv
import gzip
import itertools
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bucket_robot.arena import CONFIG_PATH, load_config, walls
from bucket_robot.experiment import write_json
from bucket_robot.fitness import DistanceField, direct_distances


VARIANTS = {"mutation": ("Mutation only", "#006da8"), "crossover": ("Crossover + mutation", "#c64d23")}


def save(fig, target):
    """Write a PDF suitable for LaTeX and a separately viewable PNG."""
    fig.savefig(target.with_suffix(".pdf"), metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(target.with_suffix(".png"), dpi=160)
    plt.close(fig)


def draw_arena(axis, simulation):
    """Draw the shared wall geometry and corner light with metre coordinates."""
    for wall in walls(simulation):
        axis.add_patch(Rectangle((wall.x - wall.width / 2, wall.y - wall.depth / 2),
                                 wall.width, wall.depth, facecolor="#273a45", zorder=4))
    axis.scatter(*simulation["light_location_m"][:2], marker="*", color="#e3ac00", s=70, zorder=6)
    axis.set(xlim=(-1.12, 1.12), ylim=(-1.12, 1.12), xlabel="East [m]", ylabel="North [m]", aspect="equal")


def distances(config, output):
    """Compare direct and obstacle-aware distances on the same bucket-centre grid."""
    sim = config["simulation"]
    field = DistanceField(sim, config["fitness"]["spacing_m"])
    points = np.linspace(-1, 1, 81)
    ranked = np.array([[(*direct_distances((x, y), sim), field((x, y))) for x in points] for y in points])
    fig, axes = plt.subplots(1, 3, figsize=(9.4, 3.1), sharey=True, layout="constrained")
    for i, (axis, title) in enumerate(zip(axes, ["Euclidean", "Manhattan", "Obstacle-aware"], strict=True)):
        image = axis.imshow(ranked[:, :, i], origin="lower", extent=[-1, 1, -1, 1],
                            vmin=0, vmax=ranked.max(), cmap="viridis")
        draw_arena(axis, sim)
        axis.set_title(title)
        if i:
            axis.set_ylabel("")
    fig.colorbar(image, ax=axes, label="Distance to feasible gap [m]", shrink=0.85)
    save(fig, output / "distance-metrics")


def records(directories):
    """Read each simulation run's manifest, completed generations and selection."""
    data = []
    for path in directories:
        generations = [load_config(checkpoint)
                       for checkpoint in sorted((path / "generations").glob("*.json"))]
        if generations:
            data.append((load_config(path / "manifest.json")["plan"], generations,
                         generations[-1]["champion"]))
    return data


def csv_file(path, rows):
    """Write metrics with blank cells for fields missing from older checkpoints."""
    if not rows:
        return
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def evolution_figures(runs, output):
    """Plot generation summaries with sample SD across evolutionary seeds."""
    table = [{"variant": plan["variant"], "evolution_seed": plan["evolution_seed"],
              "generation": g["index"], "mode": g["mode"], **g["stats"],
              "training_episodes": len(g["episodes"]), "validation_episodes": len(g["validation"]),
              "generation_wall_seconds": g["wall_seconds"], "startup_wall_seconds": g["startup_seconds"]}
             for plan, generations, _ in runs for g in generations]
    csv_file(output / "generations.csv", table)
    for key, ylabel, name in [("best_fitness", "Highest mean episode fitness", "fitness-best"),
                              ("mean_fitness", "Population mean episode fitness", "fitness-mean")]:
        fig, axis = plt.subplots(figsize=(7.1, 3.6), layout="constrained")
        for variant, (label, color) in VARIANTS.items():
            groups = [generations for plan, generations, _ in runs if plan["variant"] == variant]
            if not groups:
                continue
            n = max(map(len, groups))
            samples = [[group[i]["stats"][key] for group in groups if i < len(group)] for i in range(n)]
            mean = np.array([np.mean(sample) for sample in samples])
            sd = np.array([np.std(sample, ddof=1) if len(sample) > 1 else np.nan for sample in samples])
            counts = ",".join(str(len(sample)) for sample in samples)
            axis.plot(np.arange(1, n + 1), mean, color=color, marker="o", label=f"{label} (n={counts})")
            axis.fill_between(np.arange(1, n + 1), mean - sd, mean + sd, color=color, alpha=0.17)
        reference = max((group for _, group, _ in runs), key=len)
        for i in range(1, len(reference)):
            if reference[i]["mode"] != reference[i - 1]["mode"]:
                axis.axvline(i + 0.5, color="0.5", linestyle=":", linewidth=1)
        axis.set(xlabel="Evaluated generation", ylabel=ylabel)
        axis.legend(frameon=False)
        save(fig, output / name)
    pair_comparison(runs, output)


def pair_comparison(runs, output):
    """Plot paired validation removal and give the exact sign-flip p-value."""
    paired = {variant: {plan["evolution_seed"]: np.mean(
                [row["percentage_removed"] for row in selected["validation"]])
                for plan, generations, selected in runs
                if plan["variant"] == variant and selected and len(generations) == len(plan["generations"])}
              for variant in VARIANTS}
    seeds = sorted(set(paired["mutation"]) & set(paired["crossover"]))
    if not seeds:
        return
    fig, axis = plt.subplots(figsize=(5.2, 3.7), layout="constrained")
    for seed in seeds:
        values = [paired[v][seed] for v in VARIANTS]
        axis.plot([0, 1], values, "o-", linewidth=1.2, label=f"Seed {seed}", alpha=0.8)
    axis.set(xticks=[0, 1], xticklabels=[v[0] for v in VARIANTS.values()],
             ylabel="Selected-genome validation removal [%]")
    axis.legend(frameon=False, loc="best")
    save(fig, output / "crossover-pairs")
    differences = np.array([paired["crossover"][seed] - paired["mutation"][seed] for seed in seeds])
    observed = abs(differences.mean())
    flips = [abs(np.mean(differences * signs)) for signs in itertools.product([-1, 1], repeat=len(seeds))]
    write_json(output / "paired-comparison.json", {"seeds": seeds, "difference_percentage_points": differences.tolist(),
               "mean_difference_percentage_points": float(differences.mean()),
               "two_sided_exact_sign_flip_p": float(np.mean(np.asarray(flips) >= observed - 1e-12))})


def tuning_figures(path, output):
    """Compare the preregistered sigma pilots on the common validation set."""
    if not (path / "summary.json").exists():
        runs = records(sorted(path.glob("sigma-*")))
        if runs:
            fig, (training, validation) = plt.subplots(1, 2, figsize=(7.6, 3.6), layout="constrained")
            table = []
            for plan, generations, _ in runs:
                sigma = plan["settings"]["mutation_sigma"]
                indices = [g["index"] + 1 for g in generations]
                training.plot(indices, [100 * g["stats"]["population_removal"] for g in generations],
                              "o-", label=f"σ={sigma:.2f}")
                validation.plot(indices, [100 * g["stats"]["validation_removal"]
                                          if g["stats"]["validation_removal"] is not None else np.nan
                                          for g in generations], "o-")
                table.extend({"sigma": sigma, "generation": g["index"] + 1, "mode": g["mode"], **g["stats"]}
                             for g in generations)
            for axis, title in [(training, "Training population"), (validation, "Validation winner")]:
                axis.set(xlabel="Evaluated generation", ylabel="Mean buckets removed [%]", title=title)
            training.legend(frameon=False)
            save(fig, output / "mutation-tuning-incomplete")
            csv_file(output / "mutation-tuning.csv", table)
        return
    summary = load_config(path / "summary.json")
    tuning = [(row["manifest"]["plan"]["settings"]["mutation_sigma"], row["selection"]["validation"])
              for row in summary]
    x = np.arange(len(tuning))
    fig, axes = plt.subplots(1, 2, figsize=(7.3, 3.4), layout="constrained")
    for ax, key, label in [(axes[0], "percentage_removed", "Mean validation removal [%]"),
                           (axes[1], "remaining_progress", "Mean remaining progress")]:
        ax.bar(x, [np.mean([ep[key] for ep in rows]) for _, rows in tuning], color="#006da8")
        ax.axhline(0, linewidth=0.6, color="0.4")
        ax.set(xticks=x, xticklabels=[f"{sigma:.2f}" for sigma, _ in tuning],
               xlabel="Gaussian mutation σ", ylabel=label)
    save(fig, output / "mutation-tuning")


def test_figures(path, output):
    """Plot frozen primary champions, keeping censoring and full clearance distinct."""
    all_rows = load_config(path / "metrics.json")
    rows = [ep for ep in all_rows if "infrastructure_error" not in ep]
    csv_file(output / "held-out-infrastructure-errors.csv", [
        {"run": ep["run"], "environment_seed": ep["request"]["environment_seed"],
         "noise_seed": ep["request"]["noise_seed"], "error": ep["infrastructure_error"]}
        for ep in all_rows if "infrastructure_error" in ep])
    primary = {v: [ep for ep in rows if ep["primary"] and ep["variant"] == v] for v in VARIANTS}
    fig, axis = plt.subplots(figsize=(5.7, 3.8), layout="constrained")
    labels = [v[0] for v in VARIANTS.values()]
    axis.boxplot([[ep["percentage_removed"] for ep in trials] for trials in primary.values()],
                 tick_labels=labels, showmeans=True)
    axis.set(ylabel="Buckets removed [%]", ylim=(-4, 104))
    save(fig, output / "held-out-removal")

    fig, (finished, incomplete) = plt.subplots(1, 2, sharey=True, figsize=(8.4, 3.8), layout="constrained")
    for i, trials in enumerate(primary.values(), start=1):
        good = [ep["elapsed_simulated_seconds"] for ep in trials if ep["complete"]]
        if good:
            finished.boxplot([good], positions=[i], showmeans=True)
        else:
            finished.text(i, 30, "0 complete", ha="center", color="0.45")
        for reason, marker in [("timeout", "x"), ("boundary", "v")]:
            times = [ep["elapsed_simulated_seconds"] for ep in trials if ep["termination"] == reason]
            if times:
                offsets = np.linspace(-0.15, 0.15, len(times)) if len(times) > 1 else [0]
                incomplete.scatter(i + offsets, times, marker=marker, label=reason if i == 1 else None)
    for ax in (finished, incomplete):
        ax.set(xticks=[1, 2], xticklabels=["Mutation", "Crossover"], xlim=(0.5, 2.5), ylim=(-2, 64))
    finished.set(title="Completed episodes", ylabel="Simulated time [s]")
    incomplete.set_title("Incomplete episode stop times")
    if incomplete.get_legend_handles_labels()[1]:
        incomplete.legend(frameon=False, loc="best")
    save(fig, output / "held-out-times")

    fig, (outcomes, contacts) = plt.subplots(1, 2, figsize=(7.8, 3.6), layout="constrained")
    x = np.arange(len(primary))
    for offset, (reason, label) in enumerate([("complete", "Complete"), ("timeout", "Time limit"),
                                              ("boundary", "Boundary")]):
        counts = [sum(ep["termination"] == reason for ep in trials) for trials in primary.values()]
        if reason == "complete":
            counts = [sum(ep["complete"] for ep in trials) for trials in primary.values()]
        outcomes.bar(x + (offset - 1) * 0.24, counts, width=0.24, label=label)
    outcomes.set(xticks=x, xticklabels=labels, ylabel="Measured held-out episodes")
    outcomes.legend(frameon=False, fontsize=8)
    contacts.boxplot([[ep["collisions"] for ep in trials] for trials in primary.values()],
                     tick_labels=labels, showmeans=True)
    contacts.set_ylabel("Collision events per episode")
    save(fig, output / "held-out-safety")

    fig, axis = plt.subplots(figsize=(6, 3.8), layout="constrained")
    for variant, (label, color) in VARIANTS.items():
        for unsafe in (False, True):
            trials = [ep for ep in primary[variant] if ep["boundary_violation"] == unsafe]
            if trials:
                axis.scatter([ep["removal_fraction"] for ep in trials],
                             [ep["remaining_progress"] for ep in trials],
                             marker="x" if unsafe else "o", color=color, alpha=0.6,
                             label=f"{label}, {'boundary' if unsafe else 'safe'}")
    axis.set(xlabel="Removal fraction R", ylabel="Remaining bucket progress P")
    axis.legend(frameon=False, fontsize=8)
    save(fig, output / "fitness-components")
    csv_file(output / "held-out.csv", [
        {"run": ep["run"], "evolution_seed": ep["evolution_seed"],
         "environment_seed": ep["request"]["environment_seed"], "noise_seed": ep["request"]["noise_seed"],
         **{k: ep[k] for k in ("genome_id", "variant", "primary", "initial_buckets", "removed_buckets",
                              "percentage_removed", "elapsed_simulated_seconds", "complete", "termination",
                              "boundary_violation", "collisions", "fitness", "remaining_progress", "trajectory_file")}}
        for ep in rows])


def benchmark_figure(path, output, runs):
    """Plot measured throughput, concurrent process RSS and total training runtime."""
    rows = [load_config(file) for file in sorted(path.glob("workers-*.json"))]
    if not rows:
        return
    fig, axes = plt.subplots(1, 3 if runs else 2, figsize=(9 if runs else 7, 3.6), layout="constrained")
    counts = [row["workers"] for row in rows]
    axes[0].plot(counts, [row["episodes_per_hour"] for row in rows], "o-", color="#006da8")
    axes[1].plot(counts, [row["tree_peak_sampled_rss_bytes"] / 2**30 for row in rows], "o-", color="#006da8")
    axes[0].set(xlabel="Persistent workers", xticks=counts, ylabel="Episodes per hour")
    axes[1].set(xlabel="Persistent workers", xticks=counts, ylabel="Peak aggregate RSS [GiB]")
    if runs:
        names = [name[0] for name in VARIANTS.values()]
        hours = [sum(g["wall_seconds"] + g["startup_seconds"] for plan, gs, _ in runs
                     if plan["variant"] == variant for g in gs) / 3600 for variant in VARIANTS]
        axes[2].bar(np.arange(2), hours, color=[name[1] for name in VARIANTS.values()])
        axes[2].set(xticks=[0, 1], xticklabels=names, ylabel="Total measured training [h]")
        axes[2].tick_params(axis="x", labelrotation=15)
    save(fig, output / "compute")
    csv_file(output / "benchmark.csv", [{k: v for k, v in row.items() if k != "episode_records"} for row in rows])


def replay_figures(path, output, simulation):
    """Visualize observed robot and bucket paths and the onboard time series."""
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as handle:
        row = json.loads(handle.readline())
    trace = row["trajectory"]
    if len(trace) < 2:
        raise ValueError(f"No trajectory evidence in {path}")
    fig, (robot, buckets) = plt.subplots(1, 2, figsize=(7.6, 3.7), layout="constrained")
    for axis in (robot, buckets):
        draw_arena(axis, simulation)
    r = np.asarray([frame["robot_xy"] for frame in trace])
    b = np.asarray([frame["bucket_xy"] for frame in trace])
    robot.plot(*r.T, color="#006da8", linewidth=1.2)
    robot.scatter(*r[0], marker="o", facecolor="white", edgecolor="#006da8", zorder=7)
    robot.scatter(*r[-1], marker="x", color="#006da8", zorder=7)
    robot.set_title("Robot path")
    for i in range(b.shape[1]):
        line, = buckets.plot(*b[:, i, :].T, linewidth=1.2)
        buckets.scatter(*b[0, i], marker="o", facecolor="white", edgecolor=line.get_color(), zorder=7)
        buckets.scatter(*b[-1, i], marker="x", color=line.get_color(), zorder=7)
        buckets.annotate(str(i), b[0, i], xytext=(3, 4), textcoords="offset points", fontsize=8)
    buckets.set_title("Bucket paths")
    filename = path.name.split(".")[0]
    save(fig, output / f"trajectory-{filename}")

    samples = [frame for frame in trace if "observation" in frame]
    if not samples:
        return
    time = [frame["t"] for frame in samples]
    obs = np.asarray([frame["observation"] for frame in samples])
    motor = np.asarray([frame["wheels"] for frame in samples])
    fig, axes = plt.subplots(3, 1, figsize=(7, 5), sharex=True, layout="constrained")
    axes[0].plot(time, obs[:, 10:], label=["Left", "Centre", "Right"])
    axes[1].plot(time, obs[:, 8:10], label=["Left", "Right"])
    axes[2].plot(time, motor, label=["Left", "Right"])
    for ax, title in zip(axes, ["Orange camera", "Front light", "Wheel speed [rad/s]"], strict=True):
        ax.set_ylabel(title)
        ax.legend(frameon=False, loc="upper right", ncol=3, fontsize=8)
        for event in row["collections"]:
            ax.axvline(event["t"], color="0.5", linestyle=":", linewidth=0.8)
    axes[2].set_xlabel("Simulated time [s]")
    save(fig, output / f"sensors-{filename}")


def main():
    """Select available evidence and skip figures whose experiments were not supplied."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=CONFIG_PATH)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--study", type=Path)
    parser.add_argument("--run", type=Path, action="append", default=[])
    parser.add_argument("--tuning", type=Path)
    parser.add_argument("--test", type=Path)
    parser.add_argument("--benchmark", type=Path)
    parser.add_argument("--replay", type=Path, nargs="*", default=[])
    args = parser.parse_args()
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    args.output.mkdir(parents=True, exist_ok=True)
    config = load_config(args.config)
    distances(config, args.output)
    directories = args.run
    if args.study:
        directories += [args.study / job["run"] for job in load_config(args.study / "study-plan.json")["jobs"]]
    runs = records(directories)
    if runs:
        evolution_figures(runs, args.output)
    if args.tuning:
        tuning_figures(args.tuning, args.output)
    if args.test:
        test_figures(args.test, args.output)
    if args.benchmark:
        benchmark_figure(args.benchmark, args.output, runs)
    for trace in args.replay:
        replay_figures(trace, args.output, config["simulation"])


if __name__ == "__main__":
    main()
