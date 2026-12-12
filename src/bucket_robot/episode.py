"""Run independent physical episodes and expose ground truth only as telemetry."""

from dataclasses import asdict
from time import perf_counter

import numpy as np

from .arena import crossed_gap, sample_layout
from .sensors import Devices
from .world import bucket_node


class EpisodeRunner:
    """Reuse a Webots instance while resetting robot, buckets and noise per episode."""

    def __init__(self, supervisor, config):
        """Bind scene handles and save the stock robot's starting joint state."""
        self.supervisor = supervisor
        self.config = config
        self.cfg = config["simulation"]
        self.control_ms = self.cfg["control_ms"]
        physics_ms = int(supervisor.getBasicTimeStep())
        episode_ms = round(self.cfg["episode_seconds"] * 1000)
        if (self.control_ms <= 0 or episode_ms <= 0 or self.control_ms % physics_ms
                or episode_ms % self.control_ms or self.cfg["trajectory_every_ticks"] < 1):
            raise ValueError("Control and episode durations must align with the physics timestep")
        self.robot = supervisor.getSelf()
        self.translation = self.robot.getField("translation")
        self.rotation = self.robot.getField("rotation")
        self.children = supervisor.getRoot().getField("children")
        self.buckets = []
        self.devices = Devices(supervisor, config["sensors"], self.control_ms)
        self.devices.drive((0, 0))
        self.robot.saveState("start")

    def initialize(self, layout):
        """Restore the robot, replace physical buckets and refresh the device samples."""
        for bucket in self.buckets:
            bucket.remove()
        self.robot.loadState("start")
        self.translation.setSFVec3f([*layout.robot_xy, 0])
        self.rotation.setSFRotation([0, 0, 1, layout.yaw])
        for index, point in enumerate(layout.buckets):
            self.children.importMFNodeFromString(-1, bucket_node(index, point, self.cfg))
        self.buckets = [self.supervisor.getFromDef(f"BUCKET_{index}") for index in range(len(layout.buckets))]
        if any(bucket is None for bucket in self.buckets):
            raise RuntimeError("Bucket PROTO import failed")
        self.supervisor.simulationResetPhysics()
        self.devices.enable_velocity_control()
        self.step()

    def step(self):
        """Advance one control interval or report an unexpected simulator shutdown."""
        if self.supervisor.step(self.control_ms) == -1:
            raise RuntimeError("Webots ended during the episode")

    def run(self, request, policy):
        """Evaluate one observation-only policy and return per-episode JSON-compatible evidence."""
        started = perf_counter()
        mode = request["mode"]
        layout = sample_layout(self.cfg, mode, request["environment_seed"])
        noise_seed = request["noise_seed"]
        noise = request.get("noise", True)
        record = request.get("trace", False)
        sensor_seed, motor_seed = np.random.SeedSequence(noise_seed).spawn(2)
        sensor_rng, motor_rng = np.random.default_rng(sensor_seed), np.random.default_rng(motor_seed)
        self.initialize(layout)
        previous_buckets = [bucket.getPosition()[:2] for bucket in self.buckets]
        trajectory = []
        collection = {}
        collision_frames = 0
        collisions = 0
        was_touching = False
        elapsed = 0.0
        termination = "timeout"
        sensor_seconds = 0.0
        policy_seconds = 0.0
        self.devices.camera_seconds = 0.0
        n_ticks = round(self.cfg["episode_seconds"] * 1000) // self.control_ms
        requested_frames = request.get("frames", {})
        exported = []

        def capture(tick, robot_xy, buckets_xy):
            """Record a requested Webots viewport and its physical state."""
            if path := requested_frames.get(str(tick)):
                self.supervisor.exportImage(path, 95)
                exported.append({"file": path, "t": tick * self.control_ms / 1000,
                                 "robot_xy": robot_xy, "bucket_xy": buckets_xy})

        capture(0, self.robot.getPosition()[:2], previous_buckets)

        for tick in range(n_ticks):
            sample_start = perf_counter()
            clean, observation = self.devices.observe(sensor_rng, noise)
            policy_start = perf_counter()
            sensor_seconds += policy_start - sample_start
            speeds = policy(observation)
            policy_seconds += perf_counter() - policy_start
            applied = self.devices.drive(speeds, motor_rng if noise else None)
            if record and tick % self.cfg["trajectory_every_ticks"] == 0:
                trajectory.append({"t": elapsed, "robot_xy": self.robot.getPosition()[:2],
                                   "bucket_xy": previous_buckets, "clean": clean.tolist(),
                                   "observation": observation.tolist(), "wheels": applied.tolist()})
            self.step()
            elapsed = (tick + 1) * self.control_ms / 1000
            robot_xy = self.robot.getPosition()[:2]
            bucket_xy = [bucket.getPosition()[:2] for bucket in self.buckets]
            capture(tick + 1, robot_xy, bucket_xy)
            for index, (previous, current) in enumerate(zip(previous_buckets, bucket_xy, strict=True)):
                if index not in collection and (side := crossed_gap(previous, current, self.cfg)):
                    collection[index] = {"bucket": index, "side": side, "t": elapsed}
            previous_buckets = bucket_xy
            touching = any(contact.getPoint()[2] > 0.002 for contact in self.robot.getContactPoints(True))
            collision_frames += touching
            collisions += touching and not was_touching
            was_touching = touching
            if max(map(abs, robot_xy)) + self.cfg["robot_clearance_radius_m"] > self.cfg["half_width_m"]:
                termination = "boundary"
                break
            if len(collection) == len(self.buckets):
                termination = "complete"
                break

        self.devices.drive((0, 0))
        if record:
            trajectory.append({"t": elapsed, "robot_xy": robot_xy, "bucket_xy": bucket_xy})
        return {
            "request": request,
            "layout": asdict(layout),
            "initial_buckets": len(self.buckets),
            "removed_buckets": len(collection),
            "percentage_removed": 100 * len(collection) / len(self.buckets),
            "elapsed_simulated_seconds": elapsed,
            "termination": termination,
            "complete": termination == "complete",
            "boundary_violation": termination == "boundary",
            "collisions": collisions,
            "collision_frames": collision_frames,
            "final_robot_xy": robot_xy,
            "final_bucket_xy": bucket_xy,
            "collections": list(collection.values()),
            "trajectory": trajectory,
            "episode_wall_seconds": perf_counter() - started,
            "sensor_seconds": sensor_seconds,
            "camera_seconds": self.devices.camera_seconds,
            "policy_seconds": policy_seconds,
            **({"frames_exported": exported} if requested_frames else {}),
        }
