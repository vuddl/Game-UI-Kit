"""Sprite quality fixes of the review of 05/12 (rebuild/reviews/2026-12-05-slices-1-6-review.md):
A3 9-slice round trip, A4 key spill, B6 near duplicates, B7 placement size, B8 names on a
sheet, B9 sheet capacity, docs note 2 (one reference board), B14 synthetic previews, small
items (None master, substitute font). Real samples are regression cases SPR-061..066."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from gui import gates
from gui.sprite import nineslice as NS
from gui.sprite import normalize as N
from gui.sprite import slice as SL

FIX = Path(__file__).resolve().parent / "regression" / "fixtures" / "sprite"


def pill(w: int = 600, h: int = 120) -> np.ndarray:
    """A pill button: round ends whose arcs change slowly (what the old band cut into)."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 2, fill=(240, 228, 205, 255), outline=(60, 40, 30, 255), width=6)
    d.rounded_rectangle([14, 14, w - 15, h // 2], radius=h // 4, fill=(250, 245, 230, 255))
    return np.asarray(im).copy()


# ------------------------------------------------------------------ A3
def test_compact_keeps_the_round_ends_and_its_round_trip_passes(tmp_path):
    master = pill()
    canvas, border, info = N.compact(master, "x", [300, 60], [200, 60])
    assert canvas is not None and border["left"] >= 26 and border["right"] >= 26     # the arc (radius 30 at scale) kept
    assert info["roundtrip"]["worst_run"] <= 6
    f, m = tmp_path / "pill.png", tmp_path / "master.png"
    Image.fromarray(canvas, "RGBA").save(f)
    Image.fromarray(master, "RGBA").save(m)
    gate = gates.get("sprite.nineslice_roundtrip")
    facts = {"border": border, "scale": info["scale_exact"], "sizes": [[200, 60], [300, 60]], "content": info["content"]}
    assert gate({"kind": "pair", "path": [f, m]}, facts).ok
    # the old rule: the band runs into the arcs, the ends are cut flat
    src = N.scaled_source(master, info["scale_exact"])
    bad, before, after = N._collapse(src, 1, (6, src.shape[1] - 8), 4, 0)
    Image.fromarray(N.pad4(bad)[0], "RGBA").save(f)
    bad_border = {"left": before + (N.pad4(bad)[0].shape[1] - bad.shape[1]) // 2, "top": 0, "bottom": 0}
    bad_border["right"] = N.pad4(bad)[0].shape[1] - bad_border["left"] - (bad.shape[1] - before - after)
    r = gate({"kind": "pair", "path": [f, m]}, dict(facts, border=bad_border, content=[bad.shape[1], bad.shape[0]]))
    assert not r.ok and "NINESLICE_ROUNDTRIP_FAILED" in r.codes


def test_a_band_that_does_not_round_trip_is_not_compacted_or_blocks_when_it_must_stretch():
    rng = np.random.default_rng(5)
    grad = np.dstack([np.tile(np.linspace(0, 255, 240), (60, 1)), rng.integers(0, 255, (60, 240)),
                      np.full((60, 240), 90), np.full((60, 240), 255)]).astype(np.uint8)
    canvas, border, info = N.compact(grad, "x", [240, 60])                 # one size: kept whole on x
    assert border is None and "x" in info["skipped_axes"]
    canvas, border, info = N.compact(grad, "x", [240, 60], [120, 60])      # must stretch on x: blocked
    assert canvas is None and info["error"] == "NINESLICE_NO_UNIFORM_BAND"


def test_none_master_does_not_crash():
    assert N.compact(None, "x", [10, 10])[2]["error"] == "EMPTY_SPRITE"
    assert N.fixed(None, [10, 10])[1]["error"] == "EMPTY_SPRITE"


def test_roundtrip_gate_fails_closed_without_master_or_scale(tmp_path):
    f = tmp_path / "s.png"
    Image.fromarray(pill(64, 32), "RGBA").save(f)
    r = gates.get("sprite.nineslice_roundtrip")({"kind": "png", "path": f}, {"border": {"left": 8, "right": 8}})
    assert not r.ok and r.codes == ["NINESLICE_ROUNDTRIP_UNVERIFIED"]
    assert gates.get("sprite.nineslice_roundtrip")({"kind": "png", "path": f}, {}).ok     # not a 9-slice of a kit


def test_b14_one_placement_size_gets_synthetic_previews_and_a_corner_zoom():
    sizes = NS.preview_sizes({"left": 30, "right": 30, "top": 0, "bottom": 0}, [64, 60], "x", [300, 60], [300, 60])
    assert sizes["synthetic"] == ["x"] and sizes["min"][0] < 300 < sizes["max"][0] and sizes["min"][1] == 60
    shots = NS.previews(Image.fromarray(pill(64, 60), "RGBA"), {"left": 30, "right": 30, "top": 0, "bottom": 0},
                        sizes["min"], sizes["max"])
    assert set(shots) == {"min", "max", "corner"} and shots["corner"].width > 64


# ------------------------------------------------------------------ A4
def _on_key(art: np.ndarray, key) -> np.ndarray:
    al = art[..., 3:] / 255.0
    rgb = art[..., :3] * al + np.array(key, float) * (1 - al)
    return np.concatenate([np.round(rgb), np.full(al.shape, 255.0)], axis=2)


def _soft_shadow_button(w: int = 300, h: int = 120) -> np.ndarray:
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([30, 34, w - 30, h - 16], radius=30, fill=(0, 0, 0, 160))
    im.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(8)))
    ImageDraw.Draw(im).rounded_rectangle([24, 20, w - 36, h - 30], radius=30, fill=(30, 200, 170, 255),
                                         outline=(240, 230, 210, 255), width=6)
    return np.asarray(im).astype(float)


def test_soft_shadow_on_the_key_becomes_real_alpha_without_key_colour(tmp_path):
    truth = _soft_shadow_button()
    key = (255, 0, 255)
    got = SL.extract_alpha(_on_key(truth, key))
    assert got["source"] == "key" and got["soft_px"] > 0 and got["key_conflict_share"] == 0
    out = got["rgba"]
    soft = (truth[..., 3] > 8) & (truth[..., 3] < 247)
    assert np.abs(out[..., 3] - truth[..., 3])[soft].mean() < 12              # not binary any more
    f = tmp_path / "new.png"
    Image.fromarray(np.clip(np.round(out), 0, 255).astype(np.uint8), "RGBA").save(f)
    spill = gates.get("sprite.key_spill")
    assert spill({"kind": "png", "path": f}, {"key_color": "#FF00FF"}).ok
    binary = _on_key(truth, key)                                              # the old cut: alpha 0/1 by distance
    binary[..., 3] = np.where(np.abs(binary[..., :3] - key).max(axis=2) > 24, 255, 0)
    Image.fromarray(binary.astype(np.uint8), "RGBA").save(f)
    r = spill({"kind": "png", "path": f}, {"key_color": "#FF00FF"})
    assert not r.ok and r.codes == ["KEY_SPILL"]


def test_real_generated_crop_on_magenta_is_cut_without_spill(tmp_path):
    with Image.open(FIX / "a4" / "gen_magenta_button_sheet_crop.png") as im:
        got = SL.extract_alpha(np.asarray(im.convert("RGBA")).astype(float))
    f = tmp_path / "b.png"
    Image.fromarray(SL.whole(got["rgba"]), "RGBA").save(f)
    key = [int(round(v)) for v in got["key"]]
    assert gates.get("sprite.key_spill")({"kind": "png", "path": f}, {"key_color": key}).ok


def test_art_in_the_key_hue_is_kept_opaque_and_reported_as_a_key_conflict():
    art = np.zeros((200, 200, 4))
    yy, xx = np.mgrid[0:200, 0:200]
    disc = (yy - 100) ** 2 + (xx - 100) ** 2 < 80 ** 2
    art[disc] = (170, 60, 200, 255)                                           # a purple gem on magenta
    got = SL.extract_alpha(_on_key(art, (255, 0, 255)))
    assert got["key_conflict_share"] > 0.01
    assert (got["rgba"][..., 3][disc] > 250).mean() > 0.95                    # not eaten into transparency


def test_key_colour_is_far_in_hue_from_the_art():
    from gui.export import masters as M

    mint = Image.new("RGB", (40, 40), (30, 210, 170))
    assert M._key_color([mint]) != "#00FF00"
    purple = Image.new("RGB", (40, 40), (170, 60, 200))
    assert M._key_color([purple]) not in ("#FF00FF", "#0000FF")
    assert M._key_color([mint], {"#FF00FF"}) not in ("#FF00FF", "#00FF00")


# ------------------------------------------------------------------ B6
def _flat(tmp_path, name, color, size=(120, 60), radius=20):
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=color)
    p = tmp_path / f"{name}.png"
    im.save(p)
    return p


def test_flat_shapes_other_colour_are_recolor_candidates_not_duplicates(tmp_path):
    g = gates.get("sprite.near_duplicate_masters")
    red, yellow = _flat(tmp_path, "btn_red", (220, 40, 40, 255)), _flat(tmp_path, "btn_yellow", (240, 200, 40, 255))
    r = g({"kind": "png_set", "path": [red, yellow]}, {"screens": ["pause"]})
    assert r.ok and len(r.details["recolor_candidates"]) == 1
    same = _flat(tmp_path, "btn_red_copy", (222, 42, 40, 255))
    r = g({"kind": "png_set", "path": [red, same]}, {"screens": ["pause"]})
    assert not r.ok and r.codes == ["NEAR_DUPLICATE_NO_MASTER"]
    wide = _flat(tmp_path, "bar_red", (220, 40, 40, 255), size=(240, 60))     # other proportions: not the same
    assert g({"kind": "png_set", "path": [red, wide]}, {"screens": ["pause"]}).ok


def test_per_screen_name_rule_still_runs(tmp_path):
    a = _flat(tmp_path, "icon_sound", (220, 40, 40, 255))
    b = _flat(tmp_path, "icon_sound_settings", (40, 40, 220, 255), size=(60, 60))
    r = gates.get("sprite.near_duplicate_masters")({"kind": "png_set", "path": [a, b]}, {"screens": ["settings"]})
    assert r.codes == ["PER_SCREEN_COPY"]


# ------------------------------------------------------------------ B7
def test_placement_tolerance_and_aspect_mismatch(tmp_path):
    g = gates.get("sprite.optimal_size")
    p = tmp_path / "icon.png"
    Image.new("RGBA", (100, 100), (200, 50, 50, 255)).save(p)
    assert g({"kind": "png", "path": p}, {"max_placement": [102, 102], "stretchable_axes": ""}).ok   # 2 px: resampling
    r = g({"kind": "png", "path": p}, {"max_placement": [116, 100], "stretchable_axes": ""})
    assert "ASPECT_MISMATCH" in r.codes
    r = g({"kind": "png", "path": p}, {"max_placement": [150, 150], "stretchable_axes": ""})
    assert r.codes == ["UPSCALED_IN_PLACEMENT"]


# ------------------------------------------------------------------ B8
def _box(x0, y0, w, h, i):
    return {"index": i, "area": w * h, "x0": x0, "y0": y0, "x1": x0 + w - 1, "y1": y0 + h - 1}


def test_reading_order_reads_a_column_next_to_a_tall_element_top_to_bottom():
    tall, top, bottom = _box(10, 10, 100, 300, 1), _box(150, 20, 80, 80, 2), _box(152, 200, 80, 80, 3)
    assert [b["index"] for b in SL.reading_order([bottom, top, tall])] == [1, 2, 3]


def test_regions_that_do_not_fit_the_requested_shapes_need_names():
    boxes = [_box(0, 0, 300, 60, 1), _box(400, 0, 60, 60, 2)]                  # a wide bar, then a square icon
    assert SL.match_cells(boxes, [(320, 64), (64, 64)], 0.4)["ok"]
    m = SL.match_cells(boxes, [(64, 64), (320, 64)], 0.4)                      # asked: icon first, bar second
    assert not m["ok"] and m["best"] == [1, 0]


# ------------------------------------------------------------------ B9 / docs note 2
def test_sheet_capacity():
    from gui.gates.data_export import _sheet_over_capacity

    comps = {f"p{i}": {"placements": [{"box": [0, 0, 900, 700]}]} for i in range(3)}
    over = _sheet_over_capacity(list(comps), 1, comps, {})
    assert over and over["need_images"] == 3
    assert _sheet_over_capacity(list(comps), 3, comps, {}) is None


def test_reference_board_is_one_image():
    from gui.export import masters as M

    crops = [Image.new("RGB", (120, 40), (200, 0, 0)), Image.new("RGB", (50, 50), (0, 200, 0)),
             Image.new("RGB", (300, 80), (0, 0, 200))]
    import io

    with Image.open(io.BytesIO(M._reference_board(crops, ["a", "b", "c"]))) as im:
        assert im.width >= 2 * 128 and im.height >= 2 * 128


# ------------------------------------------------------------------ small items
def test_text_without_a_kit_font_uses_a_substitute_and_says_so():
    from gui.layout import text as T

    _, info = T.draw((200, 80), "RESUME", [0, 0, 200, 80], {"color": "#FFFFFF"}, None, "button")
    assert info["font_substitute"] is True and info["font_source"] in ("substitute", "builtin")
