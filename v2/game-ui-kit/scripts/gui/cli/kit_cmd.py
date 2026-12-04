"""kit init | resolve | doctor."""

from __future__ import annotations

import importlib
import sys

from ..kit import paths, registry
from ..kit.errors import EXIT_OK, EXIT_USAGE, GuiError

# import name -> package in requirements
LIBRARIES = {"PIL": "pillow", "numpy": "numpy", "scipy": "scipy", "skimage": "scikit-image",
             "cv2": "opencv-python", "imagehash": "imagehash", "psd_tools": "psd-tools",
             "rapidocr_onnxruntime": "rapidocr-onnxruntime"}


def register(groups, common) -> None:
    kit = groups.add_parser("kit", help="tạo / tìm / kiểm kit")
    sub = kit.add_subparsers(dest="command", required=True, parser_class=type(kit))
    p = sub.add_parser("init", help="tạo kit cho một project game nguồn và đăng ký")
    p.add_argument("--project", required=True, help="thư mục project game nguồn (chỉ đọc)")
    p.add_argument("--name", help="tên kit (mặc định: tên project)")
    p.add_argument("--kit", help="đặt kit ở đường dẫn này thay cho workspaces/<project>/<kit>")
    p.add_argument("--canvas", help="kích thước màn, ví dụ 1080x1920")
    p.set_defaults(handler=init)
    p = sub.add_parser("resolve", help="cho biết kit của thư mục làm việc")
    common(p)
    p.set_defaults(handler=resolve)
    p = sub.add_parser("doctor", help="kiểm Python, thư viện, policy, integrity.json, sổ duyệt của kit")
    common(p)
    p.set_defaults(handler=doctor)


def _kit_info(kit: paths.Kit) -> dict:
    return {"kit": str(kit.root).replace("\\", "/"), "kit_id": kit.kit_id, "name": kit.meta.get("name"),
            "project": (kit.meta.get("project") or {}).get("path"), "canvas": kit.meta.get("canvas")}


def init(args):
    canvas = None
    if args.canvas:
        parts = args.canvas.lower().split("x")
        if len(parts) != 2 or not all(x.isdigit() and int(x) > 0 for x in parts):
            raise GuiError("CANVAS_INVALID", "Kích thước màn phải có dạng 1080x1920.")
        canvas = [int(parts[0]), int(parts[1])]
    kit, created = registry.init_kit(args.project, args.name, args.kit, canvas)
    return {"ok": True, "status": "CREATED" if created else "EXISTS", **_kit_info(kit),
            "message": "Đã tạo kit." if created else "Kit đã có, dùng lại."}, EXIT_OK


def resolve(args):
    from . import open_kit

    kit = open_kit(args)
    return {"ok": True, **_kit_info(kit), "role": kit.role}, EXIT_OK


def doctor(args):
    from .. import gates
    from ..policy import policy as P

    missing, libs = [], {}
    for mod, package in LIBRARIES.items():
        try:
            m = importlib.import_module(mod)
            libs[package] = getattr(m, "__version__", "ok")
        except Exception as exc:  # a broken install counts as missing
            libs[package] = None
            missing.append({"package": package, "error": f"{type(exc).__name__}: {exc}"[:160]})
    problems = [f"thiếu thư viện {m['package']}" for m in missing]
    if sys.version_info < (3, 10):
        problems.append("cần Python 3.10 trở lên")
    policy_info = None
    try:
        pol = P.load()
        policy_info = {"version": pol.version, "sha256": pol.sha256, "thresholds": len(pol.data["thresholds"])}
        if not missing:
            unknown = sorted(set(gates.names()) - set(pol.gates))
            if unknown:
                problems.append("gate chưa có trong policy: " + ", ".join(unknown))
    except GuiError as exc:
        problems.append(exc.message)
    from ..kit import integrity

    integ = integrity.check()
    if integ["status"] == "missing":
        problems.append("thiếu integrity.json của skill")
    elif integ["status"] != "ok":
        n = len(integ["changed"]) + len(integ["missing"]) + len(integ["extra"])
        problems.append(f"mã skill khác integrity.json ({n} file): "
                        + ", ".join((integ["changed"] + integ["missing"] + integ["extra"])[:5]))
    kit_info = approvals = None
    if getattr(args, "kit", None):
        from . import open_kit
        from ..ask import approvals as AP

        kit = open_kit(args)                       # a downgraded kit stops here (KIT_DOWNGRADED)
        kit_info = _kit_info(kit)
        kit_info["registered_v2"] = bool(registry.registered(kit.root))
        if not kit_info["registered_v2"]:
            problems.append("kit chưa đăng ký trong registry (chạy `kit init`)")
        approvals = AP.status(kit.root)
        if approvals["status"] == "invalid":
            problems.append("sổ duyệt không hợp lệ: " + ", ".join(approvals["codes"]))
    ok = not problems
    return {"ok": ok, "python": sys.version.split()[0], "libraries": libs, "missing": missing,
            "policy": policy_info, "home": str(paths.home()).replace("\\", "/"), "kit": kit_info,
            "approvals": approvals,
            "integrity": {k: integ[k] for k in ("status", "changed", "missing", "extra", "tree_sha256", "files")},
            "photoshop": "chưa kiểm (lát 8)",
            "problems": problems,
            "message": "Môi trường đạt." if ok else "Môi trường chưa đạt: " + "; ".join(problems)}, \
        EXIT_OK if ok else EXIT_USAGE
