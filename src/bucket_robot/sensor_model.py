"""Derive assignment PROTOs with sensor noise controlled by the episode seed."""

from pathlib import Path
import re
import tempfile

from .arena import ROOT


MODEL_DIR = ROOT / ".webots-assets/projects/robots/gctronic/e-puck/protos"


def zero_lookup_noise(text, expected_tables):
    """Keep calibration inputs and outputs, replacing each lookup noise value."""
    def replace(match):
        """Replace the third number in each lookup-table row."""
        values = match[1].split()
        if len(values) % 3:
            raise ValueError("Invalid Webots lookup table")
        for value in values:
            float(value)
        values[2::3] = ["0"] * (len(values) // 3)
        return "lookupTable [\n        " + " ".join(values) + "\n      ]"

    updated, count = re.subn(r"lookupTable\s*\[([^\]]+)\]", replace, text)
    if count != expected_tables:
        raise ValueError(f"Expected {expected_tables} sensor tables, found {count}")
    return updated


def prepare_sensor_model(directory=MODEL_DIR):
    """Write derived PROTOs beside pinned originals so model assets stay shared."""
    for model, tables in (("E-puckDistanceSensor", 1), ("E-puck", 11)):
        source = directory / f"{model}.proto"
        if not source.is_file():
            raise FileNotFoundError("Run python scripts/fetch_webots_robot.py first")
        text = source.read_text(encoding="utf-8")
        text = text.replace("PROTO E-puck [", "PROTO E-puckAssignment [")
        text = text.replace("E-puckDistanceSensor", "E-puckDistanceSensorAssignment")
        heading, remainder = text.split("\n", 1)
        derived = heading + "\n# Assignment variant with episode-seeded sensor noise.\n" + remainder
        derived = zero_lookup_noise(derived, tables)
        target = directory / f"{model}Assignment.proto"
        if target.is_file() and target.read_text(encoding="utf-8") == derived:
            continue
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory,
                                         suffix=".tmp", delete=False) as handle:
            handle.write(derived)
            temporary = Path(handle.name)
        temporary.replace(target)
