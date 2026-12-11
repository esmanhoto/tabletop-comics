from pathlib import Path

import yaml
from PIL import Image, ImageDraw, ImageFont

from .layout import Rect, fit_cover, page_rects, split
from .lettering import DIALOGUE_FONT, KINDS, Lettering, LetteringStyle, wrap
from .scene import SpecError

SUPERSAMPLE = 2
PLACEHOLDER = "#d9d4c7"


def render_page(path: Path) -> Image.Image:
    data = yaml.safe_load(path.read_text()) or {}
    base = path.resolve().parent
    width, height = data.get("size", [1600, 2400])
    margin, gutter, border = data.get("margin", 60), data.get("gutter", 24), data.get("border", 4)
    rows = data.get("rows")
    if not rows:
        raise SpecError(f"{path.name}: missing 'rows'")

    ss = SUPERSAMPLE
    layout = [(row.get("height", 1), [panel.get("width", 1) for panel in row.get("panels", [])]) for row in rows]
    rects = page_rects(width * ss, height * ss, margin * ss, gutter * ss, layout)
    page = Image.new("RGB", (width * ss, height * ss), data.get("background", "white"))
    draw = ImageDraw.Draw(page)

    lettering = data.get("lettering") or {}
    font_size = lettering.get("font_size", round(width * 0.0125))
    style = LetteringStyle(
        font_size=font_size * ss,
        caption_size=lettering.get("caption_size", round(font_size * 1.1)) * ss,
        sfx_size=lettering.get("sfx_size", font_size * 3) * ss,
        stroke=max(1, round(lettering.get("stroke", border * 0.75) * ss)),
        uppercase=lettering.get("uppercase", True),
        width=lettering.get("width", 0.42),
    )
    for key in ("ink", "balloon_fill", "caption_fill", "sfx_color", "grain"):
        if key in lettering:
            setattr(style, key, lettering[key])

    panels = [
        placed
        for row, row_rects in zip(rows, rects)
        for panel, rect in zip(row.get("panels", []), row_rects)
        for placed in _unstack(panel, rect, gutter * ss)
    ]
    for panel, rect in panels:
        _draw_art(page, draw, base, panel, rect, style)
        draw.rectangle(rect.box, outline="black", width=border * ss)
    letterer = Lettering(page, style)
    for i, (panel, rect) in enumerate(panels):
        for j, balloon in enumerate(panel.get("balloons") or []):
            where = f"{path.name}: panel {i + 1}, balloon {j + 1}"
            kind = next((k for k in KINDS if k in balloon), None)
            if not kind:
                raise SpecError(f"{where}: needs one of {', '.join(KINDS)}")
            KINDS[kind](letterer, rect, balloon, where)
    return page.resize((width, height), Image.Resampling.LANCZOS)


def _unstack(panel: dict, rect: Rect, gutter: int) -> list[tuple[dict, Rect]]:
    stack = panel.get("stack")
    if not stack:
        return [(panel, rect)]
    spans = split(rect.y, rect.h, [part.get("height", 1) for part in stack], gutter)
    return [(part, Rect(rect.x, y, rect.w, h)) for part, (y, h) in zip(stack, spans)]


def _draw_art(page: Image.Image, draw: ImageDraw.ImageDraw, base: Path, panel: dict, rect: Rect, style: LetteringStyle) -> None:
    if "image" in panel:
        image_path = base / panel["image"]
        if not image_path.is_file():
            raise SpecError(f"image not found: {image_path}")
        art = fit_cover(Image.open(image_path).convert("RGB"), rect.w, rect.h, tuple(panel.get("focus", (0.5, 0.5))), panel.get("zoom", 1.0))
        page.paste(art, (rect.x, rect.y))
        return
    draw.rectangle(rect.box, fill=PLACEHOLDER)
    note = panel.get("note")
    if note:
        font = ImageFont.truetype(DIALOGUE_FONT, round(style.font_size * 0.8))
        text = wrap(str(note), font, rect.w * 0.8)
        draw.multiline_text((rect.x + rect.w / 2, rect.y + rect.h / 2), text, font=font, fill="#6b6658", anchor="mm", align="center")


def render_pages(paths: list[Path], out_dir: Path | None = None, pdf: Path | None = None) -> list[Path]:
    written, images = [], []
    for path in paths:
        image = render_page(path)
        target = (out_dir or path.parent) / f"{path.stem}.png"
        target.parent.mkdir(parents=True, exist_ok=True)
        image.save(target)
        written.append(target)
        images.append(image)
    if pdf:
        pdf.parent.mkdir(parents=True, exist_ok=True)
        images[0].save(pdf, save_all=True, append_images=images[1:], resolution=150)
        written.append(pdf)
    return written
