import math
from dataclasses import dataclass

from PIL import Image


@dataclass(frozen=True)
class Rect:
    x: int
    y: int
    w: int
    h: int

    def point(self, fx: float, fy: float) -> tuple[float, float]:
        return self.x + fx * self.w, self.y + fy * self.h

    @property
    def box(self) -> tuple[int, int, int, int]:
        return self.x, self.y, self.x + self.w, self.y + self.h


def split(start: int, length: int, weights: list[float], gutter: int) -> list[tuple[int, int]]:
    if not weights:
        return []
    available = length - gutter * (len(weights) - 1)
    total = sum(weights)
    edges = [round(available * sum(weights[:i]) / total) for i in range(len(weights) + 1)]
    return [(start + edges[i] + gutter * i, edges[i + 1] - edges[i]) for i in range(len(weights))]


def page_rects(width: int, height: int, margin: int, gutter: int, rows: list[tuple[float, list[float]]]) -> list[list[Rect]]:
    row_spans = split(margin, height - 2 * margin, [weight for weight, _ in rows], gutter)
    return [
        [Rect(x, y, w, h) for x, w in split(margin, width - 2 * margin, panel_weights, gutter)]
        for (y, h), (_, panel_weights) in zip(row_spans, rows)
    ]


def fit_cover(image: Image.Image, width: int, height: int, focus: tuple[float, float] = (0.5, 0.5), zoom: float = 1.0) -> Image.Image:
    scale = max(width / image.width, height / image.height) * zoom
    new_w, new_h = math.ceil(image.width * scale), math.ceil(image.height * scale)
    resized = image.resize((new_w, new_h), Image.Resampling.LANCZOS)
    left = min(max(round(focus[0] * new_w - width / 2), 0), new_w - width)
    top = min(max(round(focus[1] * new_h - height / 2), 0), new_h - height)
    return resized.crop((left, top, left + width, top + height))
