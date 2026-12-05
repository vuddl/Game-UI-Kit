"""E1 intake / E2 brief (design 3.3, 6.1).

The export brief exists only once the user sent the export form: images
pasted in chat are copied to inputs/export/_draft/ and are offered on the
form, nothing more (Đ9: an image becomes an approved target when the form
that shows it is submitted). $export needs no $setup and no $mockup.
`--from-mockup` takes demos already approved in the ledger: the form then
lists only those screens.
"""

from __future__ import annotations

from pathlib import Path

from ..kit import io, paths
from ..kit.errors import EXIT_GATE, EXIT_ROLE, GuiError
from ..state import store

IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp")


def brief_of_run(kit: paths.Kit, run: dict) -> dict | None:
    """The export brief when the form of THIS run wrote it (every new $export opens the form, QT-159).
    The brief carries the run id, and the `export_brief` ledger line signs it (A2): a brief of an
    earlier run cannot be reused by editing its `submitted` time."""
    brief = kit.read_json_opt(paths.BRIEF_EXPORT)
    if not isinstance(brief, dict) or brief.get("run_id") != run.get("run_id"):
        return None
    sent, started = io.parse_time(brief.get("submitted")), io.parse_time(run.get("started"))
    if sent is None or started is None or sent < started:
        return None
    return brief


def add_source(kit: paths.Kit, file: str | Path) -> dict:
    """Copy a chat image into the draft folder of the export form. It is not a target yet."""
    from PIL import Image

    state = store.load(kit)
    run = state["runs"].get("export")
    if state.get("current") != "export" or not run or run.get("status") != "active":
        raise GuiError("RUN_NOT_ACTIVE", "Gọi `export begin` trước khi thêm ảnh.", EXIT_ROLE)
    src = Path(file)
    if not src.is_file() or src.suffix.lower() not in IMAGE_EXT:
        raise GuiError("SOURCE_INVALID", "Cần một file ảnh PNG, JPG hoặc WebP.", path=str(file))
    try:
        with Image.open(src) as im:
            size = [im.width, im.height]
            im.verify()
    except Exception:
        raise GuiError("SOURCE_INVALID", "Không đọc được ảnh.", path=str(file))
    sha = io.sha256_file(src)
    stem = paths.slug(src.stem)[:60]             # the form proposes the file name as the screen name
    rel = f"{paths.EXPORT_DRAFT_DIR}/{stem}{src.suffix.lower()}"
    if kit.sha(rel) not in (None, sha):          # another image with the same name
        rel = f"{paths.EXPORT_DRAFT_DIR}/{stem}_{sha[:6]}{src.suffix.lower()}"

    def mutate(tx: store.Tx) -> dict:
        tx.copy_in(src, rel)
        return {"path": rel, "sha256": sha, "size": size}

    return store.update(kit, mutate, "export.add_source", "export").result


def drafts(kit: paths.Kit) -> list[str]:
    folder = kit.path(paths.EXPORT_DRAFT_DIR)
    if not folder.is_dir():
        return []
    return sorted(kit.rel(f) for f in folder.iterdir() if f.is_file() and f.suffix.lower() in IMAGE_EXT)


def approved_demos(kit: paths.Kit) -> dict[str, dict]:
    """{layout or screen name: record} for every demo approval in force whose image is unchanged."""
    from ..ask import approvals as AP

    out = {}
    eff = AP.effective(kit.root)
    for rec in eff["records"].values():
        if rec["kind"] != "demo" or rec["answer"]["value"] != "approve" or not rec["approved"]:
            continue
        image = rec["approved"][0]
        if kit.sha(image["path"]) != image["sha256"]:
            continue
        sub = rec["subject"]
        out[str(sub.get("layout") or sub["id"])] = rec
    return out


def check_from_mockup(kit: paths.Kit, screens: list[str]) -> list[str]:
    """Screens for `export begin --from-mockup`: each needs a demo approval in force (SX-001/002)."""
    demos = approved_demos(kit)
    by_screen: dict[str, list[str]] = {}
    for name, rec in demos.items():
        for key in {name, str(rec["subject"].get("screen") or ""), str(rec["subject"]["id"])} - {""}:
            by_screen.setdefault(key, []).append(name)
    wanted = list(dict.fromkeys(screens)) or sorted({str(r["subject"].get("screen") or r["subject"]["id"])
                                                     for r in demos.values()})
    missing = [s for s in wanted if s not in by_screen]
    if missing or not wanted:
        raise GuiError("MOCKUP_NOT_APPROVED",
                       "Chưa có demo đã duyệt (còn hiệu lực) cho: " + (", ".join(missing) or "bất kỳ màn nào")
                       + ". Chốt demo trong $mockup trước, hoặc chạy $export với ảnh gửi qua form.", EXIT_GATE,
                       codes=["MOCKUP_NOT_APPROVED"], missing=missing, approved=sorted(by_screen))
    return wanted
