# Development status

Branch `develop/assignment-completion`. Baseline revision
`3e4553840db9f1ed34b6292ab71062acebd3f57c`. Official requirements were read in
full from the six-page local `Tasksheet_1_EvoRob_WS26.pdf`. The course PDF
stays local. PASS refers to verified work, PARTIAL to progress with outstanding
verification, FAIL to a failed check, and NOT STARTED to work yet to begin.

## Phase A · PASS

Ubuntu 22.04.5, Core i7-13650HX (14 cores, 20 logical threads), 62 GiB RAM
(32 GiB available at inspection), and 327 GiB free on the project filesystem.
Python 3.10.12, Git 2.34.1, GNU Make 4.3 and GCC 11.4.0 were present. The GUI
used Intel Mesa GLX via X11. The NVIDIA device was enumerated but
`nvidia-smi` could not communicate with its driver. LaTeX was absent on PATH.
A portable Webots R2025a release was extracted to `/tmp/webots` and Xvfb to
`/tmp/evo-ubuntu-packages/local/usr/bin`. A project virtual environment
contains the pinned NumPy dependency. No system installations were replaced.

Setup and checks ran with the repository as the working directory.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
python3 scripts/fetch_webots_robot.py
python3 scripts/prepare_upstream_sample.py /tmp/webots
make -C baseline/e-puck/controllers/e-puck WEBOTS_HOME=/tmp/webots
timeout 16s /tmp/webots/webots --batch --mode=realtime --stdout --stderr baseline/e-puck/worlds/e-puck.wbt
BUCKET_SMOKE_QUIT=1 xvfb-run -a /tmp/webots/webots --batch --mode=fast --no-rendering --stdout --stderr worlds/bucket_push_smoke.wbt
/tmp/webots/webots --batch --mode=realtime --stdout --stderr worlds/bucket_push_smoke.wbt
```

The original C sample drove physically and logged changing wheel odometry
until its intentional wall-clock limit. The fixed bucket test terminated with
PASS in both fresh headless runs. The graphical run paused on PASS. Each
measured 5.888 simulated seconds, with the bucket centre crossing the east
gap at (1.0000, 0.0000) m and the robot centre at (0.9133, −0.0000) m.
The robot footprint remained inside. This is a fixed-wheel physics baseline.
The milestone used approximately 15 minutes elapsed, including auditing and
asset downloads. Upstream files beneath `baseline/` were unchanged.

[Build and odometry](../results/phase-a/) ·
[Graphical receipt](../results/phase-a/gui-final-receipt.txt) ·
[Webots image](../results/phase-a/webots-scene.jpg)

The first randomized-worker regression revealed that restoring a robot node
also restored its wheel control mode. Subsequent isolated physics trials
after re-enabling velocity mode cleared the fixed bucket. Phase B still
requires sensor, seed and reset regressions.

## Task-sheet traceability

| Requirement | Status | Evidence or open work |
|---|---|---|
| Webots, physical robot and buckets, GUI and headless | PASS | Phase A builds, receipts and viewport image |
| 2 m arena, four 0.30 m gaps, central 0.80/0.50/0.05 m T, north-west light | PARTIAL | Fixed smoke verified, generated geometry tests pending |
| Random robot position and heading, circular differential drive, stock radius justified | PARTIAL | Stock approximately 0.037 m radius allows tighter manoeuvres than the 0.08 m default, generated layouts in progress |
| 3–7 randomly placed 0.05 m buckets and repeatable environments | PARTIAL | Seeded generator and full-worker tests in progress |
| Eight IR, two front lights, bucket sensor; noisy sensors and motors | PARTIAL | Calibration, noise and GUI/headless checks pending |
| 60-second limit, early clearance, robot remains inside | PARTIAL | Fixed crossing verified, generated episode termination tests pending |
| Task 1 · ANN architecture, genotype size/range, mapping figure, memory discussion | NOT STARTED | Implement and check ANN using onboard observations |
| Task 2 · Normalized fitness, partial completion, aggregation, at least two exploit checks | NOT STARTED | Implement obstacle-aware shaping and verify constructed episodes |
| Task 3 · Parent and survivor selection, pressure, crossover comparison and competing conventions | NOT STARTED | Implement and compare matched runs |
| Task 4 · Mutation math and exploration trade-offs | NOT STARTED | Implement Gaussian mutation and run pilots |
| Task 5 · Full EA, pseudocode, diagram, parameter evidence and compute cost | NOT STARTED | Implement seeded curriculum and resumable training |
| Task 6 · Five independent runs per final configuration, average best/mean curves with spread | NOT STARTED | Run paired experiments and keep all results |
| Task 6 · At least five unseen layouts, removal and completion-time distributions, observation-based behaviour analysis | NOT STARTED | Lock selected controllers before held-out evaluation |
| Task 7 · Three genuine, diverse successes, replay and position in the test distribution | NOT STARTED | Identify from actual evolved-controller logs |
| Modular code, function docstrings, central configuration and install guide | PARTIAL | Portable setup documented, core modules pending |
| One-command seeded experiments, saved genomes, metrics, plots, GUI/headless replay | PARTIAL | Baseline commands and receipts available |
| Reproducible code, pinned dependencies, raw data, resulting figures | PARTIAL | Initial pins and baseline measurements available |
| 10–15 page report plus appendices | NOT STARTED | Final report separate from existing guide and proposal |
| 20–30 minute presentation including Q&A and live random-seed demonstration | NOT STARTED | Requires real controller and analysis |
| AI assistance disclosure and every team member able to explain AI-generated work | PARTIAL | [Disclosure](AI_ASSISTANCE.md) started, student reviews pending |
