"""Static PSD reader shared by the psd.* and delivery.* gates.

Reads a PSD once with psd-tools and exposes a flat, z-ordered list of layers
with the facts the gates need (effective visibility, clipping base, effects,
alpha masks on demand, embedded PSB documents). Never writes the file.

Documents are cached in memory by content sha256 (file_sha) -> Doc, so
cases that share a file (or byte-identical copies, e.g. export/psd and
export/delivery/PSD) are parsed once. The Doc cache is an LRU of
DOC_CACHE_SIZE documents (a parsed PSD with its pixels can take hundreds of
MB). Per-analysis results are memoised on the Doc itself (Doc.memo).

Pixels: a layer's alpha honours its own user layer mask (psd-tools `topil()`
does not apply it). A Smart Object holding an embedded PSD/PSB whose content
is native (no raster covering most of its canvas) is reported by
`so_native()` so callers do not treat it as a pasted raster.
"""

from __future__ import annotations

import hashlib
import io
from collections import OrderedDict
import logging
import os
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


DOC_CACHE_SIZE = max(1, int(os.environ.get("GUIKIT_PSD_DOC_CACHE", "6")))  # env override for batch runs
_SHA_BY_STAT: dict[tuple, str] = {}
_DOC_BY_SHA: "OrderedDict[str, Doc]" = OrderedDict()


SHA_CACHE_MIN_BYTES = 16 << 20   # smaller files are always hashed again


def file_sha(path: Path) -> str:
    """sha256 of a file. Files under SHA_CACHE_MIN_BYTES (images, reports,
    most PSDs) are hashed on every call: a rewrite that keeps size and mtime
    (os.utime) cannot serve a stale hash (review 3, Nhỏ). Larger files are
    cached by (path, size, mtime_ns, ctime_ns, inode); ctime is the inode change
    time on POSIX and cannot be set back by the writer (on Windows it is the
    creation time, which a rewrite in place keeps)."""
    p = Path(path).resolve()
    st = p.stat()
    if st.st_size < SHA_CACHE_MIN_BYTES:
        return sha256_file(p)
    key = (str(p).lower(), st.st_mtime_ns, st.st_size, st.st_ctime_ns, st.st_ino)
    if key not in _SHA_BY_STAT:
        _SHA_BY_STAT[key] = sha256_file(p)
    return _SHA_BY_STAT[key]


def load(path: Path) -> "Doc":
    """Open a PSD/PSB (cached by content hash, see file_sha)."""
    from psd_tools import PSDImage

    sha = file_sha(path)
    doc = _DOC_BY_SHA.get(sha)
    if doc is None:
        doc = Doc(PSDImage.open(str(path)), where=str(path), sha256=sha)
        _DOC_BY_SHA[sha] = doc
        while len(_DOC_BY_SHA) > DOC_CACHE_SIZE:
            _DOC_BY_SHA.popitem(last=False)
    else:
        _DOC_BY_SHA.move_to_end(sha)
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
        """Alpha (uint8, bbox-sized) of a leaf layer as stored/rendered,
        multiplied by its enabled user layer mask."""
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
                    elif x.kind != "shape":
                        a = _apply_user_mask(x, a)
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

    def so_native(self, x: L, raster_canvas_ratio: float = 0.5) -> bool:
        """Embedded PSD/PSB smart object whose content is built natively: no
        visible raster (pixel layer or raster smart object) inside covers
        >= raster_canvas_ratio of the embedded canvas."""
        if x.kind != "smartobject" or not self.so_is_psd(x):
            return False
        inner = next((d for l, d in self.embedded() if l.z == x.z), None)
        if inner is None:
            return False
        ca = inner.width * inner.height or 1
        for y in inner.leaves():
            if y.kind in RASTER_KINDS and y.visible and y.opacity > 0 and not inner.so_native(y):
                if area(inter(y.bbox, inner.canvas)) >= raster_canvas_ratio * ca:
                    return False
        return True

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


def _apply_user_mask(x: L, a: np.ndarray) -> np.ndarray:
    """Multiply a bbox-sized alpha by the layer's enabled user (pixel) mask."""
    try:
        m = x.layer.mask
    except Exception:
        return a
    if m is None or getattr(m, "disabled", False):
        return a
    try:
        mim = m.topil()
    except Exception:
        mim = None
    bg = int(getattr(m, "background_color", 0) or 0)
    full = np.full(a.shape, bg, np.uint8)
    if mim is not None:
        mb = tuple(int(v) for v in m.bbox)
        arr = np.asarray(mim.convert("L"))
        ib = inter(mb, x.bbox)
        if area(ib) > 0 and arr.shape == (mb[3] - mb[1], mb[2] - mb[0]):
            full[ib[1] - x.bbox[1]: ib[3] - x.bbox[1], ib[0] - x.bbox[0]: ib[2] - x.bbox[0]] =                 arr[ib[1] - mb[1]: ib[3] - mb[1], ib[0] - mb[0]: ib[2] - mb[0]]
    return (a.astype(np.uint16) * full // 255).astype(np.uint8)


def compile_re(pattern: str | None):
    return re.compile(pattern, re.I) if pattern else None
