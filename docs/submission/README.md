# Submission preparation — working draft

This directory is owned by the independent review/documentation stream. It does not modify the simulator, algorithms or experiment code. Baseline inspected: 3e4553840db9f1ed34b6292ab71062acebd3f57c. No local Webots runs or evolved-controller results were observed by this stream.

## Files
- assignment-report.tex: editable LaTeX report draft; proposed methods are not experimental facts.
- REQUIREMENTS.md: traceability matrix and acceptance gates.
- EVIDENCE_HANDOFF.md: evidence needed from the implementation agent and team.
- COLLABORATION.md: branch ownership and integration procedure.

Build from the repository root:
```sh
cd docs/submission
latexmk -pdf -interaction=nonstopmode -halt-on-error assignment-report.tex
```

The report is NOT submission-ready. Replace every PENDING marker with checked implementation details or measured evidence; keep any genuinely missing requirement explicit. Update the title-page team information. Confirm the final report against the course sheet, include the actual contribution and AI assistance record, and obtain team review before submission. The assignment suggests 10–15 pages plus appendix or a Jupyter Notebook. Do not distribute the course sheet in this public repository without permission.

This branch does not prescribe a submission deadline, platform, archive name or slide upload date: the task sheet does not establish them.


## H-BRS formatting

The report follows the MAS R&D report template's IEEEtran academic structure (https://github.com/a2s-institute/rnd-project-report), adapted to A4, 12 pt, single column and a separate student assignment cover. The official template is intended for R&D projects, not specifically this course; the task sheet takes precedence and any course-specific template supplied by the instructor supersedes this adaptation.

Download the unchanged H-BRS student logo from https://www.h-brs.de/de/seminararbeiten-praxisberichte-abschlussarbeiten and save it locally as `docs/submission/hbrs-logo.jpg` or `hbrs-logo.png`. The source automatically inserts it on the cover only when present. Do not commit the protected logo asset to the public repository; confirm permission before publicly pushing a PDF containing it. The PDF compiled in the review environment without the logo because its download failed. Complete the team names, course instructor and date macros and replace pending experimental claims only from verified evidence.
