"""Evaluate seeded Webots episodes in a persistent worker and save raw JSONL."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bucket_robot.ann import load_genome
from bucket_robot.arena import CONFIG_PATH, load_config
from bucket_robot.fitness import DistanceField, score_episode
from bucket_robot.worker import Worker


def main():
    """Parse options, run the episodes and print compact measurements."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=CONFIG_PATH)
    parser.add_argument("--mode", choices=["fixed", "single", "full"], default="full")
    parser.add_argument("--policy", choices=["straight-baseline", "stop"], default="stop")
    parser.add_argument("--genome", type=Path)
    parser.add_argument("--seeds", nargs="+", type=int, default=[1])
    parser.add_argument("--noise-seed", type=int, default=2)
    parser.add_argument("--no-noise", action="store_true")
    parser.add_argument("--trace", action="store_true")
    parser.add_argument("--gui", action="store_true")
    parser.add_argument("--pause", action="store_true")
    parser.add_argument("--image", type=Path)
    parser.add_argument("--frame-times", nargs="+", type=float, default=[])
    parser.add_argument("--frames-dir", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.pause and (not args.gui or len(args.seeds) != 1):
        parser.error("--pause requires --gui and one seed")
    if args.image and (not args.gui or len(args.seeds) != 1):
        parser.error("--image requires --gui and one seed")
    config = load_config(args.config)
    if args.frame_times and (not args.gui or len(args.seeds) != 1 or not args.frames_dir):
        parser.error("--frame-times requires --gui, one seed and --frames-dir")
    if any(not 0 <= time <= config["simulation"]["episode_seconds"] for time in args.frame_times):
        parser.error("Frame times must fall within the episode duration")
    frames = {}
    if args.frame_times:
        args.frames_dir.mkdir(parents=True, exist_ok=True)
        period = config["simulation"]["control_ms"] / 1000
        for seconds in args.frame_times:
            tick = round(seconds / period)
            path = args.frames_dir.resolve() / f"frame-{tick:04}.jpg"
            frames[str(tick)] = str(path)
    if args.genome and args.policy != "stop":
        parser.error("Use --genome or a named diagnostic --policy")
    policy = "ann" if args.genome else args.policy
    genome = load_genome(args.genome, config["ann"]["shape"]) if args.genome else None
    field = DistanceField(config["simulation"], config["fitness"]["spacing_m"])
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with Worker(args.output.with_suffix(".webots.log"), config_path=args.config, gui=args.gui) as worker:
        with args.output.open("x", encoding="utf-8") as output:
            for environment_seed in args.seeds:
                result = worker.evaluate({
                    "mode": args.mode, "policy": policy, "genome": genome,
                    "environment_seed": environment_seed, "noise_seed": args.noise_seed,
                    "noise": not args.no_noise, "trace": args.trace, "pause": args.pause,
                    "image": str(args.image.resolve()) if args.image else None,
                    **({"frames": frames} if frames else {}),
                })
                result.update(score_episode(result, field, config["fitness"]))
                output.write(json.dumps(result) + "\n")
                output.flush()
                print(f"seed {environment_seed}: {result['removed_buckets']}/{result['initial_buckets']} "
                      f"removed, {result['termination']}, {result['elapsed_simulated_seconds']:.3f}s simulated, "
                      f"{result['episode_wall_seconds']:.3f}s wall-clock", flush=True)


if __name__ == "__main__":
    main()
