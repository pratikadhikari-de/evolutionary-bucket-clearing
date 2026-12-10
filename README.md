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
make -C baseline/e-puck/controllers/e-puck
"$WEBOTS_HOME/webots" --mode=realtime --stdout --stderr baseline/e-puck/worlds/e-puck.wbt
```

You can also open `baseline/e-puck/worlds/e-puck.wbt` from the Webots desktop
application after building the controller. Press Play if the simulation is
paused. The e-puck should drive around the arena and the console should report
wheel odometry.

## Assignment starting point

The sample uses a 2 m by 2 m practice arena and five wooden boxes. The next
milestone is an assignment-specific world that demonstrates a single
reproducible bucket push through a gap. It will be the starting point for the
seeded layouts and for evaluating controllers evolved by the team.

## Upstream

The sample world, C controller, and Makefile are copied unchanged from
[Cyberbotics Webots R2025a, commit `c6793d8`](https://github.com/cyberbotics/webots/tree/c6793d8f7230a311c4bc2a3101d9f1a8bc0aa01b/projects/robots/gctronic/e-puck).
The included [Apache 2.0 license](baseline/e-puck/LICENSE) applies to these
sample files. The world resolves its robot and other PROTO models from the
Webots installation through `webots://` references.
