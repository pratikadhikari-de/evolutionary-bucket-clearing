"""Fill a portable Webots R2025a installation with the unchanged sample assets."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fetch_webots_robot import PROJECT, REFERENCE, dependency, download


def main():
    """Fetch the upstream dependency closure and preserve the original URLs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("webots_home", type=Path)
    args = parser.parse_args()
    installation = args.webots_home.resolve()
    if not (installation / "webots").is_file():
        parser.error("Pass the root of a portable, writable Webots installation")
    sample = (PROJECT / "baseline/e-puck/worlds/e-puck.wbt").read_text(encoding="utf-8")
    pending = {reference.removeprefix("webots://") for reference in REFERENCE.findall(sample)}
    # The unmodified TexturedBackground template builds its default URLs at runtime.
    pending.update(
        f"projects/default/worlds/textures/cubic/mountains_{face}.{extension}"
        for face in ("back", "bottom", "front", "left", "right", "top")
        for extension in ("jpg", "hdr")
    )
    pending.update(
        "projects/appearances/protos/textures/parquetry/chequered_parquetry_" + channel + ".jpg"
        for channel in ("base_color", "roughness", "normal", "occlusion")
    )
    visited = set()
    with ThreadPoolExecutor(max_workers=8) as pool:
        while pending:
            batch = sorted(pending)
            pending.clear()
            for asset, content in zip(batch, pool.map(download, batch), strict=True):
                target = installation / asset
                if not target.is_file():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(content)
                if asset.endswith(".proto"):
                    pending.update(dependency(asset, ref) for ref in REFERENCE.findall(content.decode()))
                visited.add(asset)
            pending.difference_update(visited)
    print(f"Prepared {len(visited)} pinned upstream sample assets in {installation}")


if __name__ == "__main__":
    main()
