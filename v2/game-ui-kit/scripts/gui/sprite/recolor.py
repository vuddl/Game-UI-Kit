"""Colour variants (user 08/12): the same drawing in other colours.

A plan component with master {"kind": "variant", "of": <base>, "colors": [["#from", "#to"], ...]} gets the
base master recoloured instead of a generated image. The sprite step and the PSD step share this one
function: a PSD variant is the base's recipe with every colour mapped the same way, so the two never drift
apart.

Band-matched replacement (user 09/12), as Photoshop's Replace Color per colour band:
- each pixel follows the pairs whose `from` colour is nearest in Lab (soft weights, BAND_SIGMA): the face
  the face pair, the shadow band the shadow pair; a gradient between two bands blends them;
- under each pair its hue turns to the pair's `to` hue (keeping HUE_KEEP of its own offset), and its
  saturation and value scale by the pair's ratios;
- how much a pixel changes at all is its hue nearness to any `from` (HUE_SIGMA degrees);
- grey pixels (outline black, white highlights) are left as they are (the effect fades in between
  saturation GREY_S and FULL_S).

A `from` colour that is grey itself (a grey button made blue) matches by value instead of hue.
"""

from __future__ import annotations

import numpy as np

HUE_SIGMA = 28.0      # degrees: how far around a `from` hue the change reaches
GREY_S, FULL_S = 0.06, 0.22
BAND_SIGMA = 16.0     # Lab units: how sharply a pixel follows the band (pair) it is nearest to
DARK_V = 0.12         # value under which a pixel is outline/shadow black and is not recoloured (fades in to 2x)
HUE_KEEP = 0.5        # share of a pixel's hue offset from its band's `from` hue that the variant keeps


def _hex(c: str) -> np.ndarray:
    c = c.lstrip("#")
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float) / 255.0


def rgb_to_hsv(rgb: np.ndarray) -> np.ndarray:
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx, mn = rgb.max(-1), rgb.min(-1)
    d = mx - mn
    h = np.zeros_like(mx)
    safe = np.where(d > 1e-9, d, 1)
    h = np.where(mx == r, ((g - b) / safe) % 6, h)
    h = np.where(mx == g, (b - r) / safe + 2, h)
    h = np.where(mx == b, (r - g) / safe + 4, h)
    h = np.where(d > 1e-9, h * 60.0, 0.0)
    s = np.where(mx > 1e-9, d / np.where(mx > 1e-9, mx, 1), 0.0)
    return np.stack([h, s, mx], -1)


def hsv_to_rgb(hsv: np.ndarray) -> np.ndarray:
    h, s, v = hsv[..., 0] % 360.0, np.clip(hsv[..., 1], 0, 1), np.clip(hsv[..., 2], 0, 1)
    c = v * s
    x = c * (1 - np.abs((h / 60.0) % 2 - 1))
    m = v - c
    k = (h // 60).astype(int) % 6
    z = np.zeros_like(h)
    r = np.choose(k, [c, x, z, z, x, c])
    g = np.choose(k, [x, c, c, x, z, z])
    b = np.choose(k, [z, z, x, c, c, x])
    return np.stack([r + m, g + m, b + m], -1)


def _hue_dist(a, b):
    d = np.abs(a - b) % 360.0
    return np.minimum(d, 360.0 - d)


def _lab(rgb: np.ndarray) -> np.ndarray:
    from skimage.color import rgb2lab

    return rgb2lab(rgb.reshape(-1, 1, 3))[:, 0, :]


def recolor_rgb(rgb: np.ndarray, pairs: list[list[str]], keep: float = HUE_KEEP) -> np.ndarray:
    """RGB floats 0-1 (any shape [..., 3]) recoloured by the pairs, band by band (user 09/12: the claim button
    came out lemon with an olive lower band when every green took the pair of the nearest hue).
    - which pairs a pixel follows: its Lab distance to each `from` colour (soft, BAND_SIGMA), so the face
      follows the face pair, the dark band the dark pair, and a gradient between them blends the two;
    - each pair maps as before (hue turned by the pair's difference, saturation and value scaled by its
      ratios), with the pixel's own hue offset from the `from` hue kept at HUE_KEEP;
    - how much a pixel changes at all: its hue nearness to any `from` (grey outline and white shine stay)."""
    shape = rgb.shape
    flat = rgb.reshape(-1, 3)
    hsv = rgb_to_hsv(flat)
    h, s, v = hsv[:, 0], hsv[:, 1], hsv[:, 2]
    chroma = np.clip((s - GREY_S) / (FULL_S - GREY_S), 0, 1)
    srcs = _lab(np.array([_hex(a) for a, _ in pairs]))
    dist = np.linalg.norm(_lab(flat)[:, None, :] - srcs[None], axis=-1)
    w = np.exp(-(dist / BAND_SIGMA) ** 2) + 1e-12
    w = w / w.sum(1, keepdims=True)
    out = np.zeros_like(flat)
    reach = np.zeros(len(flat))
    for i, (src, dst) in enumerate(pairs):
        fh, fs, fv = rgb_to_hsv(_hex(src))
        th, ts, tv = rgb_to_hsv(_hex(dst))
        if fs < FULL_S:                                   # a grey `from`: match by value among grey pixels
            r = np.exp(-((v - fv) / 0.18) ** 2) * (1 - chroma)
            nh = np.full(h.shape, th)
        else:
            r = np.exp(-(_hue_dist(h, fh) / HUE_SIGMA) ** 2) * chroma
            off = (h - fh + 180.0) % 360.0 - 180.0
            nh = th + keep * off
        ns = s * (ts / fs) if fs > 1e-6 else np.full(s.shape, ts)
        nv = v * (tv / fv) if fv > 1e-6 else np.full(v.shape, tv)
        out += w[:, i:i + 1] * hsv_to_rgb(np.stack([nh, ns, nv], -1))
        reach = np.maximum(reach, r)
    # near-black stays (the outline and the drop shadow under a button): a dark tint scaled by the band's value
    # ratio came out brown (Shop PSD 09/12: #071b00 under the claim button became #492101, the demo is ~#140000)
    dark = np.clip((v - DARK_V) / DARK_V, 0, 1)
    a = (np.clip(reach * 1.4, 0, 1) * dark)[:, None]
    return np.clip(flat * (1 - a) + out * a, 0, 1).reshape(shape)


def recolor(rgba: np.ndarray, pairs: list[list[str]]) -> np.ndarray:
    """An RGBA uint8 image recoloured; alpha kept."""
    out = rgba.copy()
    out[..., :3] = np.round(recolor_rgb(rgba[..., :3].astype(float) / 255.0, pairs) * 255).astype(np.uint8)
    return out


def recolor_hex(color: str, pairs: list[list[str]]) -> str:
    # a recipe colour is one band's colour (the bottom band's inner shadow, the bevel's shadow): it takes the
    # band's hue exactly (user 09/12, Shop PSD: the claim button's shadow #075600 came out red-orange #e94003
    # instead of the demo's orange); the hue spread kept for sprite pixels is texture, not wanted here
    c = recolor_rgb(_hex(color)[None, None, :], pairs, keep=0.0)[0, 0]
    return "#%02x%02x%02x" % tuple(int(round(v * 255)) for v in c)


def recolor_recipe(recipe: dict, pairs: list[list[str]]) -> dict:
    """A copy of a PSD recipe with every colour mapped (fills, gradients, effect colours, texture colours and
    tints): the same layer structure in the variant's colours."""
    import copy
    import re

    hexre = re.compile(r"^#[0-9a-fA-F]{6}$")

    def walk(x):
        if isinstance(x, dict):
            return {k: walk(v) for k, v in x.items()}
        if isinstance(x, list):
            return [walk(v) for v in x]
        if isinstance(x, str) and hexre.match(x):
            return recolor_hex(x, pairs)
        return x

    out = walk(copy.deepcopy(recipe))
    out.pop("check", None)
    return out
