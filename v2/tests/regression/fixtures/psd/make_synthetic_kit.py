"""Build fixtures/psd/synthetic_kit (SYNTHETIC) from a real, passing PSD.

Not a Photoshop run. It stands in for the Photoshop QA step so the delivery
gates have a kit they can re-measure end to end:
  render       = psd-tools composite of the PSD (the composite Photoshop saved in it)
  target/demo  = the same render (fidelity is then 1.0 by construction)
  fill trial   = render with the pixels of one shape layer recoloured (channel rotation)
  text trial   = render with one type layer's box repainted and new text drawn
Numbers in export/psd_report.json are measured here with the gates' own
functions. Variants used by the fail cases are written to synthetic_kit_variants/.

Run: .venv\\Scripts\\python.exe tests/regression/fixtures/psd/make_synthetic_kit.py <guns__v2.psd>
"""

from __future__ import annotations

import copy
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "game-ui-kit" / "scripts"))

from gui.gates import _psd_delivery as P  # noqa: E402
from gui.gates import _psd_doc as D  # noqa: E402
from gui.gates import _psd_evidence as E  # noqa: E402

KIT = HERE / "synthetic_kit"
VAR = HERE / "synthetic_kit_variants"
LAYOUT = "guns__v2"
QA = f"export/qa/{LAYOUT}"
FILL_LAYER = "card_face"        # first shape of that name (z-order)
TEXT_LAYER = "title_GUNS"
NEW_TEXT = "ARMORY"
SOURCE = ("synthetic: không phải lần chạy Photoshop. render = psd-tools composite của PSD thật "
          "(AS98 guns__v2.psd), demo = chính render, ảnh after dựng bằng PIL "
          "(đổi màu một shape / vẽ chữ mới vào ô type layer). Sinh bằng make_synthetic_kit.py.")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(arr: np.ndarray, rel: str) -> dict:
    p = KIT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(arr.astype(np.uint8), "RGB").save(p, optimize=True)
    return {"path": rel, "sha256": sha(p)}


def write(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main(psd_path: str) -> None:
    doc = D.load(Path(psd_path))
    render = np.asarray(doc.psd.composite().convert("RGB")).copy()
    r_ref = save(render, f"{QA}/render.png")

    # fill trial: recolour the pixels of one shape (alpha >= 128)
    fill = next(x for x in doc.layers if x.name == FILL_LAYER and x.kind == "shape")
    fb = D.inter(fill.bbox, doc.canvas)
    m = doc.mask_in(fill, fb, 128)
    after = render.copy()
    reg = after[fb[1]:fb[3], fb[0]:fb[2]]
    reg[m] = reg[m][:, [2, 0, 1]]
    a_fill = save(after, f"{QA}/after_fill_{FILL_LAYER}.png")

    # text trial: repaint the type layer's box with its border colour and draw new text
    tl = next(x for x in doc.layers if x.name == TEXT_LAYER and x.kind == "type")
    x0, y0, x1, y1 = tl.bbox
    tb = [x0 - 4, y0 - 4, x1 + 40, y1 + 4]
    after_t = Image.fromarray(render.copy())
    border = np.concatenate([render[tb[1], tb[0]:tb[2]], render[tb[3] - 1, tb[0]:tb[2]]])
    bg = tuple(int(v) for v in np.median(border, axis=0))
    dr = ImageDraw.Draw(after_t)
    dr.rectangle([tb[0], tb[1], tb[2] - 1, tb[3] - 1], fill=bg)
    font = ImageFont.truetype("arialbd.ttf", 32)
    dr.text((x0, y0 + 2), NEW_TEXT, font=font, fill=(255, 255, 255))
    a_text = save(np.asarray(after_t), f"{QA}/after_text_{TEXT_LAYER}.png")

    # measure with the gates' own functions
    boxes = E.component_boxes(doc)
    scores = E.measure_components(render, render, boxes)
    de_fill = round(P._lab_delta(render[fb[1]:fb[3], fb[0]:fb[2]].astype(float),
                                 after[fb[1]:fb[3], fb[0]:fb[2]].astype(float)), 2)
    at = np.asarray(after_t)
    de_text = round(P._lab_delta(render[tb[1]:tb[3], tb[0]:tb[2]].astype(float),
                                 at[tb[1]:tb[3], tb[0]:tb[2]].astype(float)), 2)
    ocr = " ".join(P._ocr(at[tb[1]:tb[3], tb[0]:tb[2]], 0.6))

    entry = {
        "psd": f"export/delivery/PSD/{LAYOUT}.psd",
        "psd_sha256": doc.sha256,
        "fidelity": {
            "metric": "ssim_rgb per top-level group bbox",
            "render": r_ref,
            "target": dict(r_ref),
            "components": {k: {"ssim": round(v, 4)} for k, v in scores.items()},
        },
        "editability": {"trials": [
            {"component": FILL_LAYER, "property": "fill_color", "bbox": list(fb),
             "before": dict(r_ref), "after": a_fill, "region_delta_e_mean": de_fill},
            {"component": TEXT_LAYER, "property": "text", "bbox": tb,
             "before": dict(r_ref), "after": a_text, "expected_text": NEW_TEXT, "ocr_after": ocr,
             "region_delta_e_mean": de_text},
        ]},
    }
    report = {"_source": {"synthetic": True, "origin": SOURCE}, LAYOUT: entry}
    write(KIT / "export" / "psd_report.json", report)
    write(KIT / "briefs" / "export.json", {
        "_source": {"synthetic": True, "origin": SOURCE},
        "form": "export", "formats": ["screen_psd"], "layouts": [LAYOUT], "background": "redraw"})
    write(HERE / "synthetic_kit_delivery_report.json", {
        "_source": {"synthetic": True, "origin": SOURCE},
        "version": 1, "formats": ["screen_psd"], "layouts": [LAYOUT],
        "files": [f"export/delivery/PSD/{LAYOUT}.psd"], "quality_status": "pass",
        "background_redraw_complete": True, "warnings": []})

    # variants for the fail cases (each changes one thing)
    def variant(name: str, why: str, fn) -> None:
        r = copy.deepcopy(report)
        fn(r[LAYOUT])
        r["_source"] = {"synthetic": True, "origin": SOURCE, "variant": why}
        write(VAR / f"{name}.json", r)

    first = next(iter(scores))
    variant("fidelity_number_edited", f"components.{first}.ssim sửa từ số đo thành 0.9",
            lambda e: e["fidelity"]["components"][first].__setitem__("ssim", 0.9))
    variant("fidelity_unknown_component", "thêm component 'anything' không có trong PSD",
            lambda e: e["fidelity"]["components"].__setitem__("anything", {"ssim": 0.99}))
    variant("fidelity_without_images", "bỏ render/target, chỉ còn số tự ghi",
            lambda e: [e["fidelity"].pop("render"), e["fidelity"].pop("target")])
    variant("trial_delta_e_edited", "trial fill: region_delta_e_mean sửa thành 42",
            lambda e: e["editability"]["trials"][0].__setitem__("region_delta_e_mean", 42.0))
    variant("trial_ocr_edited", "trial text: ocr_after khai 'SHOP', expected_text 'SHOP' (ảnh vẫn là ARMORY)",
            lambda e: e["editability"]["trials"][1].update(expected_text="SHOP", ocr_after="SHOP"))
    variant("trial_image_deleted", "trial fill: ảnh after trỏ tới file đã xóa",
            lambda e: e["editability"]["trials"][0]["after"].__setitem__("path", f"{QA}/deleted_after.png"))
    variant("trial_unknown_component", "trial fill: component 'x' không có trong PSD",
            lambda e: e["editability"]["trials"][0].__setitem__("component", "x"))
    variant("psd_sha_missing", "bỏ psd_sha256", lambda e: e.pop("psd_sha256"))
    variant("psd_sha_stale", "psd_sha256 của file khác",
            lambda e: e.__setitem__("psd_sha256", "0" * 64))
    print(json.dumps({"components": len(scores), "de_fill": de_fill, "de_text": de_text, "ocr": ocr}))


if __name__ == "__main__":
    main(sys.argv[1])
