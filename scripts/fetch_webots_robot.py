"""Download the pinned e-puck model and its assets into this checkout."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath
import posixpath
import re
from urllib.request import urlopen


PROJECT = Path(__file__).resolve().parents[1]
ASSET_DIR = PROJECT / ".webots-assets"
UPSTREAM = "https://raw.githubusercontent.com/cyberbotics/webots/c6793d8f7230a311c4bc2a3101d9f1a8bc0aa01b/"
ROBOT = "projects/robots/gctronic/e-puck/protos/E-puck.proto"
REFERENCE = re.compile(r'"((?:webots://)?[\w./-]+\.(?:proto|jpg|png))"')


def download(path):
    """Read one asset from the exact Webots revision used in the project."""
    with urlopen(UPSTREAM + path, timeout=30) as response:
        return response.read()


def dependency(path, reference):
    """Resolve an upstream PROTO's relative or Webots project path."""
    if reference.startswith("webots://"):
        return reference.removeprefix("webots://")
    return posixpath.normpath(posixpath.join(PurePosixPath(path).parent, reference))


def localize(path, content):
    """Relink Webots project URLs to the downloaded assets beside the world."""
    source = content.decode("utf-8")
    references = REFERENCE.findall(source)

    def replace(match):
        """Keep relative references and map webots:// references onto disk."""
        reference = match[1]
        if not reference.startswith("webots://"):
            return match[0]
        relative = posixpath.relpath(dependency(path, reference), PurePosixPath(path).parent)
        return f'"{relative}"'

    return REFERENCE.sub(replace, source).encode(), {dependency(path, ref) for ref in references}


def main():
    """Fetch the full dependency closure before writing the local model."""
    next_paths = {ROBOT}
    assets = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        while next_paths:
            batch = sorted(next_paths)
            next_paths = set()
            for path, content in zip(batch, pool.map(download, batch), strict=True):
                if path.endswith(".proto"):
                    content, dependencies = localize(path, content)
                    next_paths.update(dependencies)
                assets[path] = content
            next_paths.difference_update(assets)

    for path, content in assets.items():
        local = ASSET_DIR / path
        local.parent.mkdir(parents=True, exist_ok=True)
        local.write_bytes(content)
    print(f"Prepared {len(assets)} Webots assets in {ASSET_DIR}")


if __name__ == "__main__":
    main()
