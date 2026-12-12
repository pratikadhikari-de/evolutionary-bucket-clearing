"""Convert onboard Webots devices to a stable, bounded observation vector."""

from time import perf_counter

import numpy as np


def orange_features(bgra, width, height, cfg):
    """Measure orange pixel coverage in the physical camera's left, middle and right thirds."""
    pixels = np.frombuffer(bgra, dtype=np.uint8).reshape(height, width, 4)
    blue, green, red = pixels[:, :, :3].transpose(2, 0, 1)
    orange = (
        (red >= cfg["orange_red_min"])
        & (green >= cfg["orange_green_min"])
        & (red >= cfg["orange_red_over_green_min"] * green)
        & (green >= cfg["orange_green_over_blue_min"] * blue)
    )
    coverage = np.array([tile.mean() for tile in np.array_split(orange, 3, axis=1)])
    return np.clip(coverage / cfg["orange_tile_full_scale"], 0, 1)


class Devices:
    """Expose only the configured sensor features and two wheel commands."""

    def __init__(self, robot, cfg, control_ms):
        """Enable the eight IR sensors, two lights and front camera."""
        self.cfg = cfg
        self.proximity = [robot.getDevice(name) for name in cfg["proximity_names"]]
        self.lights = [robot.getDevice(name) for name in cfg["light_names"]]
        self.camera = robot.getDevice("camera")
        self.camera_size = self.camera.getWidth(), self.camera.getHeight()
        self.camera_seconds = 0.0
        if len(self.proximity) != 8 or len(self.lights) != 2 or self.camera_size[0] < 3:
            raise ValueError("The controller requires eight IR sensors, two lights and three camera tiles")
        for device in [*self.proximity, *self.lights, self.camera]:
            device.enable(control_ms)
        self.motors = [robot.getDevice(f"{side} wheel motor") for side in ("left", "right")]
        self.speed_limit = min(cfg["max_wheel_speed_rad_s"], *(m.getMaxVelocity() for m in self.motors))
        self.observation_sd = np.repeat(
            [cfg["proximity_noise_sd"], cfg["light_noise_sd"], cfg["camera_noise_sd"]], [8, 2, 3],
        )

    def enable_velocity_control(self):
        """Restore wheel velocity control after reloading the robot's saved state."""
        for motor in self.motors:
            motor.setPosition(float("inf"))
        self.drive((0, 0))

    def observe(self, rng, noise):
        """Return clean and noisy observations in ps0–ps7, left/right light, L/C/R camera order."""
        ir_min = self.cfg["proximity_far_value"]
        ir_span = self.cfg["proximity_full_scale"] - ir_min
        proximity = [(sensor.getValue() - ir_min) / ir_span for sensor in self.proximity]
        light = [1 - sensor.getValue() / self.cfg["light_full_scale"] for sensor in self.lights]
        camera_start = perf_counter()
        camera = orange_features(self.camera.getImage(), *self.camera_size, self.cfg)
        self.camera_seconds += perf_counter() - camera_start
        clean = np.clip([*proximity, *light, *camera], 0, 1)
        measured = np.clip(clean + rng.normal(0, self.observation_sd), 0, 1) if noise else clean
        return clean, measured

    def drive(self, speeds, rng=None):
        """Apply independent Gaussian motor noise in rad/s and enforce hardware limits."""
        if rng is not None:
            speeds = np.asarray(speeds) + rng.normal(0, self.cfg["wheel_noise_sd_rad_s"], 2)
        applied = np.clip(speeds, -self.speed_limit, self.speed_limit)
        for motor, speed in zip(self.motors, applied, strict=True):
            motor.setVelocity(float(speed))
        return applied
