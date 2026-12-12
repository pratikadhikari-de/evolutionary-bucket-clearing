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

Remote Phase A SHA `5c53513f644dd2b4ef9e97e386c3fe2963a351e5` matched the
local commit. The GitHub Actions smoke workflow passed.

## Phase B · PASS

The generated arena creates the configured walls and a northwest light. Its
three curriculum modes share bounded, seeded placement and the same physics.
The stock e-puck body has an approximately 0.037 m radius. We use 0.04 m for
placement and the boundary guard. Compared with the official 0.08 m default,
the smaller footprint changes the approach angles and space available at the T
and gaps. The physical geometry, collisions and wheel model are unchanged from
the stock robot.

The persistent worker restores robot state, re-enables velocity mode and clears
physics state. It replaces buckets before each episode. During an episode Webots
physics moves the robot and buckets. A bucket counts once if its centre crosses
one of the four gap planes with at least one bucket radius of lateral clearance.
The stop order is robot boundary violation, complete clearance, then timeout.
Collisions count rising edges of above-floor contacts sampled every 48 ms.

Policy order is `ps0…ps7, ls7, ls0, camera left/centre/right`. IR normalizes
the calibrated 67.19–4095 scale, front lights use one minus raw/4095 and the
48 × 36 physical camera measures orange pixel coverage by image third.
Generated PROTO variants preserve upstream calibration and geometry and zero
Webots lookup-table noise. Independent seeded Gaussian streams apply standard
deviations of 0.01 normalized units to sensors and 0.06 rad/s to the wheels.
The controller clips observations to [0, 1] and wheel velocities to ±6.28 rad/s.

```sh
PYTHONPATH=src TEST_WEBOTS=1 .venv/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/evaluate.py --mode full --policy stop --seeds 42 17 42 --output results/phase-b/full-repeated.jsonl
.venv/bin/python scripts/evaluate.py --mode fixed --policy straight-baseline --seeds 42 --gui --trace --image results/phase-b/randomized-worker.jpg --output results/phase-b/gui-fixed.jsonl
```

Five tests passed in 15.721 wall-clock seconds, including the 100-seed
placement sweep and a five-episode Webots run. The straight baseline triggered
the boundary guard in randomized seed 246. The three repeated noisy fixed
pushes cleared the east gap at 5.904 s. The first and last produced identical
sampled trajectories in the current headless installation. The same three-
bucket layout reproduced final coordinates after a seven-bucket episode.
All three full-mode stationary diagnostics timed out at 60 s without collection.
Their wall-clock episode times were 5.736, 11.587 and 6.989 s, measured alongside
other local checks. The graphical push also cleared at 5.904 s with initial
camera readings approximately [0.719, 1.000, 0.527], matching headless.
The light-facing diagnostic separated seed 9 from seed 42 in headless. Both
front sensors reached 1.0 at the start of graphical seed 9 and read 0.0 when
facing away in the fixed run. The graphical diagnostic took 65.278 real seconds.
From the start of the workstation audit to this checkpoint approximately
25 minutes elapsed.

[Raw receipts and logs](../results/phase-b/) ·
[Graphical Webots scene](../results/phase-b/randomized-worker.jpg) ·
[Passing CI](https://github.com/pratikadhikari-de/evolutionary-bucket-clearing/actions/runs/49026098223)

## Phase C · PASS for the implementation gate

The 13–8–2 feedforward ANN uses only onboard features. Its 130 genes encode
row-major W1, b1, W2, b2 in that order. On the fixed layout, the noisy saved
diagnostic genome removed 1/1 bucket in 5.280 simulated seconds and 0.475
episode wall-clock seconds. The robot finished safely at (0.9146, −0.0033) m.
The centre camera feature affected both wheel commands. The diagnostic weights
were constructed to verify the interface and carry no evolutionary provenance.

## Phase D · PASS for the implementation gate

The host computes removal fraction and net obstacle-aware progress. Tests
cover stationary, spin, wall travel, repeated motion with zero net displacement,
negative obstacle-aware progress despite improved direct distance, removal
deduplication and a boundary override even with complete removal. The physical
regression suite passed 11 tests in 13.535 s. A separate mixed-count test guards
cross-layout ordering. See [distance comparisons](../results/phase-e/pilot-figures/distance-metrics.pdf),
[rationale](DESIGN_DECISIONS.md) and [Q&A](QA_PREPARATION.md).

```sh
.venv/bin/python scripts/evaluate.py --mode fixed --genome results/phase-cd/diagnostic-genome.json --seeds 42 --trace --output results/phase-cd/diagnostic.jsonl
PYTHONPATH=src TEST_WEBOTS=1 .venv/bin/python -m unittest discover -s tests -v
```

[Diagnostic genome, physical trace and tests](../results/phase-cd/).

## Phase E · PARTIAL

The evolutionary loop now evaluates common seeded layouts using persistent,
isolated Webots workers. Tournament selection keeps one reevaluated elite.
Gaussian mutation runs after optional arithmetic crossover. Only a generation's
training winner enters full-layout validation. Atomic generation checkpoints
contain episode metrics, population, RNG state and the next generation.

The first physical pilot evaluated 32 fixed training episodes and 10 full
validation episodes with two workers. Generation wall times were 142.44 s and
71.10 s. Best training fitness increased from 0.0022 to 0.0549, with zero
collection in both generations. The pilot started from an uncommitted source
snapshot as recorded in its manifest. This checks execution and partial
progress. The randomized continuation, tuning and matched final runs remain.

```sh
.venv/bin/python scripts/train.py --output results/phase-e/curriculum --seed 11 --population 8 --episodes 2 --workers 2 --curriculum fixed:2 single:2 full:2 --stop-after 2
.venv/bin/python scripts/plots.py --output results/phase-e/pilot-figures --run results/phase-e/curriculum --replay results/phase-cd/diagnostic.jsonl
```

[Pilot checkpoints and figures](../results/phase-e/) ·
[Independent Phase B review](submission/REVIEW_PHASE_B.md) ·
[Phase C/D CI](https://github.com/pratikadhikari-de/evolutionary-bucket-clearing/actions/runs/49026621370)

### Worker scaling and final budget

The same physical workload of 24 noisy full-layout episodes was evaluated at
each worker count. At every count, all 24 cases matched the one-worker reference
exactly after removing timing fields, including all 16 traced witness repeats.

| Workers | Episodes/h | Median episode (s) | Peak RSS (GiB) | Batch wall (s) |
|---:|---:|---:|---:|---:|
| 1 | 437 | 9.40 | 0.57 | 197.71 |
| 2 | 829 | 10.40 | 1.12 | 104.21 |
| 4 | 1,254 | 12.52 | 2.28 | 68.90 |
| 6 | 1,926 | 10.24 | 3.37 | 44.85 |
| 8 | 2,539 | 9.35 | 4.50 | 34.03 |

Eight workers gave the highest tested throughput, 36.48 aggregate simulated
seconds per wall-clock second. The batch consumed 292.17 process-tree CPU
seconds. Python camera feature extraction took 6.22 summed worker-seconds and
ANN inference 0.63. Full Webots rendering and physics are covered by total
episode timing. The five timed batches used 449.69 wall-clock seconds and
1,325.94 process-tree CPU seconds. Startup added 63.31 wall-clock seconds.

The deadline study uses [the reduced configuration](../results/deadline-config.json).
It schedules 640 training and 200 full validation episodes across two matched
variants with five paired seeds, eight genomes, two episodes per genome, and
four generations (one fixed, one randomized single-bucket, two full).
The benchmark projects 20 minutes of batch work plus startup, generation barriers,
retries and analysis. Ten unseen layouts per variant's primary champion are
reserved. The first study attempt stopped after a Webots socket timeout and
one unsuccessful fresh-process retry. The restarted study records a repeated
failure as a missing observation and excludes incomplete candidates from
selection. A validation panel with a missing observation cannot qualify.

```sh
.venv/bin/python scripts/benchmark.py --output results/phase-e/benchmark --workers 1 2 4 6 8
.venv/bin/python scripts/plots.py --output results/phase-e/benchmark-figures --benchmark results/phase-e/benchmark
```

[Benchmark JSON records](../results/phase-e/benchmark/) ·
[Throughput plot](../results/phase-e/benchmark-figures/compute.pdf) ·
[Measured throughput CSV](../results/phase-e/benchmark-figures/benchmark.csv)

## Deadline checkpoint · E/F/G in progress

The matched seed 23 runs reached all four generation checkpoints. Mutation
recorded 61 training and 20 validation episodes. Crossover recorded 63
training and 19 validation episodes. Five additional checkpointed requests
failed to return simulator measurements after a retry. The early seed 11
failures and the remaining checkpoints are preserved alongside the study.
In 60 full-layout seed 23 training episodes, eight removed a bucket and
all eight ended with a boundary violation. Both selected validation means
were 0% removal. The paired comparison and final study are **PARTIAL**.

The [graphical evidence index](../results/scenarios/README.md) records the
fixed evolved success and a separate randomized seven-bucket replay that
removed one bucket at 7.248 s and crossed the robot boundary at 8.064 s.
Frames carry simulation times and pose metadata. The
[experimental summary](../results/FINAL_EXPERIMENT_SUMMARY.md) links the
camera and light traces, trajectory plots, raw checkpoints and scalar CSV.
The first eight completed generation checkpoints took 10.17 wall minutes.
Fifteen numerical regressions passed locally, with the physical integration
test reserved for the standalone package check.

The latest review source is integrated. The report retains the eight required
sections, the specified author and instructor, and the student-use logo in
the local report.

- **PASS** · A mutated pilot offspring (evolution seed 131, generation index 1,
  member 2, sigma 0.10) cleared the fixed layout in 6.096 simulated seconds,
  and a graphical replay cleared it in 6.048 seconds. [Genome, raw replay,
  screenshot and plots](../results/scenarios/tuning-fixed/). This is one
  curriculum success. Full validation for both pilot-generation winners had
  zero clearance. The sigma comparison is incomplete.
- **PARTIAL** · Eight-worker paired study resumed with a 30-second Webots
  communication timeout after the initial 120-second failure and retry.
  Settings and seeds are fixed. The successful-test archive will be generated
  only from measured records.
- **PASS** · 15 local non-Webots regression tests passed in 0.105 seconds,
  including exclusion of candidates that lack a paired measurement.

```sh
BUCKET_WEBOTS_EPISODE_TIMEOUT=30 python scripts/study.py final --config results/deadline-config.json \
  --output results/final --workers 8 --resume --keep-going
python scripts/evaluate.py --mode fixed --genome results/scenarios/tuning-fixed/genome.json \
  --seeds 376851 --noise-seed 1535838 --gui --trace \
  --image results/scenarios/tuning-fixed/webots.jpg --output results/scenarios/tuning-fixed/replay.json
```

## Second matched seed and validation freeze

The seed 37 mutation and crossover runs reached four checkpoints apiece.
The [frozen test selection](../results/held-out/frozen.json) was written
before the test set was opened. It selected the seed 37 genome from each
configuration using the full-layout validation panels. Six planned runs
were incomplete when the selection was frozen. The freeze schedules ten
predefined layouts for each selected genome.

The [graphical wall-contact replay](../results/scenarios/wall-timeout/)
recorded 0 of 7 buckets removed at 60 simulated seconds, with 93 contact
events and no boundary violation. Opposite wheel commands occurred in 198
of 314 recorded samples (63.1%). The robot travelled across the arena in
this episode. The held-out analysis measures persistent turning separately.

```sh
python scripts/held_out.py --study results/final --output results/held-out --allow-partial --freeze-only
python scripts/plots.py --replay results/scenarios/wall-timeout/replay.json \
  --output results/scenarios/wall-timeout/figures
```

## Held-out evaluation · PASS for measurement coverage

The deadline study stopped after five completed runs, three mutation-only
and two crossover-plus-mutation. Seeds 23 and 37 are the two matched pairs.
Mutation seed 51 finished while the validation selection was already frozen.
The run checkpoints contain 314 valid training episodes, 99 valid
validation episodes and seven missing measurements. The 20 saved generation
checkpoints account for 20.37 elapsed minutes and 366.50 minutes of
simulated time. The stopped runs and simulator retries remain in the logs.

The held-out set contained ten unseen layouts. The frozen selection
returned 10 valid mutation trials and nine valid crossover trials.
All 19 ended at the 60-second limit with zero collections and zero
boundary exits. The remaining crossover request was a simulator error.
Eight mutation trials and six crossover trials met the recorded compact
turning criterion. Both final configurations had zero mean validation
removal on the two matched seeds. The crossover effect is inconclusive.
The [experiment summary](../results/FINAL_EXPERIMENT_SUMMARY.md),
[motion table](../results/figures/held-out-motion.csv) and
[compressed traces](../results/held-out/episodes/) carry the measurements.

```sh
python scripts/held_out.py --study results/final --output results/held-out --workers 8
python scripts/plots.py --study results/final --tuning results/tuning \
  --benchmark results/phase-e/benchmark --test results/held-out --output results/figures
python scripts/summarize.py --results results --output results/FINAL_EXPERIMENT_SUMMARY.md
```

## Final mutation pilots and standalone verification

The shared two-generation protocol used evolution seed 131, eight genomes,
one fixed-layout episode per genome and five independent full-layout
validation episodes for the generation winner. Last-generation training
removal was 3/8 for sigma 0.10, 4/7 measured for sigma 0.20 and 4/8
for sigma 0.40. One sigma 0.20 request failed after a fresh simulator retry.
All three validation panels recorded 0% removal. The pilots establish no
preferred sigma for the full task. The study used the prechosen sigma 0.20.

```sh
python scripts/train.py --config results/tuning/sigma-0.10/config.json \
  --output /tmp/sigma-020 --seed 131 --variant mutation --workers 3 \
  --population 8 --episodes 1 --validation-mode full \
  --curriculum fixed:3 single:2 full:2 --sigma 0.20 --stop-after 2
TEST_WEBOTS=1 PYTHONPATH=src python -m unittest discover -s tests -v
```

The extracted staging preview installed the pinned dependencies into a
fresh virtual environment and fetched the official e-puck assets. All 16
tests passed, including repeated physical Webots episodes, in 7.963 s
on the standalone rerun. A separate [turning failure replay](../results/scenarios/README.md#held-out-turning-in-place-failure)
has four rendered frames. Its virtual-display replay stopped after a
socket timeout, and the complete trajectory is from the measured
headless episode with the same genome and seeds.

The standalone crossover smoke run saved generation 1, resumed to
generation 2 and loaded its saved genome in an additional seeded Webots
episode. That controller timed out at 60 simulated seconds with 0 of 1
removed. [Physical test and training logs](../results/verification/).

The final ZIP check exposed a mismatch when exporting mixed-version pilot
checkpoints. The CSV exporter now retains fields added in later records
and leaves older cells blank. A regression test covers this case.
Tuning figure order is deterministic by sigma directory.

## Task-sheet traceability

| Requirement | Status | Evidence or open work |
|---|---|---|
| Webots, physical robot and buckets, GUI and headless | PASS | Phase A builds, receipts and viewport image |
| 2 m arena, four 0.30 m gaps, central 0.80/0.50/0.05 m T, north-west light | PASS | Generated world, physical tests and viewport |
| Random robot position and heading, circular differential drive, stock radius justified | PASS | Seeded tests and stock footprint discussion above |
| 3–7 randomly placed 0.05 m buckets and repeatable environments | PASS | Placement sweep and full-worker repeats |
| Eight IR, two front lights, bucket sensor; noisy sensors and motors | PASS | Camera ordering, front-light contrast and noisy paired reset |
| 60-second limit, early clearance, robot remains inside | PASS | Randomized timeouts, fixed clearance and boundary guard |
| Task 1 · ANN architecture, genotype size/range, mapping figure, memory discussion | PASS | Saved ANN physically verified, network diagram and hand calculation |
| Task 2 · Normalized fitness, partial completion, aggregation, at least two exploit checks | PASS | Episode and cross-layout tests with distance comparison figure |
| Task 3 · Parent and survivor selection, pressure, crossover comparison and competing conventions | PARTIAL | Operators tested, paired comparison from three seeds |
| Task 4 · Mutation math and exploration trade-offs | PARTIAL | Three short sigma pilots with matched seeds, full-layout validation all zero |
| Task 5 · Full EA, pseudocode, diagram, parameter evidence and compute cost | PARTIAL | First physical evolutionary pilot, checkpoint and plots |
| Task 6 · Five independent runs per final configuration, average best/mean curves with spread | PARTIAL | Three runs per configuration with seeds 23, 37 and 51 |
| Task 6 · At least five unseen layouts, removal and completion-time distributions, observation-based behaviour analysis | PASS | Nineteen valid evaluations across ten layouts, one simulator error, all valid episodes timed out |
| Task 7 · Three genuine, diverse successes, replay and position in the test distribution | PARTIAL | One fixed training success reproduced in GUI |
| Modular code, function docstrings, central configuration and install guide | PASS | Source and scripts staged with pinned dependencies, verified standalone tests |
| One-command seeded experiments, saved genomes, metrics, plots, GUI/headless replay | PARTIAL | Baseline commands and receipts available |
| Reproducible code, pinned dependencies, raw data, resulting figures | PASS | Standalone staging, raw receipts, scripts and generated figures |
| 10–15 page report plus appendices | PARTIAL | Integrated eight-section source, measured final results pending |
| 20–30 minute presentation including Q&A and live random-seed demonstration | NOT STARTED | Requires real controller and analysis |
| AI assistance disclosure and every team member able to explain AI-generated work | PARTIAL | [Disclosure](AI_ASSISTANCE.md) started, student reviews pending |

## Deadline recovery · Phase G PARTIAL

This update supersedes earlier completion counts. A seed 11 retry encountered
a repeated worker timeout and was stopped before a new checkpoint to prioritize
the third matched pair. See `results/resume.log` and `results/final/mutation-11.log`.
No missing result was scored. With the original environment and 30 s socket timeout,
`python scripts/train.py --output results/final/crossover-51 --config results/final/config.json --seed 51 --variant crossover --workers 8`
completed 64 training and 20 validation episodes without infrastructure errors
in 138.09 s including startup. Two fixed training clearances, zero validation removals.
The initial population, schedule and configuration matched mutation-51 by JSON comparison.
The README plots and summary commands regenerated `results/figures/` and
`results/FINAL_EXPERIMENT_SUMMARY.md`. Three paired validation differences
were 0 pp (sign-flip p = 1). Seeds 11 and 79 remain incomplete for both variants.
The original test freeze is unchanged. Unit discovery passed 18 tests with
the optional physical integration test skipped in this check.

## Supplemental screen · implementation PASS, measurements pending

`scripts/shortlist.py` selected eight distinct saved offspring using training
records only. See `results/shortlist/plan.json` for hashes, checkpoint members
and disjoint validation/test seeds. The README command started eight workers.
`scripts/build_submission.py` stages the extra evidence. From a separate ZIP
extraction in /tmp, with the existing Python environment and copied Webots
assets, `PYTHONPATH=src TEST_WEBOTS=1 python -m unittest discover -s tests -v`
passed 19 tests in 17.064 s, including physical reset, actuation, sensors
and the selection exclusions. See `results/verification/shortlist-webots-tests.log`.

## Supplemental screen · complete measurements PARTIAL

The screen took 302 wall seconds including startup and retries, with 2573.328
simulated seconds returned. See `results/shortlist.log`. Of 40 validation
requests, 37 returned physical outcomes, 3 failed twice and one unsafe
removal received no success credit. Candidates 4 and 5 both had zero
violations, zero removals and one compact spin in five trials. Summed
net progress broke the tie (−0.009399 versus −0.009859). Candidate 4 was
frozen before opening the separate eight-layout panel. It recorded 0/41
buckets, six timeouts, two boundary exits, three compact spins and 33 contacts.
Different panels preclude a paired improvement claim. No new success was
obtained. The original freeze is unchanged. The updated summary lists
outstanding requirements. The README reproduction commands regenerate
the plots from raw trials in `results/shortlist/`. No report changes.

## Final archive verification · PASS

`python scripts/build_submission.py --stage submission/final-code-evidence --output submission/evolutionary-robotics-final.zip`
created a local code and evidence archive with 451 files. SHA-256
`7f0713e2d96643c1bc29991663c04eb32a33c8db6fb551cde65a1a0ab1173658`.
CRC checks, all 68 compressed JSON receipts, source-to-archive byte
comparisons, function docstrings and the exclusion checks passed.
An independent extraction in /tmp used the existing pinned interpreter and
a copy of the cached upstream assets. All 19 tests passed in 7.975 s with
TEST_WEBOTS=1. The README plot and summary commands and the shortlist
command with --plan-only reproduced the primary generated figures,
tables, summary and plan byte for byte. GitHub Actions run 49033965495
passed for 51fce5d. The archive excludes the report and presentation.
