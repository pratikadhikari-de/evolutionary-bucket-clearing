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

The report is NOT submission-ready. Complete the outstanding experimental sections using measured evidence; keep any genuinely missing requirement explicit. Confirm the final report against the course sheet, include the actual contribution and AI assistance record, and obtain team review before submission. The assignment suggests 10–15 pages plus appendix or a Jupyter Notebook. Do not distribute the course sheet in this public repository without permission.

This branch does not prescribe a submission deadline, platform, archive name or slide upload date: the task sheet does not establish them.


## Report formatting

The report follows the eight documentation sections specified on pages 4–5 of the assignment. It uses a plain A4 article layout and H-BRS student cover, with Pratik Adhikari as the sole listed student and Prof. Dr. Javad Ghofrani as instructor. No abstract, keywords, submission date or development commit metadata is required.

The task sheet specifies teams of 2–3; the student must confirm permission for an individual submission. Do not invent other team members.

The local student-use logo is inserted automatically from hbrs-logo.jpg or hbrs-logo.png beside the report source. Obtain the original from https://www.h-brs.de/de/seminararbeiten-praxisberichte-abschlussarbeiten and respect usage restrictions.

The report already includes verified simulator, ANN and fitness implementation evidence. Replace the proposed EA and outstanding experimental descriptions with actual results and update the AI assistance statement as work proceeds. Preserve the eight-section structure and avoid adding thesis-style front matter. Compile the final PDF locally.
