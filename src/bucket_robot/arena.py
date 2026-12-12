"""Planar geometry shared by seeded placement, the Webots world and scoring."""

from dataclasses import dataclass
import json
from math import hypot, pi
from pathlib import Path
from random import Random


ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "configs" / "assignment.json"


def load_config(path=CONFIG_PATH):
    """Read the central simulator and experiment configuration."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


@dataclass(frozen=True)
class Wall:
    """The horizontal rectangle occupied by a Webots wall."""

    name: str
    x: float
    y: float
    width: float
    depth: float

    def distance(self, point):
        """Return the distance from a point to the closed rectangle."""
        dx = max(0.0, abs(point[0] - self.x) - self.width / 2)
        dy = max(0.0, abs(point[1] - self.y) - self.depth / 2)
        return hypot(dx, dy)


@dataclass(frozen=True)
class Layout:
    """Initial robot pose and ordered bucket centres in ENU coordinates."""

    robot_xy: tuple
    yaw: float
    buckets: tuple


def walls(cfg):
    """Build four gapped sides and the two rectangles of the T."""
    half = cfg["half_width_m"]
    gap = cfg["gap_half_width_m"]
    thickness = cfg["wall_thickness_m"]
    outside = half + thickness / 2
    middle = (half + gap) / 2
    length = half - gap
    stem = cfg["t_stem_m"]
    return (
        Wall("east south", outside, -middle, thickness, length),
        Wall("east north", outside, middle, thickness, length),
        Wall("west south", -outside, -middle, thickness, length),
        Wall("west north", -outside, middle, thickness, length),
        Wall("north west", -middle, outside, length, thickness),
        Wall("north east", middle, outside, length, thickness),
        Wall("south west", -middle, -outside, length, thickness),
        Wall("south east", middle, -outside, length, thickness),
        Wall("central T bar", 0, stem / 2, cfg["t_bar_m"], thickness),
        Wall("central T stem", 0, -thickness / 2, thickness, stem),
    )


def sample_layout(cfg, mode, seed):
    """Draw a reproducible layout using bounded rejection sampling in metres."""
    if mode == "fixed":
        return Layout(tuple(cfg["fixed_robot_xy"]), 0.0, (tuple(cfg["fixed_bucket_xy"]),))
    if mode not in {"single", "full"}:
        raise ValueError(f"Unknown curriculum mode {mode!r}")
    rng = Random(seed)
    walls_in_scene = walls(cfg)
    count = 1 if mode == "single" else rng.randint(*cfg["bucket_count"])
    margin = cfg["placement_margin_m"]
    placed = []

    for radius in [cfg["robot_clearance_radius_m"]] + [cfg["bucket_radius_m"]] * count:
        limit = cfg["half_width_m"] - radius - margin
        if limit <= 0:
            raise ValueError("Arena dimensions leave no placement area")
        for _ in range(cfg["placement_attempts"]):
            point = (rng.uniform(-limit, limit), rng.uniform(-limit, limit))
            if any(wall.distance(point) < radius + margin for wall in walls_in_scene):
                continue
            if any(hypot(point[0] - x, point[1] - y) < radius + other + margin
                   for (x, y), other in placed):
                continue
            placed.append((point, radius))
            break
        else:
            raise ValueError(f"Cannot place object {len(placed) + 1} for layout seed {seed}")
    return Layout(placed[0][0], rng.uniform(-pi, pi), tuple(point for point, _ in placed[1:]))


def crossed_gap(previous, current, cfg):
    """Return the first boundary crossed if it falls in a bucket-clear gap."""
    half = cfg["half_width_m"]
    clearance = cfg["gap_half_width_m"] - cfg["bucket_radius_m"]
    crossings = []
    for axis, sign, name in ((0, 1, "east"), (0, -1, "west"),
                             (1, 1, "north"), (1, -1, "south")):
        start, end = sign * previous[axis], sign * current[axis]
        if start <= half < end:
            fraction = (half - start) / (end - start)
            lateral = previous[1 - axis] + fraction * (current[1 - axis] - previous[1 - axis])
            crossings.append((fraction, abs(lateral) <= clearance, name))
    if crossings:
        _, valid, side = min(crossings)
        if valid:
            return side
    return None
