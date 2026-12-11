import atexit
import base64
from concurrent.futures import ThreadPoolExecutor, wait
import io
import json
import logging
import os
from pathlib import Path
import secrets
import socket
import subprocess
import tempfile
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

import numpy as np
from PIL import Image
import torch

from . import setup_runtime as setup
if os.name == "nt":
    from .windows_job import WindowsJob

log = logging.getLogger(__name__)

def encode_image(image):
    if image.ndim != 4 or image.shape[0] != 1:
        raise ValueError("Connect one image to each Character Sheet reference input.")
    pixels = image[0, :, :, :3].detach().mul(255).round().clamp(0, 255).to(device="cpu", dtype=torch.uint8).numpy()
    buffer = io.BytesIO()
    Image.fromarray(pixels).save(buffer, "PNG", compress_level=1)
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")

def image_request(prompt, width, height, seed, steps, cfg, images):
    if min(width, height) <= 0 or width % 32 or height % 32:
        raise ValueError(f"Tela requires positive dimensions divisible by 32. Designer returned {width}×{height}.")
    if seed == 0:
        log.warning("Tela treats seed 0 as random.")
    if seed < -1:
        seed += 1 << 64  # Preserve a signed ComfyUI seed as an unsigned 64-bit value.
    # Strings preserve unsigned 64-bit seeds in the Tela API.
    body = dict(prompt=prompt, size=f"{width}x{height}", seed=str(seed), cfg=cfg,
                refs=[encode_image(im) for im in images if im is not None],
                output_format="png", response_format="b64_json")
    if steps:
        body["steps"] = steps
    return body

class Resident:
    def __init__(self):
        self.process = None
        self.job = None
        self.key = None
        self.work = None
        self.lock = threading.Lock()
        self.client = build_opener(ProxyHandler({}))

    def stop(self):
        if self.process:
            if self.process.poll() is None:
                self.process.terminate()
                try:
                    self.process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait()
            self.process = None
        if self.job:
            self.job.close()
            self.job = None
        if self.work:
            self.work.cleanup()
            self.work = None
        self.key = None

    def call(self, path, body=None, timeout=10):
        data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
        req = Request(self.url + path, data=data, headers={"Authorization": "Bearer " + self.token, "Content-Type": "application/json"})
        try:
            with self.client.open(req, timeout=timeout) as res:
                return res.read()
        except HTTPError as exc:
            if body is None:
                raise
            raise RuntimeError(f"Tela HTTP {exc.code}: {exc.read(1600).decode(errors='replace')}") from exc

    def start(self, selected, budget, interrupt):
        binaries = {name: setup.binary(name) for name in ("tela", "ffmpeg", "ffprobe")}
        if not all(binaries.values()):
            raise RuntimeError("Open Setup on H3 Character Sheet Tela Render to prepare Tela and FFmpeg.")
        budget = budget.strip()
        if budget.isascii() and budget.replace(".", "", 1).isdigit():
            budget += "gb"
        preload_codecs = os.getenv("TELA_PRELOAD_CODECS") or "on"
        key = (tuple(binaries.values()), tuple((p, p.stat().st_mtime_ns) for p in selected.values()),
               budget, preload_codecs)
        if self.process and self.process.poll() is None and key == self.key:
            return
        self.stop()
        setup.HOME.mkdir(parents=True, exist_ok=True)
        self.work = tempfile.TemporaryDirectory(dir=setup.HOME, prefix="serve-")
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        self.token = secrets.token_hex(32)
        self.url = f"http://127.0.0.1:{port}"
        args = [str(binaries["tela"]), "serve", "--listen", f"127.0.0.1:{port}",
                "--checkpoint", str(selected["checkpoint"]), "--text-encoder", str(selected["text_encoder"]),
                "--image-vae", str(selected["image_vae"]), "--video-vae", str(selected["video_vae"]),
                "--lora", "none", "--work-dir", self.work.name, "--vram-budget", budget]
        env = dict(os.environ, TELA_API_KEY=self.token, TELA_PRELOAD_CODECS=preload_codecs)
        if root := setup.settings().get("model_root"):
            env["TELA_MODELS"] = root
        env["PATH"] = os.pathsep.join([str(binaries["ffmpeg"].parent), str(binaries["ffprobe"].parent), env.get("PATH", "")])
        path = setup.HOME / "serve.log"
        if os.name == "nt":
            self.job = WindowsJob()
        with path.open("wb") as output:
            self.process = subprocess.Popen(args, stdout=output, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                            env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if self.job:
            self.job.assign(self.process)
        end = time.monotonic() + 360
        while self.process.poll() is None and time.monotonic() < end:
            interrupt()
            try:
                self.call("/readyz", timeout=2)
                self.key = key
                return
            except (URLError, TimeoutError):
                time.sleep(.25)
        with path.open("rb") as stream:
            stream.seek(max(0, path.stat().st_size - 1400))
            raise RuntimeError("Tela did not become ready. " + stream.read().decode(errors="replace"))

    def render(self, body, selected, budget, interrupt):
        with self.lock:
            try:
                self.start(selected, budget, interrupt)
                with ThreadPoolExecutor(max_workers=1) as worker:
                    future = worker.submit(self.call, "/v1/images/edits", body, 3600)
                    try:
                        while not wait([future], timeout=.25).done:
                            interrupt()
                        response = json.loads(future.result())
                    except BaseException:
                        self.stop()
                        raise
                png = base64.b64decode(response["data"][0]["b64_json"], validate=True)
                with Image.open(io.BytesIO(png)) as image:
                    if f"{image.width}x{image.height}" != body["size"]:
                        raise RuntimeError(f"Tela returned {image.size}, requested {body['size']}")
                    rgb = np.asarray(image.convert("RGB"), dtype=np.float32) / 255
                return torch.from_numpy(rgb).unsqueeze(0)
            except BaseException:
                self.stop()
                raise

resident = Resident()
atexit.register(resident.stop)
