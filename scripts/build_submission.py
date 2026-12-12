"""Package the source, measured evidence, and local student PDFs."""

import argparse
from pathlib import Path
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[1]
STUDENT_FILES = (
    "docs/submission/hbrs-logo.jpg",
    "docs/submission/assignment-report-student.pdf",
    "docs/submission/presentation-student.pdf",
)


def main():
    """Archive tracked deliverables and explicitly selected evidence, then test the ZIP."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--student", action="store_true", help="include the local student-use logo and report")
    parser.add_argument("--evidence", action="append", default=[], type=Path,
                        help="include an additional results directory with current experiment files")
    args = parser.parse_args()
    files = set(subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT, text=True).split("\0")) - {""}
    for location in args.evidence:
        relative = location.resolve().relative_to(ROOT)
        if relative.parts[0] != "results":
            raise ValueError(f"Evidence must be under results/: {relative}")
        files.update(path.relative_to(ROOT).as_posix() for path in (ROOT / relative).rglob("*")
                     if path.is_file() and not path.is_symlink() and path.suffix in
                     {".json", ".jsonl", ".gz", ".log", ".csv", ".pdf", ".png", ".jpg", ".md", ".tex"})
    if args.student:
        files.update(STUDENT_FILES[:2])
        if (ROOT / STUDENT_FILES[-1]).is_file():
            files.add(STUDENT_FILES[-1])
        for path in STUDENT_FILES[:2]:
            if not (ROOT / path).is_file():
                raise FileNotFoundError(f"Required student deliverable missing: {path}")
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with ZipFile(args.output, "x", ZIP_DEFLATED, compresslevel=6) as archive:
        for relative in sorted(files):
            source = ROOT / relative
            if source.is_file() and not source.is_symlink():
                archive.write(source, f"evolutionary-bucket-clearing/{relative}")
    with ZipFile(args.output) as archive:
        broken = archive.testzip()
        if broken:
            raise ValueError(f"ZIP CRC check failed for {broken}")
        print(f"{args.output.resolve()} ({len(archive.namelist())} files)")


if __name__ == "__main__":
    main()
