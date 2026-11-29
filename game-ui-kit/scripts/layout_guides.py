#!/usr/bin/env python3
"""Measure a wireframe or demo on the project canvas, and render its ad placeholders."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def review(setup, layout):
    width, height = layout["size"]
    edges = ("left", "top", "right", "bottom")
    guides = setup.get("layout_guides") or {"grid": 4, "margins": dict.fromkeys(edges, 40)}
    grid = guides["grid"]
    left, top, right, bottom = (max(guides["margins"][edge], layout.get("safe_area", {}).get(edge, 0))
                                for edge in edges)
    if setup["size"] != layout["size"]:
        raise ValueError("Demo phải dùng kích thước canvas của dự án.")
    ads = layout.get("ads") or {}
    placement = ads.get("placement", "none")
    banner = placement in ("banner", "both")
    mrec = placement in ("mrec", "both")
    enabled = setup.get("ads") or {}
    if placement not in ("none", "banner", "mrec", "both") or (banner and not enabled.get("banner")) or (mrec and not enabled.get("mrec")):
        raise ValueError("Vị trí quảng cáo phải theo loại đã bật ở Setup.")
    regions = {}
    if banner:
        length, depth = ads["banner_size"]
        edge = ads.get("banner_edge", "bottom")
        if edge not in ("top", "bottom") or min(length, depth) <= 0 or length > width - left - right:
            raise ValueError("Vùng Banner vượt quá canvas hoặc sai vị trí.")
        x = (width - length + left - right) // 2
        y = top if edge == "top" else height - bottom - depth
        regions["Banner Ad"] = [x, y, x + length, y + depth]
        if edge == "top":
            top += depth + grid
        else:
            bottom += depth + grid
    if mrec:
        length, depth = ads["mrec_size"]
        if min(length, depth) <= 0 or length > width - left - right or depth > height - top - bottom:
            raise ValueError("Vùng MREC vượt quá phần canvas còn trống.")
        x, y = left, top
        if setup["orientation"] == "landscape":
            y = (height - depth + top - bottom) // 2
            left += length + grid
        else:
            x = (width - length + left - right) // 2
            top += depth + grid
        regions["MREC Ad"] = [x, y, x + length, y + depth]
    bounds = [(left + grid - 1) // grid * grid, (top + grid - 1) // grid * grid,
              (width - right) // grid * grid, (height - bottom) // grid * grid]
    if bounds[0] >= bounds[2] or bounds[1] >= bounds[3]:
        raise ValueError("Không đủ diện tích cho UI sau khi chừa vùng quảng cáo.")

    errors = []
    boxes = layout.get("ui_boxes", {})
    for name, (x, y, w, h) in boxes.items():
        if any(type(value) is not int or value % grid for value in (x, y, w, h)):
            errors.append(f"{name}: x/y/w/h cần theo lưới {grid} px.")
        if min(w, h) <= 0 or x < bounds[0] or y < bounds[1] or x + w > bounds[2] or y + h > bounds[3]:
            errors.append(f"{name}: nằm ngoài vùng UI.")
    for row in layout.get("equal_spacing", []):
        axis = 0 if row["axis"] == "horizontal" else 1
        cross = 1 - axis
        members = [boxes[name] for name in row["items"]]
        gaps = [b[axis] - a[axis] - a[axis + 2] for a, b in zip(members, members[1:])]
        if len({box[cross] for box in members}) > 1 or len(set(gaps)) > 1 or any(gap < 0 for gap in gaps):
            errors.append(f"{', '.join(row['items'])}: các mục cần thẳng hàng và cách đều.")
    return {"ui_bounds": bounds, "ads": regions, "errors": errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("setup", type=Path)
    parser.add_argument("layout", type=Path)
    parser.add_argument("--image", type=Path, help="Render placeholders onto this preview")
    parser.add_argument("--output", type=Path, help="Save a separate preview with placeholders")
    args = parser.parse_args()
    if bool(args.image) != bool(args.output):
        parser.error("--image và --output phải đi cùng nhau.")
    try:
        layout = read(args.layout)
        result = review(read(args.setup), layout)
        if args.image:
            from PIL import Image, ImageDraw
            if args.image.resolve() == args.output.resolve():
                raise ValueError("Lưu demo có vùng quảng cáo thành ảnh riêng.")
            with Image.open(args.image) as source:
                image = source.convert("RGB")
            if list(image.size) != layout["size"] or not layout.get("ui_boxes"):
                raise ValueError("Cần ảnh đúng kích thước canvas và các vùng UI đã đo.")
            if not result["errors"]:
                draw = ImageDraw.Draw(image)
                for name, (x0, y0, x1, y1) in result["ads"].items():
                    draw.rectangle((x0, y0, x1 - 1, y1 - 1), fill="white")
                    draw.text(((x0 + x1) / 2, (y0 + y1) / 2), name, fill="#555555", anchor="mm")
                image.save(args.output)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(bool(result["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
