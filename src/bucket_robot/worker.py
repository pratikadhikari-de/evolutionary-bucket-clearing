"""Start a Webots evaluation process and send it complete episodes."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
from time import monotonic

from .arena import CONFIG_PATH, ROOT, load_config
from .sensor_model import prepare_sensor_model
from .world import render_world


def prepare_world(config_path):
    """Write an atomically replaceable world beside the existing PROTO references."""
    prepare_sensor_model()
    contents = render_world(load_config(config_path))
    digest = hashlib.sha256(contents.encode()).hexdigest()[:12]
    world = ROOT / "worlds" / f"assignment-generated-{digest}.wbt"
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=world.parent,
                                     suffix=".tmp", delete=False) as handle:
        handle.write(contents)
        temporary = Path(handle.name)
    temporary.replace(world)
    return world


def available_port():
    """Choose an unused local port outside Webots' small default port range."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


class Worker:
    """A private local socket and process lifecycle for persistent evaluations."""

    def __init__(self, log, *, config_path=CONFIG_PATH, gui=False):
        """Store launch options and place Webots diagnostics in the chosen log."""
        self.log = Path(log)
        self.config_path = Path(config_path).resolve()
        self.gui = gui
        self.process = None
        self.temp = None
        self.connection = None
        self.stream = None
        self.paused = False

    def __enter__(self):
        """Start Webots and wait for its controller to connect."""
        env = os.environ.copy()
        env["PATH"] = str(Path(sys.executable).absolute().parent) + os.pathsep + env["PATH"]
        webots = str(Path(env["WEBOTS_HOME"]) / "webots") if env.get("WEBOTS_HOME") else shutil.which("webots")
        if not webots:
            raise RuntimeError("Set WEBOTS_HOME to the Webots R2025a installation")
        self.temp = tempfile.TemporaryDirectory(prefix="bucket-")
        directory = Path(self.temp.name)
        address = str(directory / "worker.sock")
        env.update(BUCKET_WORKER_SOCKET=address, BUCKET_CONFIG=str(self.config_path),
                   XDG_CONFIG_HOME=str(directory / "config"), XDG_CACHE_HOME=str(directory / "cache"),
                   OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", LP_NUM_THREADS="2")
        world = prepare_world(self.config_path)
        command = [webots, "--batch", "--stdout", "--stderr", f"--port={available_port()}",
                   "--mode=realtime" if self.gui else "--mode=fast"]
        if not self.gui:
            command = ["xvfb-run", "-a", *command, "--no-rendering"]
            env.setdefault("LIBGL_ALWAYS_SOFTWARE", "1")
        command.append(str(world))
        self.log.parent.mkdir(exist_ok=True, parents=True)
        try:
            with socket.socket(socket.AF_UNIX) as server, self.log.open("a", encoding="utf-8") as log:
                server.bind(address)
                server.listen(1)
                server.settimeout(0.25)
                self.process = subprocess.Popen(command, env=env, cwd=ROOT, stdout=log,
                                                stderr=subprocess.STDOUT, start_new_session=True)
                deadline = monotonic() + 40
                while self.connection is None:
                    try:
                        self.connection, _ = server.accept()
                    except TimeoutError:
                        if self.process.poll() is not None or monotonic() >= deadline:
                            raise RuntimeError(f"Webots controller failed to connect. See {self.log}") from None
            self.connection.settimeout(float(env.get("BUCKET_WEBOTS_EPISODE_TIMEOUT", "120")))
            self.stream = self.connection.makefile("rwb")
        except BaseException:
            self.__exit__(*sys.exc_info())
            raise
        return self

    def evaluate(self, request):
        """Send an episode and wait for its measured metrics."""
        self.stream.write(json.dumps(request, allow_nan=False).encode() + b"\n")
        self.stream.flush()
        result = self.stream.readline()
        if not result:
            raise RuntimeError(f"Webots controller exited during an episode. See {self.log}")
        self.paused = request.get("pause", False)
        return json.loads(result)

    def __exit__(self, exc_type, exc, traceback):
        """Close the socket and stop only the Webots process group this worker owns."""
        try:
            if self.stream is not None:
                if not self.paused and exc_type is None:
                    try:
                        self.stream.write(b"null\n")
                        self.stream.flush()
                    except OSError:
                        pass
                self.stream.close()
            if self.connection is not None:
                self.connection.close()
            if self.process is not None and not self.paused:
                try:
                    self.process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    self.signal_group(signal.SIGTERM)
                    try:
                        self.process.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        pass
                finally:
                    # The Xvfb wrapper can exit before a stuck Webots descendant.
                    self.signal_group(signal.SIGKILL)
                    self.process.wait()
        finally:
            if self.temp is not None:
                self.temp.cleanup()

    def signal_group(self, sig):
        """Stop the private Webots and Xvfb group if any descendants remain."""
        try:
            os.killpg(self.process.pid, sig)
        except ProcessLookupError:
            pass
