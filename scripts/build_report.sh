#!/usr/bin/env bash
# Compile the assignment report for public review or private student submission.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mode="${1:---public}"
build="$(mktemp -d)"
trap 'rm -rf -- "$build"' EXIT

case "$mode" in
  --public)
    source_dir="$build/docs/submission"
    mkdir -p "$source_dir"
    ln -s "$root/results" "$build/results"
    {
      printf '\\def\\PublicReview{}\n'
      cat "$root/docs/submission/assignment-report.tex"
    } > "$source_dir/assignment-report.tex"
    destination="$root/docs/submission/assignment-report.pdf"
    ;;
  --student)
    source_dir="$root/docs/submission"
    destination="$root/docs/submission/assignment-report-student.pdf"
    ;;
  *)
    printf 'Usage: %s [--public|--student]\n' "$0" >&2
    exit 2
    ;;
esac

cd "$source_dir"
if [[ -n "${TECTONIC:-}" ]] || command -v tectonic >/dev/null; then
  "${TECTONIC:-tectonic}" -X compile assignment-report.tex --keep-logs -o "$build"
else
  latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir="$build" assignment-report.tex
fi
cp "$build/assignment-report.pdf" "$destination"
printf '%s\n' "$destination"
