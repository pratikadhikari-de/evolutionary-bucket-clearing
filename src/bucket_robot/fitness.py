"""Score physical collection plus obstacle-aware net bucket progress."""

import heapq
from math import hypot, sqrt

import numpy as np

from .arena import walls


def direct_distances(point, simulation):
    """Return Euclidean and Manhattan distances to the nearest feasible gap segment."""
    x, y = map(abs, point)
    half = simulation["half_width_m"]
    opening = simulation["gap_half_width_m"] - simulation["bucket_radius_m"]
    east = (abs(half - x), max(y - opening, 0))
    north = (abs(half - y), max(x - opening, 0))
    return min(hypot(*east), hypot(*north)), min(sum(east), sum(north))


class DistanceField:
    """Eight-connected shortest bucket-centre distances on a static grid."""

    def __init__(self, simulation, spacing):
        """Run multi-source Dijkstra from gap cells along collision-free grid edges."""
        self.half = half = simulation["half_width_m"]
        divisions = round(2 * half / spacing)
        if divisions < 2:
            raise ValueError("Distance grid needs at least two cells across the arena")
        self.step = 2 * half / divisions
        self.coords = np.linspace(-half, half, divisions + 1)
        x, y = np.meshgrid(self.coords, self.coords, indexing="ij")
        radius = simulation["bucket_radius_m"]
        clearance = simulation["gap_half_width_m"] - radius
        accessible = np.ones(x.shape, dtype=bool)
        padding = self.step / sqrt(2)
        for wall in walls(simulation):
            dx = np.maximum(0, abs(x - wall.x) - wall.width / 2)
            dy = np.maximum(0, abs(y - wall.y) - wall.depth / 2)
            accessible &= np.hypot(dx, dy) >= radius + padding - 1e-12
        goals = accessible & (((abs(x) == half) & (abs(y) <= clearance))
                              | ((abs(y) == half) & (abs(x) <= clearance)))
        if not goals.any():
            raise ValueError("Distance grid has no bucket-clear exit")
        self.distances = distances = np.full(x.shape, np.inf)
        distances[goals] = 0
        queue = [(0.0, int(i), int(j)) for i, j in np.argwhere(goals)]
        steps = [(di, dj, self.step * hypot(di, dj)) for di in (-1, 0, 1)
                 for dj in (-1, 0, 1) if di or dj]
        while queue:
            current, i, j = heapq.heappop(queue)
            if current > distances[i, j]:
                continue
            for di, dj, cost in steps:
                a, b = i + di, j + dj
                if (0 <= a <= divisions and 0 <= b <= divisions and accessible[a, b]
                        and accessible[a, j] and accessible[i, b] and current + cost < distances[a, b]):
                    distances[a, b] = current + cost
                    heapq.heappush(queue, (current + cost, a, b))
        finite_i, finite_j = np.where(np.isfinite(distances))
        self.open_points = np.column_stack((self.coords[finite_i], self.coords[finite_j]))
        self.open_distances = distances[finite_i, finite_j]

    def __call__(self, point):
        """Interpolate locally, projecting to the closest reachable cells near walls."""
        position = (np.asarray(point) + self.half) / self.step
        i, j = np.clip(np.floor(position).astype(int), 0, len(self.coords) - 2)
        a, b = np.clip(position - (i, j), 0, 1)
        corners = self.distances[i:i + 2, j:j + 2]
        if np.isfinite(corners).all():
            return float(np.array([1 - a, a]) @ corners @ np.array([1 - b, b]))
        squared = np.square(self.open_points - point).sum(axis=1)
        nearest = np.argmin(squared)
        return float(self.open_distances[nearest] + sqrt(squared[nearest]))


def score_episode(result, distance, config):
    """Compute collection, bounded net progress and the safety override."""
    initial = result["layout"]["buckets"]
    final = result["final_bucket_xy"]
    removed = {event["bucket"] for event in result["collections"]}
    if not initial or any(index < 0 or index >= len(initial) for index in removed):
        raise ValueError("Invalid collection IDs or empty initial episode")
    removal = len(removed) / len(initial)
    total = 0.0
    for index, (start, end) in enumerate(zip(initial, final, strict=True)):
        if index not in removed:
            before, after = distance(start), distance(end)
            total += np.clip((before - after) / max(before, config["epsilon_m"]), -1, 1)
    progress = float(total / len(initial))
    shaped = removal + config["progress_weight"] * progress
    score = config["boundary_override"] if result["boundary_violation"] else shaped
    return {"fitness": score, "removal_fraction": removal, "remaining_progress": progress,
            "safe_shaped_fitness": shaped}
