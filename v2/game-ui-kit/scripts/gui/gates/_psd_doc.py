"""Static PSD reader shared by the psd.* and delivery.* gates.

Reads a PSD once with psd-tools and exposes a flat, z-ordered list of layers
with the facts the gates need (effective visibility, clipping base, effects,
alpha masks on demand, embedded PSB documents). Never writes the file.

Documents are cached in memory: (path, mtime_ns, size) -> sha256 -> Doc, so
cases that share a file (or byte-identical copies, e.g. export/psd and
export/delivery/PSD) are parsed once per process. Per-analysis results are
memoised on the Doc itself (Doc.memo).
"""

from __future__ import annotations

import hashlib
import io
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

logging.getLogger("psd_tools").setLevel(logging.ERROR)

RASTER_KINDS = ("pixel", "smartobject")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


_SHA_BY_STAT: dict[tuple[str, int, int], str] = {}
_DOC_BY_SHA: dict[str, "Doc"] = {}


def file_sha(path: Path) -> str:
    p = Path(path).resolve()
    st = p.stat()
    key = (str(p).lower(), st.st_mtime_ns, st.st_size)
    if key not in _SHA_BY_STAT:
        _SHA_BY_STAT[key] = sha256_file(p)
    return _SHA_BY_STAT[key]


def load(path: Path) -> "Doc":
    """Open a PSD/PSB (cached by path+mtime, then by content hash)."""
    from psd_tools import PSDImage

    sha = file_sha(path)
    doc = _DOC_BY_SHA.get(sha)
    if doc is None:
        doc = Doc(PSDImage.open(str(path)), where=str(path), sha256=sha)
        _DOC_BY_SHA[sha] = doc
    return doc


def area(b) -> int:
    return max(0, b[2] - b[0]) * max(0, b[3] - b[1])


def inter(a, b) -> tuple[int, int, int, int]:
    return (max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3]))


def iou(a, b) -> float:
    i = area(inter(a, b))
    u = area(a) + area(b) - i
    return i / u if u else 0.0


def blend_name(layer) -> str:
    return str(layer.blend_mode).split(".")[-1].upper()


def _fx_on(layer) -> bool:
    try:
        eff = layer.effects
        if not eff or not getattr(eff, "enabled", True):
            return False
        return any(getattr(e, "enabled", True) for e in eff)
    except Exception:
        return False


@dataclass
class L:
    """One layer, flattened. `z` grows bottom -> top over the whole file."""

    z: int
    layer: Any
    name: str
    kind: str
    is_group: bool
    visible: bool          # effective: layer and every parent group
    opacity: int           # effective: product of own and parent opacities, 0..255
    blend: str
    bbox: tuple[int, int, int, int]
    clipping: bool
    fx: bool               # own enabled effects
    fx_inherited: bool     # own or a visible ancestor group has enabled effects
    parents: list[str] = field(default_factory=list)
    clip_base: "L | None" = None

    @property
    def path(self) -> str:
        return "/".join(self.parents + [self.name])


class Doc:
    def __init__(self, psd, where: str, sha256: str | None = None, depth: int = 0):
        self.psd = psd
        self.where = where
        self.sha256 = sha256
        self.depth = depth
        self.width, self.height = psd.width, psd.height
        self.layers: list[L] = []
        self.memo: dict[Any, Any] = {}
        self._alpha: dict[int, np.ndarray | None] = {}
        self._embedded: list[tuple[L, "Doc"]] | None = None
        self._so_image: dict[int, Any] = {}
        self._walk(psd, [], True, 255, False)
        by_layer = {id(x.layer): x for x in self.layers}
        for x in self.layers:
            if x.clipping:
                base = None
                parent = x.layer.parent
                sibs = list(parent) if parent is not None else []
                try:
                    k = next(i for i, s in enumerate(sibs) if s is x.layer)
                except StopIteration:
                    k = -1
                for j in range(k - 1, -1, -1):
                    if not sibs[j].clipping:
                        base = by_layer.get(id(sibs[j]))
                        break
                x.clip_base = base

    @property
    def canvas(self) -> tuple[int, int, int, int]:
        return (0, 0, self.width, self.height)

    def _walk(self, group, parents, vis, opa, fx_up):
        for layer in group:
            visible = vis and bool(layer.visible)
            opacity = int(round(opa * layer.opacity / 255))
            fx = _fx_on(layer)
            x = L(
                z=len(self.layers), layer=layer, name=layer.name, kind=layer.kind,
                is_group=layer.is_group(), visible=visible, opacity=opacity,
                blend=blend_name(layer), bbox=tuple(int(v) for v in layer.bbox),
                clipping=bool(getattr(layer, "clipping", False)), fx=fx,
                fx_inherited=fx or fx_up, parents=list(parents),
            )
            self.layers.append(x)
            if x.is_group:
                self._walk(layer, parents + [layer.name], visible, opacity, fx_up or (fx and visible))

    # ---- selections -------------------------------------------------------
    def leaves(self) -> list[L]:
        return [x for x in self.layers if not x.is_group]

    def groups(self) -> list[L]:
        return [x for x in self.layers if x.is_group]

    # ---- pixels -------------------------------------------------------------
    def alpha(self, x: L) -> np.ndarray | None:
        """Alpha (uint8, bbox-sized) of a leaf layer as stored/rendered."""
        if x.z not in self._alpha:
            a = None
            try:
                im = x.layer.composite() if x.kind == "shape" else x.layer.topil()
                if im is not None:
                    im = im.convert("RGBA")
                    a = np.asarray(im)[:, :, 3]
                    bw, bh = x.bbox[2] - x.bbox[0], x.bbox[3] - x.bbox[1]
                    if a.shape != (bh, bw):
                        a = None
            except Exception:
                a = None
            self._alpha[x.z] = a
        return self._alpha[x.z]

    def mask_in(self, x: L, box, thr: int) -> np.ndarray:
        """Boolean mask (alpha >= thr) of layer x inside `box` (canvas coords).

        Unknown pixels (render failed) count as the full layer bbox.
        """
        m = np.zeros((box[3] - box[1], box[2] - box[0]), bool)
        ib = inter(box, x.bbox)
        if area(ib) <= 0:
            return m
        a = self.alpha(x)
        dst = (slice(ib[1] - box[1], ib[3] - box[1]), slice(ib[0] - box[0], ib[2] - box[0]))
        if a is None:
            m[dst] = True
        else:
            m[dst] = a[ib[1] - x.bbox[1]: ib[3] - x.bbox[1], ib[0] - x.bbox[0]: ib[2] - x.bbox[0]] >= thr
        return m

    # ---- smart objects ------------------------------------------------------
    @staticmethod
    def so_data(x: L) -> bytes | None:
        try:
            return x.layer.smart_object.data
        except Exception:
            return None

    def so_is_psd(self, x: L) -> bool:
        d = self.so_data(x)
        return bool(d) and d[:4] == b"8BPS"

    def so_image(self, x: L):
        """Source raster of a non-PSD smart object as RGBA PIL image, or None."""
        if x.z not in self._so_image:
            im = None
            d = self.so_data(x)
            if d and d[:4] != b"8BPS":
                try:
                    from PIL import Image

                    im = Image.open(io.BytesIO(d)).convert("RGBA")
                except Exception:
                    im = None
            self._so_image[x.z] = im
        return self._so_image[x.z]

    def embedded(self) -> list[tuple[L, "Doc"]]:
        """Embedded PSD/PSB smart objects of this document, parsed (one level)."""
        if self._embedded is None:
            from psd_tools import PSDImage

            out = []
            if self.depth < 2:
                for x in self.leaves():
                    if x.kind == "smartobject" and self.so_is_psd(x):
                        try:
                            inner = PSDImage.open(io.BytesIO(self.so_data(x)))
                            out.append((x, Doc(inner, f"{self.where}>>{x.name}", depth=self.depth + 1)))
                        except Exception:
                            pass
            self._embedded = out
        return self._embedded


def compile_re(pattern: str | None):
    return re.compile(pattern, re.I) if pattern else None
