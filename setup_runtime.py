"""Local runtime discovery and explicit, checksum-verified Windows setup."""
import hashlib
from functools import lru_cache
import json
import logging
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import threading
from urllib.request import urlopen
from zipfile import ZipFile

import folder_paths
from safetensors import SafetensorError, safe_open

HOME = Path(folder_paths.get_user_directory()) / "h3-sheet-tela"
LOCAL = Path(__file__).with_name("local.json")
TELA_VERSION = "0.5.19"
LOCK = threading.Lock()
log = logging.getLogger(__name__)
SLOTS = {
    "checkpoint": ("diffusion_models", ("minimax_h3_image_pruned_int8_convrot.safetensors", "minimax-h3-image-int4.safetensors")),
    "text_encoder": ("text_encoders", ("qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors", "qwen3vl_32b_minimax_h3_int4.safetensors")),
    "image_vae": ("vae", ("minimax_h3_image_vae_fp16.safetensors", "ostris_h3_image_vae_fp16.safetensors")),
    "video_vae": ("vae", ("minimax_h3_video_vae_int8_convrot.safetensors", "minimax_h3_video_vae_fp16.safetensors")),
}
AUTO = "Auto"
CHOOSE_FILE = "Select a file"

def settings():
    return json.loads(LOCAL.read_text(encoding="utf-8-sig")) if LOCAL.is_file() else {}

def roots(category):
    cfg = settings()
    paths = list(map(Path, folder_paths.get_folder_paths(category)))
    for base in (cfg.get("model_root"), os.getenv("TELA_MODELS"), os.getenv("COMFYUI_MODELS")):
        if base:
            paths.append(Path(base) / category)
    return list(dict.fromkeys(paths))

def models(category):
    items = {}
    for root in roots(category):
        if root.is_dir():
            for file in root.rglob("*.safetensors"):
                items.setdefault(file.relative_to(root).as_posix(), file)
    return items

def model_catalogs():
    return {category: models(category) for category in {v[0] for v in SLOTS.values()}}

def default_model(slot, files):
    _, defaults = SLOTS[slot]
    return next((key for name in defaults for key, path in files.items() if path.name == name), None)

@lru_cache(maxsize=512)
def weight_roles(path, modified):
    """Check the weight header without reading any tensor data."""
    try:
        with safe_open(path, framework="np") as weights:
            keys = set(weights.keys())
            def shape(*names):
                return next((list(weights.get_slice(name).get_shape()) for name in names if name in keys), [])

            roles = set()
            if "adaln_t_table" in keys and shape("final_layer.video_out.weight") == [576, 5376]:
                roles.add("checkpoint")
            if shape("model.embed_tokens.weight", "model.language_model.embed_tokens.weight") == [151936, 5120]:
                if "visual.patch_embed.proj.weight" in keys or "model.visual.patch_embed.proj.weight" in keys:
                    roles.add("text_encoder")
            if shape("decoder.x_embedder.weight") == [1024, 24] and shape("decoder.proj_out.weight") == [768, 1024]:
                roles.add("image_vae")
            if "minimax_h3_video_vae" in (weights.metadata() or {}) and shape("encoder.conv_in.weight") == [128, 3, 3, 3, 3]:
                roles.add("video_vae")
            return roles
    except (OSError, SafetensorError):
        return set()

def model_choices(slot, files):
    _, known = SLOTS[slot]
    choices = []
    for name, path in files.items():
        try:
            if path.name in known or slot in weight_roles(path, path.stat().st_mtime_ns):
                choices.append(name)
        except OSError:
            continue
    return sorted(choices)

def select_model(slot, choice, files=None):
    category, defaults = SLOTS[slot]
    if files is None:
        files = models(category)
    if choice == AUTO:
        choice = default_model(slot, files)
    path = files.get(choice)
    if not path or not path.is_file():
        raise ValueError(f"Select a compatible {slot} in {category}/. Example: {defaults[0]}")
    return path.resolve()

def select_models(choices):
    catalogs = model_catalogs()
    return {slot: select_model(slot, choices.get(slot, AUTO), catalogs[category])
            for slot, (category, _) in SLOTS.items()}

def tela_candidate():
    for value, source in ((settings().get("tela"), "local.json"), (os.getenv("TELA_EXE"), "TELA_EXE")):
        if value:
            return Path(value), source
    managed = HOME / "runtime" / TELA_VERSION
    if managed.exists():
        return managed / "bin/tela.exe", "managed"
    path = shutil.which("tela")
    return (Path(path), "PATH") if path else (None, None)


def usable_tela(path, source):
    if path is None:
        return None
    if source == "managed" and not (path.parent.parent / "assets").is_dir():
        return None
    if path.is_file():
        return path.resolve()
    if source != "managed":
        raise RuntimeError(f"Tela executable configured via {source} was not found: {path}")
    return None


def tela_version(path):
    try:
        return subprocess.check_output([str(path), "--version"], text=True,
                                       stderr=subprocess.STDOUT, timeout=15).strip()
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError(f"Tela could not run --version: {path} ({exc})") from exc


def probe_tela():
    candidate, source = tela_candidate()
    path = usable_tela(candidate, source)
    if path is None:
        issue = f"Managed Tela is incomplete: {candidate.parent.parent}" if candidate else ""
        return None, "", issue
    try:
        return path, tela_version(path), ""
    except RuntimeError as exc:
        if source != "managed":
            raise RuntimeError(f"Tela from {source} is not working. {exc}") from exc
        return None, "", str(exc)


def binary(name):
    if name == "tela":
        return usable_tela(*tela_candidate())
    candidates = [settings().get(name), shutil.which(name), HOME / f"runtime/ffmpeg-8.0.1/bin/{name}.exe"]
    return next((Path(path).resolve() for path in candidates if path and Path(path).is_file()), None)


def install_package(component):
    if os.name != "nt":
        raise RuntimeError("Configure an existing Tela and FFmpeg installation for this platform.")
    if component == "tela":
        info = subprocess.check_output(["nvidia-smi"], text=True, errors="replace")
        version = re.search(r"CUDA (?:UMD )?Version:\s*(\d+)\.\d+", info)
        if not version:
            raise RuntimeError("Could not read CUDA driver support. Configure an existing tela executable.")
        cuda = "cu134" if int(version[1]) >= 13 else "cu128"
        url = f"https://github.com/sfumato-ai/tela/releases/download/v{TELA_VERSION}/tela-windows-x86_64-{cuda}.zip"
        digest = {
            "cu134": "1c328d872eb660052d00bacc461a8aa99a33a66af8dccd65aa86fc667d748f50",
            "cu128": "2620c9c69f18b633b248833857f22a7d0c571acc4429e194a728ef8bfcaa9ae4",
        }[cuda]
        target, executables = HOME / "runtime" / TELA_VERSION, ("tela.exe",)
    else:
        url = "https://github.com/GyanD/codexffmpeg/releases/download/8.0.1/ffmpeg-8.0.1-essentials_build.zip"
        digest = "e2aaeaa0fdbc397d4794828086424d4aaa2102cef1fb6874f6ffd29c0b88b673"
        target, executables = HOME / "runtime/ffmpeg-8.0.1", ("ffmpeg.exe", "ffprobe.exe")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        archive = Path(tmp) / "download.zip"
        with urlopen(url, timeout=120) as source, archive.open("wb") as out:
            shutil.copyfileobj(source, out)
        with archive.open("rb") as data:
            if hashlib.file_digest(data, "sha256").hexdigest() != digest:
                raise RuntimeError(f"Checksum mismatch for {component}")
        with ZipFile(archive) as package:
            package.extractall(Path(tmp) / "unpacked")
        root = next((p.parent.parent for p in (Path(tmp) / "unpacked").rglob(executables[0])
                     if p.parent.name == "bin" and all((p.parent / exe).is_file() for exe in executables)), None)
        if root is None or (component == "tela" and not (root / "assets").is_dir()):
            raise RuntimeError(f"Incomplete {component} archive")
        if component == "tela":
            tela_version(root / "bin/tela.exe")
        if not target.exists():
            root.rename(target)
            return
        if not target.is_dir() or target.resolve() != target.parent.resolve() / target.name:
            raise RuntimeError(f"Cannot repair {component} at {target}. Configure externally managed executables in local.json.")
        # Keep the previous files outside staging so they survive a failed rollback.
        backup = target.with_name(f".{target.name}-previous-{Path(tmp).name}")
        target.rename(backup)
        try:
            root.rename(target)
        except OSError:
            backup.rename(target)
            raise
        try:
            shutil.rmtree(backup)
        except OSError:
            log.warning("Setup completed. The previous %s files are still at %s", component, backup)

def check(install=False):
    with LOCK:
        tela, version, issue = probe_tela()
        if install and tela is None:
            install_package("tela")
            tela, version, issue = probe_tela()
            if tela is None:
                raise RuntimeError(issue or "Tela was not found after installing the managed runtime.")
        if install and not all(binary(name) for name in ("ffmpeg", "ffprobe")):
            install_package("ffmpeg")
        assets = {key: str(binary(key) or "") for key in ("ffmpeg", "ffprobe")}
        return dict(tela=str(tela or ""), version=version, tela_issue=issue, **assets)
