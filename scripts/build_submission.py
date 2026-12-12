"""Stage a standalone reproducibility package and verify its ZIP."""

import argparse
from pathlib import Path
from shutil import copy2
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[1]
SOURCES = (
    "README.md", "requirements.txt", "src/bucket_robot/*.py", "configs/*.json",
    "controllers/bucket_episode/*.py", "controllers/push_smoke/*.py", "protos/*.proto",
    "worlds/bucket_push_smoke.wbt", "baseline/e-puck/LICENSE",
    "baseline/e-puck/controllers/e-puck/Makefile",
    "baseline/e-puck/controllers/e-puck/*.c", "baseline/e-puck/worlds/e-puck.wbt",
    "tests/test_*.py",
    "docs/AI_ASSISTANCE.md", "docs/DESIGN_DECISIONS.md", "docs/QA_PREPARATION.md",
    "results/shortlist/**/*", "results/shortlist.log", "results/resume.log",
    "results/deadline-config.json", "results/final-study.log",
    "results/FINAL_EXPERIMENT_SUMMARY.md", "results/final/**/*", "results/held-out/**/*",
    "results/figures/**/*", "results/scenarios/**/*", "results/tuning/**/*",
    "results/verification/*.log",
    "results/phase-e/benchmark/workers-*.json", "results/phase-e/benchmark.log",
    "results/phase-e/curriculum/generations/*.json", "results/phase-e/curriculum/manifest.json",
    "results/phase-b/randomized-worker.jpg", "results/phase-b/full-repeated.jsonl",
)
SCRIPT_NAMES = (
    "benchmark", "build_submission", "evaluate", "fetch_webots_robot", "held_out",
    "plots", "prepare_upstream_sample", "shortlist", "study", "summarize", "train",
)
SUFFIXES = {".c", ".csv", ".gz", ".jpg", ".json", ".jsonl", ".log", ".md", ".pdf", ".png",
            ".proto", ".py", ".txt", ".wbt"}
REPORT = ("docs/submission/hbrs-logo.jpg", "docs/submission/assignment-report-student.pdf")


def build(stage, output, include_report):
    """Copy the documented subset, optionally add the local branded report, and test the ZIP."""
    patterns = [*SOURCES, *(f"scripts/{name}.py" for name in SCRIPT_NAMES)]
    files = {path for pattern in patterns for path in ROOT.glob(pattern)
             if path.is_file() and not path.is_symlink()
             and (path.suffix in SUFFIXES or path.name in {"LICENSE", "Makefile"})}
    if include_report:
        for item in REPORT:
            path = ROOT / item
            if not path.is_file():
                raise FileNotFoundError(path)
            files.add(path)
    if output.exists():
        raise FileExistsError(output)
    stage.mkdir(parents=True, exist_ok=False)
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "x", ZIP_DEFLATED, compresslevel=6) as archive:
        for path in sorted(files):
            relative = path.relative_to(ROOT)
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            copy2(path, destination)
            archive.write(destination, Path("evolutionary-bucket-clearing") / relative)
    with ZipFile(output) as archive:
        if broken := archive.testzip():
            raise ValueError(f"ZIP CRC check failed for {broken}")
    print(f"{stage.resolve()} and {output.resolve()} ({len(files)} files)")


def main():
    """Accept new staging and ZIP paths without replacing existing deliverables."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--student", action="store_true", help="include the local student-use report and logo")
    args = parser.parse_args()
    build(args.stage, args.output, args.student)


if __name__ == "__main__":
    main()
