"""Synthetic pictures and charts. Nothing here comes from a real photo."""

from __future__ import annotations

import math
import random

from PIL import Image, ImageDraw, ImageFilter
from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas

from benchmarks.synthetic.model import Figure

WIDTH = 640


def _noise(rng: random.Random, size: tuple[int, int], cell: int) -> Image.Image:
    small = (max(2, size[0] // cell), max(2, size[1] // cell))
    return Image.frombytes("L", small, rng.randbytes(small[0] * small[1])).resize(size, Image.Resampling.BICUBIC)


def _landscape(rng: random.Random, size: tuple[int, int]) -> Image.Image:
    width, height = size
    image = Image.new("RGB", size)
    draw = ImageDraw.Draw(image)
    horizon = int(height * rng.uniform(0.35, 0.5))
    for y in range(horizon):
        t = y / horizon
        draw.line([(0, y), (width, y)], fill=(int(120 + 90 * t), int(165 + 55 * t), int(205 + 25 * t)))
    for y in range(horizon, height):
        t = (y - horizon) / (height - horizon)
        draw.line([(0, y), (width, y)], fill=(int(120 - 40 * t), int(140 - 25 * t), int(70 - 25 * t)))
    vanishing = width * rng.uniform(0.3, 0.7)
    for i in range(-14, 30):
        draw.line([(vanishing, horizon), (i * width / 15, height)], fill=(84, 98, 44), width=5)
    for _ in range(16):
        x, r = rng.uniform(0, width), rng.uniform(16, 44)
        draw.rectangle([x - 3, horizon - r * 0.6, x + 3, horizon + 6], fill=(70, 54, 40))
        draw.ellipse([x - r, horizon - r * 2, x + r, horizon - r * 0.3], fill=(50, int(rng.uniform(80, 115)), 48))
    texture = _noise(rng, size, 4).convert("RGB")
    return Image.blend(image.filter(ImageFilter.GaussianBlur(1.2)), texture, 0.09)


def _micrograph(rng: random.Random, size: tuple[int, int]) -> Image.Image:
    image = Image.merge("RGB", [_noise(rng, size, 60).point(lambda v, b=b: b + v // 6) for b in (196, 170, 128)])
    draw = ImageDraw.Draw(image)
    for _ in range(170):
        x, y, r = rng.uniform(0, size[0]), rng.uniform(0, size[1]), rng.uniform(8, 48)
        shade = int(rng.uniform(50, 150))
        points = [
            (x + r * rng.uniform(0.7, 1.1) * math.cos(a * math.pi / 5), y + r * rng.uniform(0.7, 1.1) * math.sin(a * math.pi / 5))
            for a in range(10)
        ]  # fmt: skip
        draw.polygon(points, fill=(shade + 40, shade + 14, shade // 2), outline=(60, 42, 26))
    return image.filter(ImageFilter.GaussianBlur(1.0))


def _map(rng: random.Random, size: tuple[int, int]) -> Image.Image:
    field = _noise(rng, size, 130)
    palette: list[int] = []
    for value in range(256):
        palette += [(222, 235, 205), (190, 217, 160), (150, 193, 122), (104, 160, 92), (58, 120, 74)][
            min(4, value // 52)
        ]
    field.putpalette(palette)
    image = field.convert("RGB")
    draw = ImageDraw.Draw(image)
    y = size[1] * rng.uniform(0.3, 0.7)
    points = []
    for x in range(0, size[0] + 30, 30):
        y += rng.uniform(-16, 16)
        points.append((x, y))
    draw.line(points, fill=(70, 130, 190), width=9, joint="curve")
    for _ in range(9):
        x, y = rng.uniform(30, size[0] - 30), rng.uniform(30, size[1] - 30)
        draw.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(190, 50, 40), outline=(255, 255, 255), width=3)
    return image


def _infographic(rng: random.Random, size: tuple[int, int]) -> Image.Image:
    """A tall soil profile: distinct layers make it obvious when a slice is missing."""
    width, height = size
    image = Image.new("RGB", size, (226, 238, 245))
    draw = ImageDraw.Draw(image)
    colors = [(96, 140, 62), (72, 50, 34), (112, 78, 48), (152, 112, 70), (188, 154, 104), (150, 150, 146)]
    edges = [0.1, 0.16, 0.36, 0.56, 0.76, 0.9, 1.0]
    for color, top, bottom in zip(colors, edges, edges[1:], strict=False):
        draw.rectangle([0, top * height, width, bottom * height], fill=color)
        for _ in range(130):
            x, y, r = rng.uniform(0, width), rng.uniform(top, bottom) * height, rng.uniform(2, 9)
            draw.ellipse([x - r, y - r, x + r, y + r], fill=tuple(max(0, c - 22) for c in color))
    for _ in range(26):
        x, y = rng.uniform(0, width), 0.13 * height
        for _ in range(int(rng.uniform(6, 22))):
            nx, ny = x + rng.uniform(-16, 16), y + height * 0.02
            draw.line([(x, y), (nx, ny)], fill=(226, 208, 170), width=4)
            x, y = nx, ny
    return image


def picture(figure: Figure) -> Image.Image:
    """Return the full picture for a raster figure."""
    rng = random.Random(figure.seed)
    size = (WIDTH, int(WIDTH * figure.aspect))
    painters = {"landscape": _landscape, "micrograph": _micrograph, "map": _map, "infographic": _infographic}
    return painters[figure.kind](rng, size)


def draw_chart(
    canvas: Canvas, figure: Figure, x: float, y: float, width: float, height: float, accent: str
) -> list[str]:
    """Draw a vector chart with its lower-left corner at (x, y). Return the text it contains."""
    printed: list[str] = []

    def label(text: str, tx: float, ty: float, align: str = "centre") -> None:
        printed.append(text)
        canvas.setFillColor(HexColor("#444444"))
        canvas.setFont("Helvetica", 6.5)
        {"centre": canvas.drawCentredString, "right": canvas.drawRightString, "left": canvas.drawString}[align](
            tx, ty, text
        )

    left, bottom, right, top = x + 26, y + 16, x + width - 4, y + height - 14
    peak = max(value for _, value in figure.data)
    step = next(s for s in (1, 2, 5, 10, 20, 25, 50, 100, 200, 500, 1000) if peak / s <= 5)
    scale = (top - bottom) / (math.ceil(peak / step) * step)
    canvas.setLineWidth(0.4)
    for tick in range(math.ceil(peak / step) + 1):
        ty = bottom + tick * step * scale
        canvas.setStrokeColor(HexColor("#d5d5d5"))
        canvas.line(left, ty, right, ty)
        label(str(tick * step), left - 4, ty - 2, "right")
    label(figure.unit, x + 2, top + 6, "left")
    slot = (right - left) / len(figure.data)
    points = []
    for i, (name, value) in enumerate(figure.data):
        centre = left + slot * (i + 0.5)
        label(name, centre, bottom - 9)
        points.append((centre, bottom + value * scale))
        if figure.kind == "bar":
            canvas.setFillColor(HexColor(accent))
            canvas.rect(centre - slot * 0.32, bottom, slot * 0.64, value * scale, stroke=0, fill=1)
    if figure.kind == "line":
        canvas.setStrokeColor(HexColor(accent))
        canvas.setFillColor(HexColor(accent))
        canvas.setLineWidth(1.5)
        for start, end in zip(points, points[1:], strict=False):
            canvas.line(*start, *end)
        for px, py in points:
            canvas.circle(px, py, 2, stroke=0, fill=1)
    return printed
