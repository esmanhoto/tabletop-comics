import json
import re
from dataclasses import dataclass, field


@dataclass
class Render:
    prompt: str
    refs: list[str]
    width: int
    height: int
    seed: int
    steps: int
    ref_mp: float
    prefix: str
    boxes: list[dict] = field(default_factory=list)
    init: str | None = None
    denoise: float = 1.0


def layout_rows(boxes: list[dict]) -> str:
    rows = [{"id": f"obj_{i + 1}", "bbox": box["bbox"], "desc": box["desc"]} for i, box in enumerate(boxes)]
    return json.dumps(rows, ensure_ascii=False)


def layout_prompt(prompt: str, boxes: list[dict]) -> str:
    if not boxes:
        return prompt
    return f"{prompt.rstrip()} {layout_rows(boxes)}"




def strip_box_tags(prompt: str) -> str:
    return re.sub(r"<obj_\d+>\s*", "", prompt)


def flux3_klein(r: Render) -> dict:
    wf = {
        "unet": {"class_type": "UNETLoader", "inputs": {"unet_name": "flux3-image-klein-bf16.safetensors", "weight_dtype": "default"}},
        "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_4b_bf16.safetensors", "type": "flux3", "device": "default"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": "flux3-vae.safetensors"}},
        "pos": {"class_type": "CLIPTextEncode", "inputs": {"text": layout_prompt(r.prompt, r.boxes), "clip": ["clip", 0]}},
        "neg": {"class_type": "CLIPTextEncode", "inputs": {"text": "", "clip": ["clip", 0]}},
        "shift": {"class_type": "ModelSamplingFlux", "inputs": {"model": ["unet", 0], "max_shift": 2.77259, "base_shift": 2.77259, "width": r.width, "height": r.height}},
    }
    positive, negative = ["pos", 0], ["neg", 0]
    if r.refs:
        refs = {"positive": positive, "negative": negative, "vae": ["vae", 0], "resolution": "resize", "resolution.megapixels": r.ref_mp}
        for i, name in enumerate(r.refs):
            wf[f"load{i}"] = {"class_type": "LoadImage", "inputs": {"image": name}}
            refs[f"images.image{i}"] = [f"load{i}", 0]
        wf["refs"] = {"class_type": "ReferenceMultiLatent", "inputs": refs}
        positive, negative = ["refs", 0], ["refs", 1]
    if r.init:
        wf["init"] = {"class_type": "LoadImage", "inputs": {"image": r.init}}
        wf["init_scaled"] = {"class_type": "ImageScale", "inputs": {
            "image": ["init", 0], "upscale_method": "lanczos", "width": r.width, "height": r.height, "crop": "center"}}
        wf["latent"] = {"class_type": "VAEEncode", "inputs": {"pixels": ["init_scaled", 0], "vae": ["vae", 0]}}
    else:
        wf["latent"] = {"class_type": "EmptyFlux2LatentImage", "inputs": {"width": r.width, "height": r.height, "batch_size": 1}}
    wf.update({
        "sample": {"class_type": "KSampler", "inputs": {
            "model": ["shift", 0], "seed": r.seed, "steps": r.steps, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple",
            "positive": positive, "negative": negative, "latent_image": ["latent", 0], "denoise": r.denoise,
        }},
        "decode": {"class_type": "VAEDecode", "inputs": {"samples": ["sample", 0], "vae": ["vae", 0]}},
        "save": {"class_type": "SaveImage", "inputs": {"images": ["decode", 0], "filename_prefix": r.prefix}},
    })
    return wf


def flux2_klein_4b(r: Render) -> dict:
    wf = {
        "unet": {"class_type": "UNETLoader", "inputs": {"unet_name": "flux-2-klein-4b.safetensors", "weight_dtype": "default"}},
        "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_3_4b.safetensors", "type": "flux2", "device": "default"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae.safetensors"}},
        "pos": {"class_type": "CLIPTextEncode", "inputs": {"text": strip_box_tags(r.prompt), "clip": ["clip", 0]}},
        "neg": {"class_type": "CLIPTextEncode", "inputs": {"text": "", "clip": ["clip", 0]}},
    }
    positive, negative = ["pos", 0], ["neg", 0]
    for i, name in enumerate(r.refs):
        wf[f"load{i}"] = {"class_type": "LoadImage", "inputs": {"image": name}}
        wf[f"scale{i}"] = {"class_type": "ImageScaleToTotalPixels", "inputs": {"image": [f"load{i}", 0], "upscale_method": "lanczos", "megapixels": r.ref_mp, "resolution_steps": 1}}
        wf[f"enc{i}"] = {"class_type": "VAEEncode", "inputs": {"pixels": [f"scale{i}", 0], "vae": ["vae", 0]}}
        wf[f"rpos{i}"] = {"class_type": "ReferenceLatent", "inputs": {"conditioning": positive, "latent": [f"enc{i}", 0]}}
        wf[f"rneg{i}"] = {"class_type": "ReferenceLatent", "inputs": {"conditioning": negative, "latent": [f"enc{i}", 0]}}
        positive, negative = [f"rpos{i}", 0], [f"rneg{i}", 0]
    wf.update({
        "latent": {"class_type": "EmptyFlux2LatentImage", "inputs": {"width": r.width, "height": r.height, "batch_size": 1}},
        "sigmas": {"class_type": "Flux2Scheduler", "inputs": {"steps": r.steps, "width": r.width, "height": r.height}},
        "sampler": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
        "noise": {"class_type": "RandomNoise", "inputs": {"noise_seed": r.seed}},
        "guider": {"class_type": "CFGGuider", "inputs": {"model": ["unet", 0], "positive": positive, "negative": negative, "cfg": 1.0}},
        "sample": {"class_type": "SamplerCustomAdvanced", "inputs": {
            "noise": ["noise", 0], "guider": ["guider", 0], "sampler": ["sampler", 0], "sigmas": ["sigmas", 0], "latent_image": ["latent", 0],
        }},
        "decode": {"class_type": "VAEDecode", "inputs": {"samples": ["sample", 0], "vae": ["vae", 0]}},
        "save": {"class_type": "SaveImage", "inputs": {"images": ["decode", 0], "filename_prefix": r.prefix}},
    })
    return wf


MODELS = {
    "flux3-klein": (flux3_klein, 8),
    "flux2-klein-4b": (flux2_klein_4b, 4),
}
