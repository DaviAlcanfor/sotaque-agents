import base64
import io
import json
import re
import unicodedata
from functools import cache
from pathlib import Path
from typing import Final

from PIL import Image, ImageDraw, ImageFont

from agent_api.domain.languages import Language

ASSETS: Final = Path(__file__).parent / "assets"
ARABIC_FONT: Final = ASSETS / "fonts" / "NotoNaskhArabic-Regular.ttf"

SUPERSAMPLE: Final = 2  # desenha em 2x e reduz: bordas suaves sem raqm/cairo
BACKGROUND: Final = (255, 255, 255)
INK: Final = (30, 30, 30)
GUIDE: Final = (215, 215, 215)
HIGHLIGHT: Final = (214, 40, 40)
BADGE: Final = (30, 90, 200)

# Árabe
ARABIC_CELL: Final = 240
ARABIC_GLYPH_SIZE: Final = 150
ARABIC_FORMS: Final = ("isolated", "initial", "medial", "final")

# Chinês
STROKE_CELL: Final = 200
STROKE_COLUMNS: Final = 4
HANZI_BOX: Final = 1024  # os dados do hanzi-writer ficam numa caixa de 1024 unidades
HANZI_BASELINE: Final = 900  # eixo y invertido: y_tela = 900 - y
CURVE_STEPS: Final = 12
_TOKEN: Final = re.compile(r"[MLQCZ]|-?\d+(?:\.\d+)?")


@cache
def _arabic_forms() -> dict[str, dict[str, str]]:
    """Formas de apresentação (U+FE70–FEFC) por letra base, lidas da decomposição Unicode."""
    forms: dict[str, dict[str, str]] = {}
    for codepoint in range(0xFE70, 0xFEFD):
        decomposition = unicodedata.decomposition(chr(codepoint))
        match = re.fullmatch(r"<(isolated|initial|medial|final)> ([0-9A-F]{4})", decomposition)
        if match:
            base = chr(int(match.group(2), 16))
            forms.setdefault(base, {})[match.group(1)] = chr(codepoint)

    return forms


def arabic_forms_of(letter: str) -> list[str]:
    """Formas que a letra realmente tem (letras que não ligam adiante têm só isolada e final)."""
    available = _arabic_forms().get(letter, {})

    return [available[name] for name in ARABIC_FORMS if name in available] or [letter]


def _to_png_b64(image: Image.Image, size: tuple[int, int]) -> str:
    buffer = io.BytesIO()
    image.resize(size, Image.Resampling.LANCZOS).save(buffer, format="PNG")

    return base64.b64encode(buffer.getvalue()).decode()


def _render_arabic(letter: str) -> str:
    glyphs = arabic_forms_of(letter)
    scale = SUPERSAMPLE
    cell = ARABIC_CELL * scale
    width, height = cell * len(glyphs), cell
    image = Image.new("RGB", (width, height), BACKGROUND)
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(ARABIC_FONT), ARABIC_GLYPH_SIZE * scale)
    for index, glyph in enumerate(glyphs):
        left = index * cell
        if index:
            draw.line(
                [(left, 20 * scale), (left, height - 20 * scale)], fill=GUIDE, width=2 * scale
            )
        draw.text((left + cell // 2, cell // 2), glyph, font=font, fill=INK, anchor="mm")

    return _to_png_b64(image, (width // scale, height // scale))


@cache
def _stroke_data(char: str) -> tuple[list[str], list[list[list[float]]]]:
    raw = json.loads((ASSETS / "strokes" / f"{ord(char):x}.json").read_text(encoding="utf-8"))

    return list(raw["strokes"]), list(raw["medians"])


def _flatten(path: str, to_screen: "tuple[float, float, float]") -> list[tuple[float, float]]:
    """Converte um traço SVG (M L Q C Z, absolutos) em polígono, já em coordenadas de tela."""
    scale, offset_x, offset_y = to_screen

    def point(x: float, y: float) -> tuple[float, float]:
        return offset_x + x * scale, offset_y + (HANZI_BASELINE - y) * scale

    tokens = _TOKEN.findall(path)
    polygon: list[tuple[float, float]] = []
    current = (0.0, 0.0)
    i = 0
    while i < len(tokens):
        command = tokens[i]
        i += 1
        if command == "Z":
            continue

        count = {"M": 1, "L": 1, "Q": 2, "C": 3}[command]
        pts = [(float(tokens[i + 2 * k]), float(tokens[i + 2 * k + 1])) for k in range(count)]
        i += 2 * count
        if command in "ML":
            current = pts[0]
            polygon.append(point(*current))

            continue

        for step in range(1, CURVE_STEPS + 1):
            t = step / CURVE_STEPS
            if command == "Q":
                (x1, y1), (x2, y2) = pts
                x0, y0 = current
                x = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * x1 + t**2 * x2
                y = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * y1 + t**2 * y2
            else:
                (x1, y1), (x2, y2), (x3, y3) = pts
                x0, y0 = current
                x = (
                    (1 - t) ** 3 * x0
                    + 3 * (1 - t) ** 2 * t * x1
                    + 3 * (1 - t) * t**2 * x2
                    + t**3 * x3
                )
                y = (
                    (1 - t) ** 3 * y0
                    + 3 * (1 - t) ** 2 * t * y1
                    + 3 * (1 - t) * t**2 * y2
                    + t**3 * y3
                )
            polygon.append(point(x, y))
        current = pts[-1]

    return polygon


def _render_hanzi(char: str) -> str:
    strokes, medians = _stroke_data(char)
    # um quadro por traço (cumulativo) + um quadro final com o caractere completo
    frames = len(strokes) + 1
    columns = min(STROKE_COLUMNS, frames)
    rows = -(-frames // columns)
    scale = SUPERSAMPLE
    cell = STROKE_CELL * scale
    image = Image.new("RGB", (columns * cell, rows * cell), BACKGROUND)
    draw = ImageDraw.Draw(image)
    badge_font = ImageFont.load_default(size=16 * scale)
    margin = 10 * scale
    to_screen_scale = (cell - 2 * margin) / HANZI_BOX

    for frame in range(frames):
        left, top = (frame % columns) * cell, (frame // columns) * cell
        draw.rectangle(
            [left + 2, top + 2, left + cell - 2, top + cell - 2], outline=GUIDE, width=scale
        )
        draw.line(
            [(left, top + cell // 2), (left + cell, top + cell // 2)], fill=GUIDE, width=scale
        )
        draw.line(
            [(left + cell // 2, top), (left + cell // 2, top + cell)], fill=GUIDE, width=scale
        )
        shown = min(frame + 1, len(strokes))
        transform = (to_screen_scale, left + margin, top + margin)
        for index in range(shown):
            is_new = frame < len(strokes) and index == frame
            draw.polygon(_flatten(strokes[index], transform), fill=HIGHLIGHT if is_new else INK)
        if frame < len(strokes):  # número do traço novo, no ponto onde ele começa
            sx, sy = medians[frame][0]
            cx = left + margin + sx * to_screen_scale
            cy = top + margin + (HANZI_BASELINE - sy) * to_screen_scale
            radius = 11 * scale
            draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=BADGE)
            draw.text((cx, cy), str(frame + 1), font=badge_font, fill=BACKGROUND, anchor="mm")

    return _to_png_b64(image, (columns * STROKE_CELL, rows * STROKE_CELL))


@cache
def render_symbol(language: Language, symbol: str) -> str:
    """PNG (base64) do símbolo: formas do árabe ou ordem dos traços do chinês."""
    if language is Language.AR:
        return _render_arabic(symbol)

    if language is Language.ZH:
        return _render_hanzi(symbol)

    raise ValueError(f"{language.value} não tem trilha de alfabeto")
