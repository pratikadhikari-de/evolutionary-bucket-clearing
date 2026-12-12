# Evolving a Bucket-Clearing Robot in Webots

This repository starts from the official Cyberbotics e-puck sample. Its
differential-drive robot and hand-coded obstacle-avoidance controller provide a
known baseline for checking that Webots can load the world, read the robot's
devices, and drive the wheels.

## Run the baseline

Install [Webots R2025a](https://github.com/cyberbotics/webots/releases/tag/R2025a),
Python 3.10 or later with venv support, a C compiler and GNU Make. For Linux
headless evaluation, install Xvfb and xauth. From the repository root, set
`WEBOTS_HOME` to the absolute path of the Webots installation. For example, an
Ubuntu package installation normally uses `/usr/local/webots`.

```sh
export WEBOTS_HOME=/usr/local/webots
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
make -C baseline/e-puck/controllers/e-puck
"$WEBOTS_HOME/webots" --mode=realtime --stdout --stderr baseline/e-puck/worlds/e-puck.wbt
```

For a portable release missing upstream sample assets, run
`python scripts/prepare_upstream_sample.py "$WEBOTS_HOME"` with a writable
installation. The helper uses the release's pinned source revision.

You can also open `baseline/e-puck/worlds/e-puck.wbt` from the Webots desktop
application after building the controller. Press Play if the simulation is
paused. The e-puck should drive around the arena and the console should report
wheel odometry.

## Assignment starting point

The original sample uses a 2 m by 2 m practice arena and five wooden boxes.
The assignment world is [bucket_push_smoke.wbt](worlds/bucket_push_smoke.wbt).
It has a 2 m by 2 m arena with four 0.30 m gaps, a central T-wall, a light in the
northwest corner, and one 0.05 m radius orange bucket. The stock e-puck uses its
0.037 m body radius. This differs from the assignment's 0.08 m default and lets
us reuse an existing robot and its physical model.

### Single-push check

Fetch the pinned e-puck model from Cyberbotics once per checkout. A standard
Webots package ships the simulator and robot sample worlds, but may need to
retrieve their PROTO definitions and textures separately.

```sh
python3 scripts/fetch_webots_robot.py
```

Open the assignment world in Webots, or launch it from the repository root.
It starts the e-puck facing the east opening, with the bucket between them.
The Python controller drives both wheels at a fixed speed and pauses the GUI
when it records the result.

```sh
"$WEBOTS_HOME/webots" --mode=realtime --stdout --stderr worlds/bucket_push_smoke.wbt
```

Set `BUCKET_SMOKE_IMAGE` to an absolute JPEG or PNG path to export the Webots
viewport when the bucket crosses the gap.

With Xvfb installed, run the same check in batch mode. The controller prints
the elapsed simulated time and both positions and exits Webots with the test
result. A pass requires the bucket centre to cross the east gap while the
robot footprint stays inside the arena.

```sh
BUCKET_SMOKE_QUIT=1 xvfb-run -a "$WEBOTS_HOME/webots" --batch --mode=fast \
  --no-rendering --stdout --stderr worlds/bucket_push_smoke.wbt
```

The smoke scene uses a fixed start pose and Webots seed 42. The controller's
position checks use the Webots Supervisor API to measure the trial. Its
fixed-wheel commands provide a baseline for real bucket contact and collection.

## Generated assignment episodes

With the same simulator and assets, run a seeded headless episode and save
measurements, including a trajectory and observations.

```sh
python scripts/evaluate.py --mode full --policy stop --seeds 42 17 --trace \
  --output results/layout-check.jsonl
PYTHONPATH=src TEST_WEBOTS=1 python -m unittest discover -s tests -v
```

Use `--mode fixed --policy straight-baseline` for a physical push check.
Add `--gui --pause` with one seed for a graphical run that stays open at
the end. The other curriculum mode, `single`, randomizes a single bucket
and the robot pose. Each evaluation accepts a separate `--noise-seed`.

## Run and resume evolution

`configs/assignment.json` contains the arena, device, model, scoring and
evolution settings. Use a new output directory for each run. These commands
assume an active environment and a configured `WEBOTS_HOME`.

```sh
python scripts/train.py --output /tmp/bucket-pilot --seed 11 --variant mutation \
  --workers 2 --population 8 --episodes 2 --curriculum fixed:2 single:2 full:2 --stop-after 2
python scripts/train.py --output /tmp/bucket-pilot --seed 11 --variant mutation \
  --workers 2 --population 8 --episodes 2 --curriculum fixed:2 single:2 full:2 --resume
python scripts/plots.py --run /tmp/bucket-pilot --output /tmp/bucket-pilot-plots
```

The full comparison runs five independent seeds per variant. Each pair
shares the initial population and training layout schedule. Only one
generation's winner enters validation. At the end, each run's best genome
is chosen by validation rank. Resume an interrupted study with the same
command and config plus `--resume`.

```sh
python scripts/study.py tuning --workers 8 --output /tmp/bucket-tuning
python scripts/study.py final --workers 8 --config /tmp/bucket-tuning/final-config.json \
  --output /tmp/bucket-final
python scripts/held_out.py --study /tmp/bucket-final --output /tmp/bucket-held-out --freeze-only
python scripts/held_out.py --study /tmp/bucket-final --output /tmp/bucket-held-out --workers 8
python scripts/plots.py --study /tmp/bucket-final --tuning /tmp/bucket-tuning \
  --test /tmp/bucket-held-out --output /tmp/bucket-figures
```

The held-out freeze records the selected controllers and disjoint seed pairs
before the test episodes run. Use the same config, mode and two seeds to
replay an exact episode. For example, the following commands replay a fixed
evolved controller, then start a new full layout with the same genome.

```sh
python scripts/evaluate.py --mode fixed --seeds 376851 --noise-seed 1535838 --gui --pause --trace \
  --genome results/scenarios/tuning-fixed/genome.json --output /tmp/bucket-evolved-replay.json
python scripts/evaluate.py --mode full --seeds "$(shuf -i 5000001-5999999 -n 1)" \
  --noise-seed "$(shuf -i 6000001-6999999 -n 1)" --gui --pause --trace \
  --genome results/scenarios/tuning-fixed/genome.json \
  --output /tmp/bucket-new-layout.jsonl
```

Reproduce the deadline study in a new directory using the committed settings.
If Webots repeatedly fails to return a measurement, the run stores the error
and excludes the affected candidate from that generation's selection.

```sh
BUCKET_WEBOTS_EPISODE_TIMEOUT=30 python scripts/study.py final --workers 8 \
  --config results/deadline-config.json --output /tmp/assignment-study --keep-going
python scripts/build_submission.py --stage /tmp/assignment-source \
  --output /tmp/evolutionary-robotics-code-evidence.zip
```

Regenerate the submitted plots and tables from raw data without Webots.
Use `--test` when the selected directory contains a held-out metrics index.

```sh
python scripts/plots.py --study results/final --tuning results/tuning \
  --test results/held-out --benchmark results/phase-e/benchmark \
  --output /tmp/assignment-figures
python scripts/summarize.py --results results --output /tmp/assignment-summary.md
```

See the [experimental evidence index](results/FINAL_EXPERIMENT_SUMMARY.md)
and [graphical replay instructions](results/scenarios/README.md).


## Additional screening under the deadline

The paired study completed seeds 23, 37 and 51 in both variants. Seeds 11 and
79 are incomplete. The original held-out freeze predates the third pair.
Recreate the separate screen from the saved training checkpoints in a new
directory. This uses the standard full arena for validation and testing.

```sh
BUCKET_WEBOTS_EPISODE_TIMEOUT=30 python scripts/shortlist.py --workers 8 \
  --results results --output /tmp/bucket-screen
```

The plan identifies each saved generation, member and genome hash.
Validation requires five measured trials with zero boundary exits.
The ranking favors removal, then fewer compact spins, then net progress.
A time limit with zero removals is still a failure. The screen does not
replace the earlier test panel. Each compressed JSON contains one raw trial,
including the trajectory when Webots returned measurements.

Candidate 4 was frozen on validation. It had zero removals on eight new
layouts. Replay the contact-heavy timeout or regenerate the supplemental plots.

```sh
python scripts/evaluate.py --mode full --gui --trace --pause \
  --config results/deadline-config.json --genome results/shortlist/genome.json \
  --seeds 4100003 --noise-seed 4101003 --output /tmp/shortlist-replay.jsonl
python scripts/plots.py --output /tmp/shortlist-figures --replay \
  results/shortlist/test-4-4100001.json.gz results/shortlist/test-4-4100002.json.gz \
  results/shortlist/test-4-4100003.json.gz results/shortlist/validation-1-4000001.json.gz
```

## Upstream

The sample world, C controller, and Makefile are copied unchanged from
[Cyberbotics Webots R2025a, commit `c6793d8`](https://github.com/cyberbotics/webots/tree/c6793d8f7230a311c4bc2a3101d9f1a8bc0aa01b/projects/robots/gctronic/e-puck).
The included [Apache 2.0 license](baseline/e-puck/LICENSE) applies to these
sample files. The imported sample retains the upstream `webots://` model
references. The assignment world uses downloaded copies of the separate
Webots robot assets, which retain their upstream licensing notices.
