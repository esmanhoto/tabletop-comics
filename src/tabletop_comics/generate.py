import io
import re
from collections.abc import Callable
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .comfy import Comfy
from .lettering import CAPTION_FONT, DIALOGUE_FONT
from .scene import Panel, Scene, SpecError, panel_prompt
from .workflows import MODELS, Render

SEED_FILE = re.compile(r"^s(\d+)\.png$")
DRAFT_FOLDER = "drafts"
DRAFT_STEPS = 8
DRAFT_MEGAPIXELS = 0.5
FINISH_STRENGTH = 0.75


def existing_seeds(folder: Path) -> list[int]:
    if not folder.is_dir():
        return []
    return sorted(int(m.group(1)) for f in folder.iterdir() if (m := SEED_FILE.match(f.name)))


def next_seeds(folder: Path, count: int) -> list[int]:
    start = max(existing_seeds(folder), default=0) + 1
    return list(range(start, start + count))


def panel_folder(scene: Scene, panel: Panel) -> Path:
    return scene.cast.root / "candidates" / scene.name / panel.id


def draft_size(size: tuple[int, int], megapixels: float = DRAFT_MEGAPIXELS) -> tuple[int, int]:
    scale = min(1.0, (megapixels * 1_000_000 / (size[0] * size[1])) ** 0.5)
    return tuple(max(256, round(side * scale / 16) * 16) for side in size)


def _print(message: str) -> None:
    print(message, flush=True)


def generate(scene: Scene, panel_ids: list[str] | None, count: int | None, comfy_url: str, dry_run: bool = False,
             log: Callable[[str], None] = _print, draft: bool = False,
             base: Path | None = None, strength: float = FINISH_STRENGTH) -> list[Path]:
    panels = [p for p in scene.panels if not panel_ids or p.id in panel_ids]
    unknown = set(panel_ids or []) - {p.id for p in scene.panels}
    if unknown:
        raise SpecError(f"{scene.path.name}: no panel named {', '.join(sorted(unknown))}")
    model = scene.cast.model
    if model not in MODELS:
        raise SpecError(f"cast.yaml: unknown model '{model}' (known: {', '.join(MODELS)})")
    if draft and base:
        raise SpecError("a draft uses no reference images: leave out --from")
    if base and len(panels) != 1:
        raise SpecError("--from finishes one panel: name it with --panel")
    if base and not base.is_file():
        raise SpecError(f"draft not found: {base}")
    if base and model != "flux3-klein":
        raise SpecError(f"cast.yaml: finishing from a draft only works with flux3-klein, not {model}")
    if not 0 < strength <= 1:
        raise SpecError(f"--strength must be above 0 and at most 1, got {strength}")
    build, default_steps = MODELS[model]
    steps = DRAFT_STEPS if draft else scene.cast.steps or default_steps

    comfy = Comfy(comfy_url)
    queued: dict[str, tuple[Path, int]] = {}
    for panel in panels:
        prompt = panel_prompt(scene.cast, panel, with_refs=not draft)
        folder = panel_folder(scene, panel) / DRAFT_FOLDER if draft else panel_folder(scene, panel)
        width, height = draft_size(panel.size) if draft else panel.size
        seeds = next_seeds(folder, count or scene.candidates)
        if dry_run:
            log(f"[{panel.id}] seeds {seeds} -> {folder}\n  refs: {[str(r) for r in prompt.refs]}\n  prompt: {prompt.text}\n  boxes: {prompt.boxes}"
                + (f"\n  starts from: {base}, redrawn at strength {strength}" if base else ""))
            continue
        missing = [r for r in prompt.refs if not r.is_file()]
        if missing:
            raise SpecError(f"panel {panel.id}: reference image not found: {', '.join(map(str, missing))}")
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "prompt.txt").write_text(f"{prompt.text}\n\nboxes: {prompt.boxes}\nrefs: {[str(r) for r in prompt.refs]}\n"
                                           + (f"from: {base} at strength {strength}\n" if base else ""))
        uploaded = [comfy.upload(ref) for ref in prompt.refs]
        init = comfy.upload(base) if base else None
        for seed in seeds:
            render = Render(prompt.text, uploaded, width, height, seed, steps, scene.cast.ref_mp,
                            f"tabletop-comics/{scene.name}-{panel.id}-s{seed}", prompt.boxes,
                            init=init, denoise=strength if base else 1.0)
            queued[comfy.queue(build(render))] = (folder, seed)
            log(f"queued {scene.name}/{panel.id} s{seed}")

    written = []
    folders = set()
    for result in comfy.wait(queued):
        folder, seed = queued[result.prompt_id]
        if result.error:
            log(f"FAILED {folder.name} s{seed}: {result.error}")
            continue
        path = folder / f"s{seed}.png"
        Image.open(io.BytesIO(result.images[0])).save(path)
        written.append(path)
        folders.add(folder)
        log(f"done {folder.name} s{seed} in {result.seconds or 0:.0f}s -> {path}")
    for folder in folders:
        log(f"contact sheet -> {contact_sheet(folder)}")
    return written



def candidate_sheet(folder: Path, title: str | None = None, width: int = 1800) -> Image.Image:
    seeds = existing_seeds(folder)
    images = [Image.open(folder / f"s{seed}.png").convert("RGB") for seed in seeds]
    portrait = max(im.width / im.height for im in images) < 1.2
    columns = min(len(images), 4 if portrait else 2)
    gap, label = 12, 48
    header = 72 if title else 0
    tile_width = (width - (columns - 1) * gap) // columns
    tile_height = max(round(im.height * tile_width / im.width) for im in images)
    rows = -(-len(images) // columns)
    sheet = Image.new("RGB", (width, header + rows * (label + tile_height + gap) - gap), "white")
    draw = ImageDraw.Draw(sheet)
    if title:
        draw.text((8, 12), title, fill="black", font=ImageFont.truetype(str(CAPTION_FONT), 44))
    label_font = ImageFont.truetype(str(DIALOGUE_FONT), 32)
    for i, (seed, image) in enumerate(zip(seeds, images)):
        x = (i % columns) * (tile_width + gap)
        y = header + (i // columns) * (label + tile_height + gap)
        image.thumbnail((tile_width, tile_height))
        sheet.paste(image, (x, y + label))
        draw.text((x + 4, y + 4), f"s{seed}", fill="black", font=label_font)
    return sheet


def contact_sheet(folder: Path) -> Path:
    path = folder / "contact.jpg"
    candidate_sheet(folder).save(path, quality=85)
    return path


def review_pdf(scenes: list[Scene], out: Path) -> Path:
    sheets = [
        candidate_sheet(folder, f"{scene.name} · {panel.id}")
        for scene in scenes
        for panel in scene.panels
        if existing_seeds(folder := panel_folder(scene, panel))
    ]
    if not sheets:
        raise SpecError("no candidates yet: run generate first")
    out.parent.mkdir(parents=True, exist_ok=True)
    sheets[0].save(out, save_all=True, append_images=sheets[1:], resolution=150)
    return out
