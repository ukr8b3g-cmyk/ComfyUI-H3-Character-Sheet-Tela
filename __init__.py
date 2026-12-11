import asyncio
import ipaddress
import json
import subprocess
from urllib.parse import urlsplit

from aiohttp import web
from comfy_api.latest import ComfyExtension, io
import comfy.model_management as mm
from safetensors import SafetensorError, safe_open
from server import PromptServer

from . import setup_runtime as setup
from .engine import image_request, resident
from .sheet_settings import TelaSheetSettings

WEB_DIRECTORY = "./web"

class TelaRender(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        catalogs = setup.model_catalogs()
        labels = dict(checkpoint="Model", text_encoder="Text encoder", image_vae="Image VAE",
                      video_vae="Reference VAE")
        model_inputs = []
        for slot, (category, _) in setup.SLOTS.items():
            choices = setup.model_choices(slot, catalogs[category])
            default = setup.default_model(slot, catalogs[category]) or setup.CHOOSE_FILE
            choices = [default, *(value for value in choices if value != default)]
            example = setup.SLOTS[slot][1][0]
            # Auto remains valid for saved API prompts from the earlier node.
            model_inputs.append(io.Combo.Input(slot, options=[*choices, setup.AUTO], default=default,
                                               display_name=labels[slot],
                                               tooltip=f"Choose an installed file in models/{category}/. Example: {example}"))
        return io.Schema(node_id="H3CharacterSheetTelaRender", display_name="H3 Character Sheet Tela Render",
            category="H3/Character Sheet",
            description="Render a character sheet using a prompt and image references, then connect IMAGE to Save Image.",
            inputs=[
                io.String.Input("prompt", force_input=True, tooltip="Connect a prompt from the sheet settings or another prompt source."),
                io.Int.Input("width", force_input=True, tooltip="Sheet width in pixels. Tela uses multiples of 32."),
                io.Int.Input("height", force_input=True, tooltip="Sheet height in pixels. Tela uses multiples of 32."),
                io.Image.Input("character_image", tooltip="Main character reference. This is Picture 1 in the prompt."),
                io.Image.Input("layout_image", optional=True, tooltip="Optional layout guide, sent after the character reference."),
                *[io.Image.Input(f"reference_image_{i}", optional=True,
                    tooltip=f"Optional additional reference {i}. Describe its role in the prompt.") for i in range(1, 4)],
                io.Int.Input("seed", force_input=True, min=-(1 << 63), max=0xffffffffffffffff,
                             tooltip="Fixed seeds repeat the same noise. -1 and 0 are random; other negative values are converted to unsigned 64-bit seeds."),
                *model_inputs,
                io.Int.Input("steps", default=6, min=0, max=10000, display_name="Steps",
                             tooltip="Denoising steps. Editing this value switches to manual steps."),
                io.Float.Input("cfg", default=1, min=0, max=100, step=0.1, display_name="CFG",
                               tooltip="Classifier-free guidance strength. The supplied H3-Image workflow uses 1.0."),
                io.Boolean.Input("use_model_schedule", default=True, optional=True, display_name="Use model schedule",
                                 tooltip="Use the schedule embedded in the checkpoint. The INT8 example has six PDD steps."),
                io.String.Input("vram_budget", default="auto", optional=True, display_name="VRAM budget (GiB)",
                                tooltip="Enter 16 or 16gb for 16 GiB. Auto computes a budget from available VRAM."),
            ], outputs=[io.Image.Output(tooltip="Finished character sheet. Connect this IMAGE output to Save Image.")])

    @classmethod
    def fingerprint_inputs(cls, seed=None, **kwargs):
        # ComfyUI cannot resolve a linked seed during its cache check.
        # Re-evaluate those links rather than accidentally caching random requests.
        return float("NaN") if seed in (None, -1, 0) else seed

    @classmethod
    def execute(cls, prompt, width, height, character_image, seed, steps, cfg, vram_budget="auto",
                layout_image=None, reference_image_1=None, reference_image_2=None, reference_image_3=None,
                use_model_schedule=None, **choices):
        selected = setup.select_models(choices)
        body = image_request(prompt, width, height, seed, 0 if use_model_schedule else steps, cfg,
                             [character_image, layout_image, reference_image_1, reference_image_2, reference_image_3])
        device = mm.get_torch_device()
        if device.type == "cuda" and mm.loaded_models():
            mm.free_memory(mm.get_total_memory(device), device)
        return io.NodeOutput(resident.render(body, selected, vram_budget, mm.throw_exception_if_processing_interrupted))

def is_loopback(host):
    try:
        return ipaddress.ip_address(host or "").is_loopback
    except ValueError:
        return False

def allow_local(request):
    origin = request.headers.get("Origin")
    host = urlsplit("//" + request.host).hostname
    if not is_loopback(request.remote) or (host != "localhost" and not is_loopback(host)):
        raise web.HTTPForbidden(text="Run setup from the local ComfyUI host.")
    if origin and urlsplit(origin).netloc != request.host:
        raise web.HTTPForbidden(text="Run setup from the local ComfyUI host.")

def checkpoint_info(choice):
    path = setup.select_model("checkpoint", choice)
    pdd_steps = None
    try:
        with safe_open(path, framework="np") as checkpoint:
            config = json.loads((checkpoint.metadata() or {}).get("config", "{}"))
        steps = config.get("transformer", {}).get("pdd_steps")
        if type(steps) is int and steps > 0:
            pdd_steps = steps
    except (AttributeError, OSError, ValueError, SafetensorError):
        pass
    return {"checkpoint": path.name, "pdd_steps": pdd_steps}

class TelaExtension(ComfyExtension):
    async def get_node_list(self):
        return [TelaSheetSettings, TelaRender]

    async def on_load(self):
        routes = PromptServer.instance.routes

        @routes.get("/h3-sheet-tela/checkpoint")
        async def checkpoint_route(request):
            allow_local(request)
            try:
                info = await asyncio.to_thread(checkpoint_info, request.query.get("choice", setup.AUTO))
                return web.json_response(info)
            except (OSError, ValueError) as exc:
                return web.json_response({"error": str(exc)}, status=400)

        @routes.post("/h3-sheet-tela/setup")
        async def setup_route(request):
            allow_local(request)
            data = await request.json()
            try:
                assets = await asyncio.to_thread(setup.check, data.get("install") is True)
                missing = [k for k in ("tela", "ffmpeg", "ffprobe") if not assets[k]]
                try:
                    models = await asyncio.to_thread(setup.select_models, data.get("models", {}))
                except ValueError as exc:
                    return web.json_response(dict(assets=assets, missing=missing, models={}, model_error=str(exc)))
                return web.json_response(dict(assets=assets, missing=missing, models={k: str(v) for k, v in models.items()}))
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
                return web.json_response({"error": str(exc)}, status=400)

        @routes.post("/h3-sheet-tela/release")
        async def release_route(request):
            allow_local(request)
            if not resident.lock.acquire(blocking=False):
                return web.Response(status=409, text="Tela is rendering. Use ComfyUI Interrupt first.")
            try:
                resident.stop()
            finally:
                resident.lock.release()
            return web.Response(text="Tela released.")

async def comfy_entrypoint():
    return TelaExtension()
