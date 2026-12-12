# Evolving a Bucket-Clearing Robot in Webots

This repository starts from the official Cyberbotics e-puck sample. Its
differential-drive robot and hand-coded obstacle-avoidance controller provide a
known baseline for checking that Webots can load the world, read the robot's
devices, and drive the wheels.

## Run the baseline

Install [Webots R2025a](https://github.com/cyberbotics/webots/releases/tag/R2025a)
and a C compiler with GNU Make. From the repository root on Linux, set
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
position checks use the Webots Supervisor API solely to measure the trial.
This driving routine is a physics test. The next assignment stage adds
randomised layouts and evaluates an evolved ANN through the robot's sensors.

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

See the [development status](docs/DEVELOPMENT_STATUS.md) for measured results,
evidence, and the task-sheet requirements.

## Upstream

The sample world, C controller, and Makefile are copied unchanged from
[Cyberbotics Webots R2025a, commit `c6793d8`](https://github.com/cyberbotics/webots/tree/c6793d8f7230a311c4bc2a3101d9f1a8bc0aa01b/projects/robots/gctronic/e-puck).
The included [Apache 2.0 license](baseline/e-puck/LICENSE) applies to these
sample files. The imported sample retains the upstream `webots://` model
references. The assignment world uses downloaded copies of the separate
Webots robot assets, which retain their upstream licensing notices.
