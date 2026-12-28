import math
import random
import zlib
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .layout import Rect
from .scene import SpecError

FONTS = Path(__file__).parent / "fonts"
DIALOGUE_FONT = FONTS / "Kalam-Bold.ttf"
CAPTION_FONT = FONTS / "IMFeENsc28P.ttf"
SFX_FONT = FONTS / "Bangers-Regular.ttf"
CORNERS = {"top-left", "top-right", "bottom-left", "bottom-right"}
BALLOON_STYLES = {"speech", "whisper", "shout"}

Point = tuple[float, float]


@dataclass
class LetteringStyle:
    font_size: int
    caption_size: int
    sfx_size: int
    stroke: int
    uppercase: bool = True
    width: float = 0.42
    ink: str = "#151112"
    balloon_fill: str = "#ece2c5"
    caption_fill: str = "#e6d3a3"
    sfx_color: str = "#ffcc33"
    grain: float = 0.07


class Lettering:
    def __init__(self, page: Image.Image, style: LetteringStyle):
        self.page = page
        self.style = style
        self.draw = ImageDraw.Draw(page)
        self._paper: dict[str, Image.Image] = {}

    def paper(self, colour: str) -> Image.Image:
        if colour not in self._paper:
            noise = Image.effect_noise(self.page.size, 40).convert("RGB")
            self._paper[colour] = Image.blend(Image.new("RGB", self.page.size, colour), noise, self.style.grain)
        return self._paper[colour]

    def fill(self, outline: list[Point], colour: str) -> None:
        mask = Image.new("L", self.page.size, 0)
        ImageDraw.Draw(mask).polygon(outline, fill=255)
        self.page.paste(self.paper(colour), (0, 0), mask)


def wrap(text: str, font: ImageFont.FreeTypeFont, max_width: float) -> str:
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split():
            candidate = f"{line} {word}".strip()
            if line and font.getlength(candidate) > max_width:
                lines.append(line)
                line = word
            else:
                line = candidate
        lines.append(line)
    return "\n".join(lines)


def _text(spec: dict, key: str, uppercase: bool) -> str:
    text = str(spec[key]).strip()
    return text.upper() if spec.get("uppercase", uppercase) else text


def _point(rect: Rect, spec: dict, key: str, where: str) -> Point:
    value = spec.get(key)
    if not (isinstance(value, (list, tuple)) and len(value) == 2):
        raise SpecError(f"{where}: '{key}' must be [x, y] as fractions of the panel, e.g. [0.5, 0.2]")
    return rect.point(*value)


def _measure(draw: ImageDraw.ImageDraw, text: str, font, spacing: float, align: str):
    left, top, right, bottom = draw.multiline_textbbox((0, 0), text, font=font, spacing=spacing, align=align)
    return left, top, right - left, bottom - top


def _clamp(value: float, low: float, high: float) -> float:
    return min(max(value, low), high) if low <= high else (low + high) / 2


def fit_ellipse(half_widths: list[float], line_height: float, aspect: float | None = None, steps: int = 200) -> tuple[float, float]:
    half_height = len(half_widths) * line_height / 2
    corners = [
        (w, max(abs(i * line_height - half_height), abs((i + 1) * line_height - half_height)))
        for i, w in enumerate(half_widths)
    ]
    if aspect is not None:
        ry = max(math.hypot(x / aspect, y) for x, y in corners)
        return aspect * ry, ry
    best = None
    for step in range(1, steps + 1):
        ry = half_height * (1 + 2 * step / steps)
        rx = max(x / math.sqrt(1 - (y / ry) ** 2) for x, y in corners)
        if best is None or rx * ry < best[0] * best[1]:
            best = (rx, ry)
    return best


def _bezier(a: Point, control: Point, b: Point, steps: int = 12) -> list[Point]:
    return [
        ((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * control[0] + t ** 2 * b[0],
         (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * control[1] + t ** 2 * b[1])
        for t in (i / steps for i in range(steps + 1))
    ]


def balloon_outline(cx: float, cy: float, rx: float, ry: float, kind: str, seed: int, tip: Point | None = None,
                    bend: float = 1.0) -> list[Point]:
    rng = random.Random(seed)
    phases = [rng.uniform(0, 2 * math.pi) for _ in range(3)]
    spikes = max(14, round((rx + ry) / 9)) * 2 if kind == "shout" else 0
    spike_depth = [rng.uniform(0.12, 0.2) for _ in range(spikes)]

    def at(t: float) -> Point:
        if kind == "shout":
            index = round(t / (2 * math.pi) * spikes) % spikes
            r = 1 + (spike_depth[index] if index % 2 == 0 else -0.04)
        else:
            r = 1 + 0.022 * math.sin(2 * t + phases[0]) + 0.016 * math.sin(3 * t + phases[1]) + 0.008 * math.sin(5 * t + phases[2])
        return cx + rx * r * math.cos(t), cy + ry * r * math.sin(t)

    count = spikes if kind == "shout" else 120
    if tip is None:
        return [at(2 * math.pi * i / count) for i in range(count)]

    alpha = math.atan2((tip[1] - cy) / ry, (tip[0] - cx) / rx)
    edge = (cx + rx * math.cos(alpha), cy + ry * math.sin(alpha))
    base = min(0.32 * min(rx, ry), 0.3 * math.dist(edge, tip))
    half = _clamp(base / math.hypot(rx * math.sin(alpha), ry * math.cos(alpha)), 0.05, 0.5)
    start, end = alpha + half, alpha - half + 2 * math.pi
    arc = [at(start + (end - start) * i / count) for i in range(count + 1)]
    base_out, base_in = arc[-1], arc[0]
    if kind == "shout":
        return arc + [tip]
    mid = ((base_out[0] + base_in[0]) / 2, (base_out[1] + base_in[1]) / 2)
    dx, dy = tip[0] - mid[0], tip[1] - mid[1]
    length = math.hypot(dx, dy) or 1.0
    offset = 0.18 * length * (1 if dx >= 0 else -1) * bend
    nx, ny = -dy / length * offset, dx / length * offset
    c_out = ((base_out[0] + tip[0]) / 2 + nx, (base_out[1] + tip[1]) / 2 + ny)
    c_in = ((base_in[0] + tip[0]) / 2 + nx * 0.6, (base_in[1] + tip[1]) / 2 + ny * 0.6)
    return arc + _bezier(base_out, c_out, tip)[1:] + _bezier(tip, c_in, base_in)[1:-1]


def _stroke(draw: ImageDraw.ImageDraw, outline: list[Point], colour: str, width: int, dashed: bool) -> None:
    closed = [*outline, outline[0]]
    if not dashed:
        draw.line(closed, fill=colour, width=width, joint="curve")
        return
    dash, gap, carried, drawing = width * 4.0, width * 3.0, 0.0, True
    for a, b in zip(closed, closed[1:]):
        segment = math.dist(a, b)
        position = 0.0
        while position < segment:
            step = min((dash if drawing else gap) - carried, segment - position)
            if drawing:
                t0, t1 = position / segment, (position + step) / segment
                draw.line([(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0),
                           (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)], fill=colour, width=width)
            position += step
            carried += step
            if carried >= (dash if drawing else gap) - 1e-6:
                carried, drawing = 0.0, not drawing


def _tail_hidden(cx: float, cy: float, rx: float, ry: float, tip: Point, kind: str, minimum: float) -> bool:
    dx, dy = (tip[0] - cx) / rx, (tip[1] - cy) / ry
    reach = math.hypot(dx, dy)
    if reach == 0:
        return True
    edge = math.hypot(dx / reach * rx, dy / reach * ry)
    outline = 1.2 if kind == "shout" else 1.05
    return (reach - outline) * edge < minimum


def draw_speech(lettering: Lettering, rect: Rect, spec: dict, where: str) -> None:
    style, draw = lettering.style, lettering.draw
    kind = spec.get("style", "speech")
    if kind not in BALLOON_STYLES:
        raise SpecError(f"{where}: balloon style must be one of {', '.join(sorted(BALLOON_STYLES))}")
    font = ImageFont.truetype(DIALOGUE_FONT, round(spec.get("size", 1) * style.font_size))
    spacing = -font.size * 0.12
    text = wrap(_text(spec, "speech", style.uppercase), font, spec.get("width", style.width) * rect.w)
    left, top, text_w, text_h = _measure(draw, text, font, spacing, "center")
    pad = font.size * (0.55 if kind == "shout" else 0.4)
    lines = text.split("\n")
    aspect = spec.get("aspect")
    if aspect is not None and (isinstance(aspect, bool) or not isinstance(aspect, (int, float)) or aspect <= 0):
        raise SpecError(f"{where}: 'aspect' must be a positive number, the balloon's width divided by its height")
    bend = spec.get("bend", 1)
    if isinstance(bend, bool) or not isinstance(bend, (int, float)):
        raise SpecError(f"{where}: 'bend' must be a number: -1 curves the tail the other way, 0 draws it straight")
    rx, ry = fit_ellipse([font.getlength(line) / 2 for line in lines], text_h / len(lines), aspect)
    rx, ry = rx + pad, ry + pad
    cx, cy = _point(rect, spec, "at", where)
    edge = style.stroke * 3 + (max(rx, ry) * 0.2 if kind == "shout" else 0)
    cx = _clamp(cx, rect.x + rx + edge, rect.x + rect.w - rx - edge)
    cy = _clamp(cy, rect.y + ry + edge, rect.y + rect.h - ry - edge)
    tip = None
    if "tail" in spec:
        tx, ty = _point(rect, spec, "tail", where)
        tip = (_clamp(tx, rect.x, rect.x + rect.w), _clamp(ty, rect.y, rect.y + rect.h))
        if _tail_hidden(cx, cy, rx, ry, tip, kind, font.size * 0.5):
            raise SpecError(f"{where}: the tail's tip is inside the balloon or too close to its edge to show; "
                            "move 'tail' further from the balloon")

    outline = balloon_outline(cx, cy, rx, ry, kind, seed=zlib.crc32(text.encode()), tip=tip, bend=bend)
    lettering.fill(outline, spec.get("fill", style.balloon_fill))
    _stroke(draw, outline, style.ink, style.stroke, dashed=kind == "whisper")
    draw.multiline_text((cx - text_w / 2 - left, cy - text_h / 2 - top), text, font=font, fill=style.ink, spacing=spacing, align="center")


def draw_caption(lettering: Lettering, rect: Rect, spec: dict, where: str) -> None:
    style, draw = lettering.style, lettering.draw
    font = ImageFont.truetype(CAPTION_FONT, round(spec.get("size", 1) * style.caption_size))
    spacing = font.size * 0.1
    text = wrap(_text(spec, "caption", False), font, spec.get("width", style.width) * rect.w)
    left, top, text_w, text_h = _measure(draw, text, font, spacing, "left")
    pad_x, pad_y = font.size * 0.55, font.size * 0.4
    box_w, box_h = text_w + 2 * pad_x, text_h + 2 * pad_y
    at = spec.get("at", "top-left")
    inset = style.stroke * 3
    if isinstance(at, str):
        if at not in CORNERS:
            raise SpecError(f"{where}: caption 'at' must be one of {', '.join(sorted(CORNERS))} or [x, y]")
        x = rect.x + inset if at.endswith("left") else rect.x + rect.w - inset - box_w
        y = rect.y + inset if at.startswith("top") else rect.y + rect.h - inset - box_h
    else:
        x, y = _point(rect, spec, "at", where)
    box = [(x, y), (x + box_w, y), (x + box_w, y + box_h), (x, y + box_h)]
    lettering.fill(box, spec.get("fill", style.caption_fill))
    draw.rectangle((x, y, x + box_w, y + box_h), outline=style.ink, width=style.stroke)
    draw.multiline_text((x + pad_x - left, y + pad_y - top), text, font=font, fill=style.ink, spacing=spacing, align="left")


def draw_sfx(lettering: Lettering, rect: Rect, spec: dict, where: str) -> None:
    style = lettering.style
    font = ImageFont.truetype(SFX_FONT, round(spec.get("size", 1) * style.sfx_size))
    text = str(spec["sfx"]).strip().upper()
    stroke = max(2, round(font.size * 0.08))
    probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    left, top, right, bottom = probe.textbbox((0, 0), text, font=font, stroke_width=stroke)
    depth = max(2, round(font.size * 0.07))
    layer = Image.new("RGBA", (right - left + depth, bottom - top + depth), (0, 0, 0, 0))
    canvas = ImageDraw.Draw(layer)
    for step in range(depth, 0, -1):
        canvas.text((step - left, step - top), text, font=font, fill=style.ink, stroke_width=stroke, stroke_fill=style.ink)
    canvas.text((-left, -top), text, font=font, fill=spec.get("color", style.sfx_color), stroke_width=stroke, stroke_fill=style.ink)
    layer = layer.rotate(spec.get("rotate", 0), resample=Image.Resampling.BICUBIC, expand=True)
    cx, cy = _point(rect, spec, "at", where)
    x = _clamp(cx - layer.width / 2, rect.x + style.stroke, rect.x + rect.w - layer.width - style.stroke)
    y = _clamp(cy - layer.height / 2, rect.y + style.stroke, rect.y + rect.h - layer.height - style.stroke)
    lettering.page.paste(layer, (round(x), round(y)), layer)


KINDS = {"speech": draw_speech, "caption": draw_caption, "sfx": draw_sfx}
