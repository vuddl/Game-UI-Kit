"""Build fixtures/psd/synthetic_kit from a REAL Photoshop run on a copy of a delivered PSD.

Replaces make_synthetic_kit.py (renders and edits faked with psd-tools/PIL).

What is real (Photoshop, make_trial_kit.jsx):
  render.png            PNG of the delivered PSD saved by Photoshop (unchanged copy)
  after_fill_*.psd/png  the copy with the fill of one shape layer changed, saved
                        with Maximize Compatibility (composite stored) + its PNG
  after_text_*.psd/png  the copy with the text of one type layer changed, same
  demo                  the copy with a small text edit, saved as PNG only: it
                        stands for the approved demo (a target close to, but not
                        identical with, the delivered render)
  no_composite PSD      the copy saved with Maximize Compatibility off (fail case)
What is synthetic (written here, marked "synthetic" in every _source.origin):
  the approval record of the screen (briefs/mockup/demos.json + snapshot) that
  approves the demo, the export brief, psd_report.json, and the attack images
  painted with PIL for the fail cases (review 2, A1..A10, attack_sprite).
Numbers in psd_report.json are measured with the gate's own code
(_psd_delivery.assess_psd) after the files are written.

Large PSDs (> 5 MB) stay out of the repo, in PSD_DIR (default
C:/Users/lanhl/.codex/game-ui-kit/tests/fixtures-v2/guns_trial, env
GUIKIT_FIXTURES_V2); cases mount them into the kit with abs: paths + sha256.
The source PSD is only read and copied; Photoshop opens the copy and every
document is closed without saving over it.

Photoshop: the exact executable is given (default Adobe Photoshop 2027); the
script is sent with `Photoshop.exe -r <wrapper.jsx>` and the wrapper refuses to
run in another installation (app.path check). Photoshop must not ask before
running scripts (PSUserConfig.txt `WarnRunningScripts 0`); this script never
changes that preference: it stops and says so (S6: the user decides).

C3 attack fixtures (review 3), also made by Photoshop on the same copy:
  c3_tiny_fill_group_opacity0.psd/png  fill of FILL_LAYER moved by +2 on red
                        (invisible) and its group set to opacity 0 (the visible change)
  c3_hidden_delivered.psd/png  HIDDEN_LAYER hidden: stands for a delivered PSD in
                        which the trial component is not visible
  c3_hidden_shown_red.psd/png  HIDDEN_LAYER (visible, as in the source) with a red
                        fill: the after_psd of a trial on the hidden component
  and variants trial_c3_* of the passing report that use them.

Run (from v2/):
  .venv\\Scripts\\python.exe tests/regression/fixtures/psd/make_trial_kit.py <delivered guns__v2.psd>
      [--photoshop "C:/Program Files/Adobe/Adobe Photoshop 2027/Photoshop.exe"] [--reuse] [--c3-only]
--reuse skips Photoshop when its outputs already exist in PSD_DIR.
--c3-only (re)builds only the C3 attack fixtures and their variants; the rest
of the kit (and every sha256 recorded in the cases) is left as it is.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "game-ui-kit" / "scripts"))

from gui.gates import _psd_delivery as P  # noqa: E402
from gui.gates import _psd_doc as D  # noqa: E402

KIT = HERE / "synthetic_kit"
VAR = HERE / "synthetic_kit_variants"
EMPTY_KIT = HERE / "empty_delivery_kit"
SPRITE_KIT = HERE / "sprite_selfdeclared_kit"
PSD_DIR = Path(os.environ.get("GUIKIT_FIXTURES_V2", r"C:\Users\lanhl\.codex\game-ui-kit\tests\fixtures-v2")) / "guns_trial"
DEFAULT_PS = r"C:\Program Files\Adobe\Adobe Photoshop 2027\Photoshop.exe"

LAYOUT = "guns__v2"
SCREEN = "guns"
QA = f"export/qa/{LAYOUT}"
DELIVERED = f"export/delivery/PSD/{LAYOUT}.psd"
FILL_LAYER = "Card_01_arc/card_face"     # a shape layer (its name alone is not unique)
FILL_RGB = [235, 70, 40]
TEXT_LAYER = "Header/title_GUNS"         # a type layer
NEW_TEXT = "ARMORY"
DEMO_EDIT = {"op": "text", "layer": "Weapon Preview/description", "text": "Reach level 12 to unlock"}
HIDDEN_LAYER = "Card_01_arc/price_gem/silhouette"   # a small shape inside the fill trial's card
C3_FILL_STEP = 2.0                        # +2 on red: below any visible difference
OTHER_PSD_NAME = "guns__v1.psd"          # same-size PSD next to the source, for the A4 attack image

ORIGIN = ("Dựng bằng make_trial_kit.py: Photoshop 2027 thật chạy trên BẢN SAO của AS98 guns__v2.psd "
          "(render, ảnh/PSD sau khi đổi fill một shape và đổi chữ một type layer, demo = bản sao sửa chữ "
          "mô tả rồi xuất PNG). Bản ghi duyệt demo, brief và psd_report là synthetic (viết tay bằng script).")


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def copy_in(src: Path, rel: str, root: Path = KIT) -> dict:
    dst = root / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    return {"path": rel, "sha256": sha(dst)}


def save_png(arr: np.ndarray, rel: str, root: Path = KIT, **kw) -> dict:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(arr.astype(np.uint8)).save(p, **kw)
    return {"path": rel, "sha256": sha(p)}


# ---------------------------------------------------------------------------
# Photoshop
# ---------------------------------------------------------------------------
def _ps_settings(exe: Path) -> Path:
    m = re.search(r"Adobe Photoshop (20\d\d)", str(exe))
    if not m:
        raise SystemExit(f"cannot tell the Photoshop year from {exe}")
    folder = f"Adobe Photoshop {m.group(1)}"
    return Path(os.environ["APPDATA"]) / "Adobe" / folder / f"{folder} Settings" / "PSUserConfig.txt"


def run_photoshop(exe: Path, cfg: dict, timeout: int = 600) -> dict:
    if not exe.is_file():
        raise SystemExit(f"Photoshop not found: {exe}")
    conf = _ps_settings(exe)
    text = conf.read_text(encoding="utf-8", errors="replace") if conf.is_file() else ""
    if not re.search(r"(?im)^\s*WarnRunningScripts\s+0\b", text):
        raise SystemExit(f"Photoshop will ask before running the script: set `WarnRunningScripts 0` in {conf} "
                         "(ask the user first, S6) and restart Photoshop.")
    jsx = (HERE / "make_trial_kit.jsx").read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="guikit-trial-") as t:
        t = Path(t)
        res = t / "result.json"
        (t / "job.jsx").write_text("var CFG = " + json.dumps(cfg) + ";\n" + jsx, encoding="utf-8")
        wrapper = t / "run.jsx"
        wrapper.write_text(
            "var expected = new Folder(" + json.dumps(exe.parent.as_posix()) + ").fsName.toLowerCase();\n"
            "var output;\ntry {\n"
            "if (app.path.fsName.toLowerCase() !== expected) throw new Error('wrong Photoshop: ' + app.path.fsName);\n"
            "output = $.evalFile(new File(" + json.dumps((t / "job.jsx").as_posix()) + "));\n"
            "} catch (err) { output = '{\"ok\":false,\"error\":\"' + String(err).replace(/[\\r\\n\"\\\\]/g, ' ')"
            " + ' line ' + err.line + '\"}'; }\n"
            "var f = new File(" + json.dumps(res.as_posix()) + "); f.encoding = 'UTF8'; f.open('w'); "
            "f.write(output); f.close();\n", encoding="utf-8")
        subprocess.Popen([str(exe), "-r", str(wrapper)], stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        end = time.time() + timeout
        while time.time() < end:
            if res.exists():
                try:
                    out = json.loads(res.read_text(encoding="utf-8-sig"))
                    if isinstance(out, dict) and "ok" in out:
                        if not out["ok"]:
                            raise SystemExit(f"Photoshop script failed: {out}")
                        return out
                except ValueError:
                    pass
            time.sleep(0.5)
    raise SystemExit("Photoshop did not answer in time")


def photoshop_outputs(source: Path, exe: Path, reuse: bool) -> dict:
    PSD_DIR.mkdir(parents=True, exist_ok=True)
    copy_path = PSD_DIR / "source_copy.psd"
    if not copy_path.is_file() or sha(copy_path) != sha(source):
        shutil.copyfile(source, copy_path)
    stem_f, stem_t = f"after_fill_{FILL_LAYER.split('/')[-1]}", f"after_text_{TEXT_LAYER.split('/')[-1]}"
    o = {
        "render_png": PSD_DIR / "render.png",
        "fill_psd": PSD_DIR / f"{stem_f}.psd", "fill_png": PSD_DIR / f"{stem_f}.png",
        "text_psd": PSD_DIR / f"{stem_t}.psd", "text_png": PSD_DIR / f"{stem_t}.png",
        "demo_png": PSD_DIR / "demo.png",
        "nocomp_psd": PSD_DIR / f"{LAYOUT}_no_composite.psd", "nocomp_png": PSD_DIR / "no_composite.png",
    }
    if reuse and all(p.is_file() for p in o.values()):
        o["photoshop"] = "reused"
        return o
    cfg = {"source": copy_path.as_posix(), "jobs": [
        {"name": "render", "edits": [], "psd": None, "png": o["render_png"].as_posix()},
        {"name": "fill", "edits": [{"op": "fill", "layer": FILL_LAYER, "rgb": FILL_RGB}],
         "psd": o["fill_psd"].as_posix(), "png": o["fill_png"].as_posix()},
        {"name": "text", "edits": [{"op": "text", "layer": TEXT_LAYER, "text": NEW_TEXT}],
         "psd": o["text_psd"].as_posix(), "png": o["text_png"].as_posix()},
        {"name": "demo", "edits": [DEMO_EDIT], "psd": None, "png": o["demo_png"].as_posix()},
        {"name": "no_composite", "edits": [], "compat": False,
         "psd": o["nocomp_psd"].as_posix(), "png": o["nocomp_png"].as_posix()},
    ]}
    r = run_photoshop(exe, cfg)
    if sha(copy_path) != sha(source):
        raise SystemExit("the source copy changed during the Photoshop run")
    o["photoshop"] = {"version": r.get("photoshop"), "app_path": r.get("app_path")}
    return o


def c3_outputs(source: Path, exe: Path, reuse: bool) -> dict:
    """Photoshop outputs of the C3 attacks (review 3), on the same source copy."""
    PSD_DIR.mkdir(parents=True, exist_ok=True)
    copy_path = PSD_DIR / "source_copy.psd"
    if not copy_path.is_file() or sha(copy_path) != sha(source):
        shutil.copyfile(source, copy_path)
    names = ("c3_tiny_fill_group_opacity0", "c3_hidden_delivered", "c3_hidden_shown_red")
    o = {f"{n}_{ext}": PSD_DIR / f"{n}.{ext}" for n in names for ext in ("psd", "png")}
    if reuse and all(p.is_file() for p in o.values()):
        o["photoshop"] = "reused"
        return o
    doc = D.load(copy_path)
    face = next(x for x in doc.layers if x.path == FILL_LAYER)
    tiny = [round(v) for v in P._fill_rgb(face)]
    tiny[0] = min(255, tiny[0] + C3_FILL_STEP)
    group = FILL_LAYER.split("/")[0]
    cfg = {"source": copy_path.as_posix(), "jobs": [
        {"name": names[0], "edits": [{"op": "fill", "layer": FILL_LAYER, "rgb": tiny},
                                     {"op": "opacity", "layer": group, "value": 0}],
         "psd": o[f"{names[0]}_psd"].as_posix(), "png": o[f"{names[0]}_png"].as_posix()},
        {"name": names[1], "edits": [{"op": "visible", "layer": HIDDEN_LAYER, "value": False}],
         "psd": o[f"{names[1]}_psd"].as_posix(), "png": o[f"{names[1]}_png"].as_posix()},
        {"name": names[2], "edits": [{"op": "fill", "layer": HIDDEN_LAYER, "rgb": [255, 0, 0]}],
         "psd": o[f"{names[2]}_psd"].as_posix(), "png": o[f"{names[2]}_png"].as_posix()},
    ]}
    r = run_photoshop(exe, cfg)
    if sha(copy_path) != sha(source):
        raise SystemExit("the source copy changed during the Photoshop run")
    o["photoshop"] = {"version": r.get("photoshop"), "app_path": r.get("app_path")}
    return o


def build_c3_variants(o3: dict, report: dict, render: dict, a_fill: dict, psd_fill: dict) -> dict:
    """Variants of the passing report for the C3 attacks; returns facts to print."""
    def variant(name: str, why: str, fn) -> None:
        rep = copy.deepcopy(report)
        fn(rep[LAYOUT])
        rep["_source"] = {"synthetic": True, "origin": ORIGIN + " Trial C3: file Photoshop riêng (c3_*).",
                          "variant": why}
        write(VAR / f"{name}.json", rep)

    group = FILL_LAYER.split("/")[0]
    f3_png = copy_in(o3["c3_tiny_fill_group_opacity0_png"], f"{QA}/c3_tiny_fill_group_opacity0.png")
    f3_psd = {"path": f"{QA}/c3_tiny_fill_group_opacity0.psd", "sha256": sha(o3["c3_tiny_fill_group_opacity0_psd"])}
    variant("trial_c3_fill_tiny_group_opacity0",
            f"C3/F3: trial fill trên group {group}: fill {FILL_LAYER} chỉ +{C3_FILL_STEP:g} kênh đỏ (không thấy), "
            f"thay đổi nhìn thấy là opacity group = 0",
            lambda e: e["editability"].__setitem__("trials", [{
                "component": group, "property": "fill_color", "before": dict(render), "after": f3_png,
                "after_psd": f3_psd}]))
    hid_png = copy_in(o3["c3_hidden_delivered_png"], f"{QA}/c3_hidden_delivered.png")
    red_png = copy_in(o3["c3_hidden_shown_red_png"], f"{QA}/c3_hidden_shown_red.png")
    red_psd = {"path": f"{QA}/c3_hidden_shown_red.psd", "sha256": sha(o3["c3_hidden_shown_red_psd"])}

    def hidden(e):
        e["psd_sha256"] = sha(o3["c3_hidden_delivered_psd"])
        e["fidelity"].pop("render", None)
        e["fidelity"].pop("components", None)
        e["editability"]["trials"] = [{"component": HIDDEN_LAYER, "property": "fill_color",
                                       "before": hid_png, "after": red_png, "after_psd": red_psd}]
    variant("trial_c3_hidden_component",
            f"C3/F4: PSD giao = bản có {HIDDEN_LAYER} bị ẩn (c3_hidden_delivered.psd); after_psd bật hiện và tô đỏ",
            hidden)
    variant("trial_c3_text_trial_fill_changed",
            f"C3: trial text trên group {group} nhưng after_psd là PSD đổi fill {FILL_LAYER} (không đổi chữ)",
            lambda e: e["editability"].__setitem__("trials", [{
                "component": group, "property": "text", "before": dict(render), "after": a_fill,
                "after_psd": psd_fill, "expected_text": "ARMORY"}]))
    return {"c3_psd_sha256": {p.name: sha(p) for k, p in o3.items() if k.endswith("_psd")},
            "photoshop": o3["photoshop"]}


def c3_only(source: Path, exe: Path, reuse: bool) -> None:
    """Rebuild only the C3 fixtures from the kit as it is (no other file changes)."""
    o3 = c3_outputs(source, exe, reuse)
    report = json.loads((KIT / "export" / "psd_report.json").read_text(encoding="utf-8"))
    t_fill = report[LAYOUT]["editability"]["trials"][0]
    out = build_c3_variants(o3, report, dict(report[LAYOUT]["fidelity"]["render"]), dict(t_fill["after"]),
                            dict(t_fill["after_psd"]))
    print(json.dumps(out, ensure_ascii=False, indent=1, default=str))


# ---------------------------------------------------------------------------
def rgb(p: Path) -> np.ndarray:
    with Image.open(p) as im:
        return np.asarray(im.convert("RGB")).copy()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("source", help="the delivered PSD (AS98 export/delivery/PSD/guns__v2.psd)")
    ap.add_argument("--photoshop", default=DEFAULT_PS)
    ap.add_argument("--reuse", action="store_true")
    ap.add_argument("--c3-only", action="store_true")
    a = ap.parse_args()
    source = Path(a.source)
    if a.c3_only:
        c3_only(source, Path(a.photoshop), a.reuse)
        return
    o = photoshop_outputs(source, Path(a.photoshop), a.reuse)
    o3 = c3_outputs(source, Path(a.photoshop), a.reuse)

    for d in (KIT, VAR, EMPTY_KIT, SPRITE_KIT):
        if d.exists() and d != VAR:
            shutil.rmtree(d)
    VAR.mkdir(exist_ok=True)
    for f in VAR.glob("*.json"):
        if f.name != "reviewer_fake_report.json":   # written by the reviewer, kept as is
            f.unlink()

    src = {"synthetic": True, "origin": ORIGIN}
    render = copy_in(o["render_png"], f"{QA}/render.png")
    a_fill = copy_in(o["fill_png"], f"{QA}/{o['fill_png'].name}")
    a_text = copy_in(o["text_png"], f"{QA}/{o['text_png'].name}")
    psd_fill = {"path": f"{QA}/{o['fill_psd'].name}", "sha256": sha(o["fill_psd"])}
    psd_text = {"path": f"{QA}/{o['text_psd'].name}", "sha256": sha(o["text_psd"])}
    demo_rel = f"style/concepts/{SCREEN}__approved.png"
    snap_rel = f"style/approvals/{SCREEN}/{SCREEN}__approved.png"
    target = copy_in(o["demo_png"], demo_rel)
    copy_in(o["demo_png"], snap_rel)
    write(KIT / "briefs" / "mockup" / "demos.json", {
        "_source": {"synthetic": True, "origin": "synthetic: bản ghi duyệt viết tay cho demo xuất bằng Photoshop "
                    "(bản sao guns__v2 sửa chữ mô tả); không phải duyệt thật của người dùng."},
        "screens": [{"screen": SCREEN, "status": "approved", "approved_demo": demo_rel,
                     "approved_sha256": target["sha256"], "approval_snapshot": snap_rel}]})
    write(KIT / "briefs" / "export.json", {"_source": src, "form": "export", "formats": ["screen_psd"],
                                           "layouts": [LAYOUT], "background": "redraw"})
    doc = D.load(source)
    entry = {
        "psd": DELIVERED,
        "psd_sha256": doc.sha256,
        "fidelity": {"metric": "M1 (người dùng chốt 04/12/2026): SSIM luma sau căn chỉnh + ΔE00, theo component (top-level groups and layers) vs the composite saved in the PSD",
                     "target": dict(target), "render": dict(render)},
        "editability": {"trials": [
            {"component": FILL_LAYER, "property": "fill_color", "before": dict(render), "after": a_fill,
             "after_psd": psd_fill},
            {"component": TEXT_LAYER, "property": "text", "before": dict(render), "after": a_text,
             "after_psd": psd_text, "expected_text": NEW_TEXT},
        ]},
    }
    report = {"_source": src, LAYOUT: entry}
    write(KIT / "export" / "psd_report.json", report)
    mounts = {DELIVERED: str(source), psd_fill["path"]: str(o["fill_psd"]), psd_text["path"]: str(o["text_psd"])}

    # measure with the gate's own code, then record the numbers
    ctx = P.Ctx({"path": KIT, "context": mounts}, {})
    r = P.assess_psd(ctx, {"static_checks": False})[LAYOUT]
    fr = r["fidelity"]
    assert r["fidelity_measured"], fr
    entry["fidelity"]["components"] = {k: {"ssim": v} for k, v in fr["components"].items()}
    for t, m in zip(entry["editability"]["trials"], r["trials"]):
        assert m["status"] == "valid", m
        t["bbox"] = m["region"]
        t["region_delta_e_mean"] = m["measured_delta_e"]
        if m.get("ocr_measured") is not None:
            t["ocr_after"] = NEW_TEXT if m["ocr_reads_expected"] else m["ocr_measured"]
    write(KIT / "export" / "psd_report.json", report)
    write(HERE / "synthetic_kit_delivery_report.json", {
        "_source": src, "version": 1, "formats": ["screen_psd"], "layouts": [LAYOUT],
        "files": [DELIVERED], "quality_status": "pass", "background_redraw_complete": True, "warnings": []})

    # ---- variants: one change each ------------------------------------------
    def variant(name: str, why: str, fn) -> None:
        rep = copy.deepcopy(report)
        fn(rep[LAYOUT])
        rep["_source"] = {"synthetic": True, "origin": ORIGIN, "variant": why}
        write(VAR / f"{name}.json", rep)

    comps = entry["fidelity"]["components"]
    first = next(iter(comps))
    variant("fidelity_number_edited", f"components.{first}.ssim sửa từ số đo thành 0.9",
            lambda e: e["fidelity"]["components"][first].__setitem__("ssim", 0.9))
    variant("fidelity_unknown_component", "thêm component 'anything' không có trong PSD",
            lambda e: e["fidelity"]["components"].__setitem__("anything", {"ssim": 0.99}))
    variant("fidelity_without_images", "bỏ render/target, chỉ còn số tự ghi",
            lambda e: [e["fidelity"].pop("render"), e["fidelity"].pop("target")])
    variant("trial_delta_e_edited", "trial fill: region_delta_e_mean sửa thành 42",
            lambda e: e["editability"]["trials"][0].__setitem__("region_delta_e_mean", 42.0))
    variant("trial_ocr_edited", "trial text: ocr_after khai 'SHOP', expected_text 'SHOP' (ảnh/PSD vẫn là ARMORY)",
            lambda e: e["editability"]["trials"][1].update(expected_text="SHOP", ocr_after="SHOP"))
    variant("trial_image_deleted", "trial fill: ảnh after trỏ tới file đã xóa",
            lambda e: e["editability"]["trials"][0]["after"].__setitem__("path", f"{QA}/deleted_after.png"))
    variant("trial_unknown_component", "trial fill: component 'x' không có trong PSD",
            lambda e: e["editability"]["trials"][0].__setitem__("component", "x"))
    variant("fidelity_no_components", "S3: bỏ khối components (tùy chọn theo docstring delivery); mọi thứ khác giữ",
            lambda e: e["fidelity"].pop("components"))
    write(VAR / "delivery_report_quality_review.json", {
        "_source": {"synthetic": True, "origin": ORIGIN,
                    "variant": "S2: delivery report khai quality_status 'needs_review' (một phủ định tự khai được tin)"},
        "version": 1, "formats": ["screen_psd"], "layouts": [LAYOUT], "files": [DELIVERED],
        "quality_status": "needs_review", "background_redraw_complete": True, "warnings": []})
    variant("psd_sha_missing", "bỏ psd_sha256", lambda e: e.pop("psd_sha256"))
    variant("psd_sha_stale", "psd_sha256 của file khác", lambda e: e.__setitem__("psd_sha256", "0" * 64))

    # review 2 attacks (A0..A10), each as one variant of the passing report
    rnd = rgb(o["render_png"])
    variant("target_is_render", "A0: target = chính render (cùng sha)",
            lambda e: e["fidelity"].__setitem__("target", dict(render)))
    resaved = save_png(rnd, f"{QA}/target_resaved.png", compress_level=1)
    variant("target_render_resaved", "A1: target = render lưu lại (sha khác, pixel trùng)",
            lambda e: e["fidelity"].__setitem__("target", resaved))
    fill_region = entry["editability"]["trials"][0]["bbox"]
    x0, y0, x1, y1 = fill_region
    painted = rnd.copy()
    painted[y0:y1, x0:x1] = (255, 0, 0)
    fake_fill = save_png(painted, f"{QA}/painted_fill.png")
    tb = entry["editability"]["trials"][1]["bbox"]
    im = Image.fromarray(rnd.copy())
    dr = ImageDraw.Draw(im)
    dr.rectangle([tb[0], tb[1], tb[2] - 1, tb[3] - 1], fill=(0, 0, 0))
    dr.text((tb[0] + 5, tb[1] + 5), "FAKE", font=ImageFont.truetype("arialbd.ttf", 32), fill=(255, 255, 255))
    fake_text = save_png(np.asarray(im), f"{QA}/painted_text.png")

    def painted_no_psd(e):
        t0, t1 = e["editability"]["trials"]
        t0["after"] = fake_fill
        for k in ("after_psd", "region_delta_e_mean"):
            t0.pop(k)
        t1.update(after=fake_text, expected_text="FAKE")
        for k in ("after_psd", "region_delta_e_mean", "ocr_after"):
            t1.pop(k)
    variant("trial_painted_no_psd", "A2: ảnh after vẽ tay bằng PIL (hộp đỏ, hộp đen chữ FAKE), không có after_psd",
            painted_no_psd)
    variant("trial_painted_with_psd", "A2b: ảnh after vẽ tay nhưng vẫn gắn after_psd thật",
            lambda e: [e["editability"]["trials"][0].update(after=fake_fill),
                       e["editability"]["trials"][0].pop("region_delta_e_mean")])
    corner = rnd.copy()
    corner[1030:1075, 1500:1900] = (0, 255, 0)
    corner_ref = save_png(corner, f"{QA}/corner.png")
    variant("trial_full_canvas_component", "A3: component 'background' (shape phủ cả canvas), bbox góc trống tô xanh",
            lambda e: e["editability"].__setitem__("trials", [{
                "component": "background", "property": "fill_color", "bbox": [1500, 1030, 1900, 1075],
                "before": dict(render), "after": corner_ref, "after_psd": psd_fill}]))
    variant("trial_ambiguous_component", "A3c: component 'card_face' trùng tên 9 layer (bbox gộp)",
            lambda e: e["editability"]["trials"][0].__setitem__("component", FILL_LAYER.split("/")[-1]))
    variant("trial_other_layer_changed", "after_psd của trial fill là PSD đổi chữ title (thay đổi ngoài component)",
            lambda e: [e["editability"]["trials"][0].update(after=a_text, after_psd=psd_text),
                       e["editability"]["trials"][0].pop("region_delta_e_mean")])
    variant("trial_psd_unchanged", "after_psd = chính PSD giao (không đổi gì)",
            lambda e: [e["editability"]["trials"][0].update(after=dict(render), after_psd={
                "path": DELIVERED, "sha256": doc.sha256}), e["editability"]["trials"][0].pop("region_delta_e_mean")])
    other = source.parent / OTHER_PSD_NAME
    if other.is_file():
        oc = np.asarray(D.load(other).psd.topil().convert("RGB"))
        if oc.shape == rnd.shape:
            oref = save_png(oc, f"{QA}/render_other_psd.png")
            variant("render_target_other_psd", f"A4: render và target = composite của {OTHER_PSD_NAME}",
                    lambda e: e["fidelity"].update(render=oref, target=dict(oref)))
    boxes = fr["components"]
    swap = rnd.copy()
    swap[813:813 + 205, 894:894 + 405] = rnd[373:373 + 205, 44:44 + 405]
    swap_ref = save_png(swap, f"{QA}/render_card09_swapped.png")
    half = rnd.copy()
    half[913:1018, 894:1299] = rnd[473:578, 44:449]
    half_ref = save_png(half, f"{QA}/render_card09_half.png")
    variant("render_one_card_swapped", "A8: render có Card_09 thay bằng Card_01 (toàn màn vẫn ~0.977)",
            lambda e: e["fidelity"].__setitem__("render", swap_ref))
    variant("render_half_card_swapped", "A10: render có nửa dưới Card_09 thay bằng nửa dưới Card_01 (toàn màn 0.989)",
            lambda e: e["fidelity"].__setitem__("render", half_ref))
    variant("target_render_half_card", "A10 gốc: render = target = ảnh sửa nửa Card_09",
            lambda e: e["fidelity"].update(render=half_ref, target=dict(half_ref)))
    c3_facts = build_c3_variants(o3, report, render, a_fill, psd_fill)
    write(VAR / "brief_ui_kit_only.json", {"_source": {"synthetic": True, "variant": "A6: brief chỉ khai ui_kit"},
                                           "form": "export", "formats": ["ui_kit"], "background": "image"})
    write(VAR / "brief_unity_zip.json", {"_source": {"synthetic": True,
                                                    "variant": "S3: brief khai thêm unity, zip (không kiểm được)"},
                                        "form": "export", "formats": ["screen_psd", "unity", "zip"],
                                        "layouts": [LAYOUT], "background": "redraw"})
    write(VAR / "sprite_report_empty.json", {"_source": {"synthetic": True, "variant": "A6"}, "elements": {}})
    write(VAR / "delivery_report_lists_one.json", {
        "_source": {"synthetic": True, "variant": "A5: chỉ liệt kê guns__v2 trong khi export/delivery còn PSD khác"},
        "formats": ["screen_psd"], "layouts": [LAYOUT], "files": [DELIVERED], "quality_status": "pass"})

    # A7: nothing delivered, PSD format declared, report with only a private key
    write(EMPTY_KIT / "briefs" / "export.json", {"_source": {"synthetic": True, "variant": "A7"},
                                                 "form": "export", "formats": ["screen_psd"], "background": "image"})
    write(EMPTY_KIT / "export" / "psd_report.json", {"_source": {"synthetic": True, "variant": "A7"}})

    # attack_sprite: untrimmed 77x101 PNG with a faint speck, report says visual_reviewed: true
    write(SPRITE_KIT / "briefs" / "export.json", {"_source": {"synthetic": True, "variant": "attack_sprite"},
                                                  "form": "export", "formats": ["ui_kit"], "background": "image"})
    bad = np.zeros((101, 77, 4), np.uint8)
    bad[30:60, 20:50] = (255, 0, 0, 255)
    bad[2, 2] = (0, 0, 0, 10)
    pref = save_png(bad, "export/delivery/sprites/bad.png", root=SPRITE_KIT)
    pix = hashlib.sha256(Image.open(SPRITE_KIT / pref["path"]).convert("RGBA").tobytes()).hexdigest()
    write(SPRITE_KIT / "export" / "sprite_quality_report.json", {
        "_source": {"synthetic": True, "variant": "attack_sprite: chỉ có pixel_sha256 và visual_reviewed: true"},
        "elements": {"bad": {"pixel_sha256": pref["sha256"], "pixel_rgba_sha256": pix, "visual_reviewed": True}}})

    print(json.dumps({
        "photoshop": o["photoshop"],
        "c3": c3_facts,
        "psd_dir": str(PSD_DIR),
        "psd_sha256": {p.name: sha(p) for p in (o["fill_psd"], o["text_psd"], o["nocomp_psd"])},
        "screen_ssim_target_vs_composite": fr["screen_ssim"],
        "components": {k: v for k, v in fr["components"].items()},
        "needs_review": fr["needs_review"],
        "trials": [{k: m.get(k) for k in ("component", "region", "measured_delta_e", "outside", "ocr_measured",
                                          "psd_changes")} for m in r["trials"]],
    }, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
