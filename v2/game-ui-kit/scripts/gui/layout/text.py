"""Live text of an assembled screen (moved from the old uikit.py: text_ink_bounds, text_layer).

Ordinary text is never part of a sprite (N10): it is drawn here from the
plan's `label` / `texts`, centred in its box and shrunk to fit. The font is a
file of the kit (`fonts/`) when the style names one; otherwise the installed font whose drawing
of the same words is nearest the demo (psd/fonts.choose, the one the PSD uses: user 07/12), and
when none can be chosen the common system font for the role (bold for buttons, titles and tabs, regular for the
rest), reported as a substitute font, and Pillow's built-in font only when no system
font is found.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageFont

from ..policy import policy as P


_BOLD_ROLES = ("button", "title", "tab", "lettering", "badge", "header")
_SYSTEM_FONTS = {"bold": ("arialbd.ttf", "segoeuib.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"),
                 "regular": ("arial.ttf", "segoeui.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf")}


def pick_font(path: str | Path | None, role: str | None) -> tuple[str | None, str]:
    """(font file to use or None for Pillow's own, "kit" | "substitute" | "builtin")."""
    if path and Path(path).is_file():
        return str(path), "kit"
    weight = "bold" if any(r in str(role or "") for r in _BOLD_ROLES) else "regular"
    for name in _SYSTEM_FONTS[weight]:
        try:
            ImageFont.truetype(name, 12)
            return name, "substitute"
        except OSError:
            continue
    return None, "builtin"


def load_font(size: int, path: str | Path | None = None):
    if path and (Path(path).is_file() or not Path(path).parent.parts):
        try:
            return ImageFont.truetype(str(path), int(size))
        except OSError:
            pass
    return ImageFont.load_default(int(size))


def ink_bounds(text: str, font) -> tuple[int, int, int, int]:
    """Visible glyph bounds in the font's default drawing coordinates."""
    bounds = font.getmask(text).getbbox()
    if bounds is None:
        return 0, 0, 0, 0
    left, top, _, _ = font.getbbox(text)
    return left + bounds[0], top + bounds[1], left + bounds[2], top + bounds[3]


def auto_color(demo_crop: Image.Image) -> str:
    """The colour of the text in the approved image: the pixels far from the crop's own
    median colour (the surface the text sits on). White when nothing stands out."""
    import numpy as np

    px = np.asarray(demo_crop.convert("RGB"), dtype=np.int32).reshape(-1, 3)
    if len(px) == 0:
        return "#FFFFFF"
    base = np.median(px, axis=0)
    dist = np.abs(px - base).max(axis=1)
    far = px[dist > 60]
    if len(far) < max(8, 0.01 * len(px)):
        return "#FFFFFF"
    core = far[np.abs(far - np.median(far, axis=0)).max(axis=1) <= 60]
    r, g, b = (int(v) for v in np.median(core if len(core) else far, axis=0))
    return f"#{r:02X}{g:02X}{b:02X}"


def draw(canvas_size: tuple[int, int], text: str, box: list[float], style: dict | None = None,
         font_path: str | Path | None = None, role: str | None = None,
         nearest: str | Path | None = None) -> tuple[Image.Image, dict]:
    """(RGBA layer of the canvas size with the text centred in `box`, info). info["font"] names
    the font drawn with and info["font_source"] says whether it is the kit's, the installed font
    nearest the demo (`nearest`, the one the PSD uses: user 07/12), a substitute system font
    (`font_substitute`: the report must say so) or Pillow's built-in one."""
    pol = P.load()
    wanted = font_path
    if not (font_path and Path(font_path).is_file()) and nearest and Path(nearest).is_file():
        font_path, source = str(nearest), "nearest"
    else:
        font_path, source = pick_font(font_path, role)
    style = style or {}
    x, y, w, h = (float(v) for v in box)
    color = ImageColor.getrgb(str(style.get("color") or "#FFFFFF"))[:3]
    stroke = int(round(float(style.get("stroke") or 0)))
    size = int(round(float(style.get("size") or max(8, h * float(pol.runner("layout.text_size_ratio"))))))
    fit = float(pol.runner("layout.text_fit_ratio"))
    limit = (w * fit, h * fit)
    font = load_font(size, font_path)
    bounds = ink_bounds(text, font)

    def fits() -> bool:
        return bounds[2] - bounds[0] + stroke * 2 <= limit[0] and bounds[3] - bounds[1] + stroke * 2 <= limit[1]

    while not fits() and size > 6:
        size -= 1
        font = load_font(size, font_path)
        bounds = ink_bounds(text, font)
    align = str(style.get("align") or "center")
    cx = {"left": x + (bounds[2] - bounds[0]) / 2, "right": x + w - (bounds[2] - bounds[0]) / 2}.get(align, x + w / 2)
    position = (cx - (bounds[0] + bounds[2]) / 2, y + h / 2 - (bounds[1] + bounds[3]) / 2)
    layer = Image.new("RGBA", canvas_size, (0, 0, 0, 0))
    if stroke:
        outline = ImageColor.getrgb(str(style.get("stroke_color") or "#141414"))[:3]
        mask = Image.new("L", canvas_size, 0)
        ImageDraw.Draw(mask).text(position, text, font=font, fill=255, stroke_width=stroke, stroke_fill=255)
        layer = Image.merge("RGBA", [Image.new("L", canvas_size, c) for c in outline] + [mask])
    mask = Image.new("L", canvas_size, 0)
    ImageDraw.Draw(mask).text(position, text, font=font, fill=255)
    layer.alpha_composite(Image.merge("RGBA", [Image.new("L", canvas_size, c) for c in color] + [mask]))
    return layer, {"size": size, "fits": fits(), "color": "#%02X%02X%02X" % color,
                   "font": Path(font_path).name if font_path else "pillow-default", "font_source": source,
                   "font_substitute": source != "kit", "font_wanted": Path(wanted).name if wanted else None}
