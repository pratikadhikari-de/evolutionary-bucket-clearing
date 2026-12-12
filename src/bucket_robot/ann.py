"""Map a real-valued genome to an onboard, feedforward wheel policy."""

import json
from pathlib import Path

import numpy as np


def genome_length(shape):
    """Return the number of row-major weights and biases for a three-layer ANN."""
    inputs, hidden, outputs = shape
    return hidden * inputs + hidden + outputs * hidden + outputs


class Network:
    """Two affine transformations with tanh and symmetric wheel limits."""

    def __init__(self, genome, shape, gene_bounds, speed_limit):
        """Validate genes and decode W1, b1, W2 and b2 in that order."""
        self.genome = np.array(genome, dtype=np.float64, copy=True)
        if self.genome.shape != (genome_length(shape),) or not np.isfinite(self.genome).all():
            raise ValueError(f"Expected {genome_length(shape)} finite genes")
        low, high = gene_bounds
        if np.any((self.genome < low) | (self.genome > high)):
            raise ValueError("Genes exceed configured bounds")
        inputs, hidden, outputs = shape
        first = inputs * hidden
        second = first + hidden
        third = second + hidden * outputs
        self.w1 = self.genome[:first].reshape(hidden, inputs)
        self.b1 = self.genome[first:second]
        self.w2 = self.genome[second:third].reshape(outputs, hidden)
        self.b2 = self.genome[third:]
        self.speed_limit = speed_limit

    def __call__(self, observation):
        """Return left and right wheel velocities in radians per second."""
        hidden = np.tanh(self.w1 @ observation + self.b1)
        return self.speed_limit * np.tanh(self.w2 @ hidden + self.b2)


def save_genome(path, genome, shape):
    """Serialize genes with their architecture and format version."""
    record = {"version": 1, "architecture": list(shape), "genome": np.asarray(genome).tolist()}
    Path(path).write_text(json.dumps(record, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def load_genome(path, shape):
    """Read a saved genome and check its architecture before replay."""
    record = json.loads(Path(path).read_text(encoding="utf-8"))
    if record["version"] != 1 or record["architecture"] != list(shape):
        raise ValueError("Genome format or architecture does not match the configuration")
    return record["genome"]
