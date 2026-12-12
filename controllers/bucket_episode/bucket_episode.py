"""Webots controller entry point for evaluation and visual playback."""

import json
import os
from pathlib import Path
import socket
import sys

from controller import Supervisor

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from bucket_robot.arena import CONFIG_PATH, load_config
from bucket_robot.ann import Network
from bucket_robot.episode import EpisodeRunner


def select_policy(request, config):
    """Choose a named diagnostic controller that accepts only onboard observations."""
    name = request["policy"]
    if name == "ann":
        model = config["ann"]
        return Network(request["genome"], model["shape"], model["gene_bounds"],
                       config["sensors"]["max_wheel_speed_rad_s"])
    if name == "stop":
        speeds = (0.0, 0.0)
    elif name == "straight-baseline":
        speeds = (config["sensors"]["smoke_wheel_speed_rad_s"],) * 2
    else:
        raise ValueError(f"Unknown policy {name!r}")

    def constant(_observation):
        """Return fixed wheel commands for physics diagnostics."""
        return speeds

    return constant


def main():
    """Serve evaluations on a private socket or pause after a standalone GUI diagnostic."""
    robot = Supervisor()
    config = load_config(os.environ.get("BUCKET_CONFIG", CONFIG_PATH))
    runner = EpisodeRunner(robot, config)
    address = os.environ.get("BUCKET_WORKER_SOCKET")
    if not address:
        request = {"mode": "fixed", "environment_seed": 1, "noise_seed": 2,
                   "policy": "straight-baseline", "noise": False}
        print(json.dumps(runner.run(request, select_policy(request, config))), flush=True)
        robot.simulationSetMode(Supervisor.SIMULATION_MODE_PAUSE)
        return
    with socket.socket(socket.AF_UNIX) as channel:
        channel.connect(address)
        with channel.makefile("rwb") as stream:
            for line in stream:
                request = json.loads(line)
                if request is None:
                    robot.simulationQuit(0)
                    return
                result = runner.run(request, select_policy(request, config))
                if request.get("image"):
                    robot.exportImage(request["image"], 95)
                stream.write(json.dumps(result, allow_nan=False).encode() + b"\n")
                stream.flush()
                if request.get("pause"):
                    robot.simulationSetMode(Supervisor.SIMULATION_MODE_PAUSE)
                    return


if __name__ == "__main__":
    main()
