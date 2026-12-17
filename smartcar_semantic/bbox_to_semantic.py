#!/usr/bin/env python3
"""Convert SUSTechPOINTS 3D boxes to one semantic label per PCD point.

The output is a little-endian uint32 ``.label`` file in the same point order as
the input PCD. Only the low 16 bits contain a semantic ID; high bits are zero.
Class 0 means ``unlabeled``. This is a box-derived *weak* label: floor or other
surfaces inside a box can inherit that box's class.

By default, process the recorded smartcar frame 000172::

    python3 smartcar_semantic/bbox_to_semantic.py

For another frame, supply matching ``--pcd`` and ``--boxes`` paths. The output
defaults to ``<scene>/semantic_label/<frame>.label``. Existing output is not
overwritten unless ``--overwrite`` is given.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np


SCENE = Path(__file__).resolve().parents[1] / "data" / "smartcar_20261008_170406"
CLASS_IDS = {
    "Shelf": 1,
    "Clutter": 2,
    "PalletJack": 3,
    "Bucket": 4,
    "TrashCan": 5,
    "Wall": 6,
}


def read_pcd_xyz(path: Path) -> np.ndarray:
    """Read xyz from an ASCII PCD without changing point order or dropping NaNs."""
    header: dict[str, list[str]] = {}
    with path.open("rb") as stream:
        for raw_line in stream:
            line = raw_line.decode("ascii").strip()
            if not line or line.startswith("#"):
                continue
            key, *values = line.split()
            key = key.upper()
            header[key] = values
            if key == "DATA":
                break
        else:
            raise ValueError(f"PCD header has no DATA line: {path}")

        if header["DATA"][0].lower() != "ascii":
            raise ValueError("Only DATA ascii PCD is supported; refusing to reorder binary points")

        fields = header.get("FIELDS", [])
        counts = [int(x) for x in header.get("COUNT", ["1"] * len(fields))]
        if not all(count == 1 for count in counts):
            raise ValueError("PCD fields with COUNT > 1 are not supported")
        if not all(axis in fields for axis in ("x", "y", "z")):
            raise ValueError("PCD must contain x, y, z fields")

        values = np.loadtxt(stream, dtype=np.float64, ndmin=2)

    expected = int(header["POINTS"][0])
    if values.shape != (expected, len(fields)):
        raise ValueError(
            f"PCD has {values.shape} parsed values; header expects "
            f"({expected}, {len(fields)})"
        )
    if "WIDTH" in header and "HEIGHT" in header:
        if int(header["WIDTH"][0]) * int(header["HEIGHT"][0]) != expected:
            raise ValueError("PCD WIDTH * HEIGHT does not match POINTS")
    return values[:, [fields.index(axis) for axis in ("x", "y", "z")]]


def rotation_xyz(angles: np.ndarray) -> np.ndarray:
    """Three.js Euler XYZ rotation matrix (box-local coordinates to PCD)."""
    x, y, z = angles
    cx, sx = math.cos(x), math.sin(x)
    cy, sy = math.cos(y), math.sin(y)
    cz, sz = math.cos(z), math.sin(z)
    rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return rx @ ry @ rz


def points_in_box(points: np.ndarray, psr: dict) -> np.ndarray:
    """Return an inclusive membership mask for a rotated, center-posed box."""
    center = np.array([psr["position"][axis] for axis in "xyz"], dtype=np.float64)
    scale = np.array([psr["scale"][axis] for axis in "xyz"], dtype=np.float64)
    angles = np.array([psr["rotation"][axis] for axis in "xyz"], dtype=np.float64)
    if not np.isfinite(center).all() or not np.isfinite(scale).all() or not np.isfinite(angles).all():
        raise ValueError("Box pose and scale must be finite")
    if np.any(scale <= 0):
        raise ValueError(f"Box scale must be positive, got {scale.tolist()}")

    # For row vectors, (point - center) @ R is the inverse of local-to-PCD R.
    local = (points - center) @ rotation_xyz(angles)
    return np.isfinite(points).all(axis=1) & np.all(np.abs(local) <= scale / 2, axis=1)


def label_points(points: np.ndarray, boxes: list[dict]) -> tuple[np.ndarray, int]:
    """Assign semantic IDs; conflicting classes stay unlabeled (0)."""
    labels = np.zeros(len(points), dtype=np.dtype("<u4"))
    ambiguous = np.zeros(len(points), dtype=bool)
    for index, box in enumerate(boxes):
        category = box.get("obj_type")
        if category not in CLASS_IDS:
            raise ValueError(f"Unsupported obj_type {category!r} in box {index}")
        inside = points_in_box(points, box["psr"])
        class_id = CLASS_IDS[category]
        ambiguous |= inside & (labels != 0) & (labels != class_id)
        labels[inside & (labels == 0) & ~ambiguous] = class_id
        labels[ambiguous] = 0
    return labels, int(ambiguous.sum())


def write_class_map(path: Path) -> None:
    class_map = {"format": "uint32_le", "classes": {"0": "unlabeled"}}
    class_map["classes"].update({str(value): key for key, value in CLASS_IDS.items()})
    if path.exists():
        if json.loads(path.read_text(encoding="utf-8")) != class_map:
            raise ValueError(f"Existing class map differs: {path}")
        return
    with path.open("x", encoding="utf-8") as stream:
        json.dump(class_map, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcd", type=Path, default=SCENE / "lidar" / "000172.pcd")
    parser.add_argument("--boxes", type=Path, default=SCENE / "label" / "000172.json")
    parser.add_argument("--output", type=Path, help="Output .label; default is scene/semantic_label/<frame>.label")
    parser.add_argument("--overwrite", action="store_true", help="Replace an existing output .label")
    args = parser.parse_args()

    if args.pcd.stem != args.boxes.stem:
        parser.error(f"PCD frame {args.pcd.stem} does not match JSON frame {args.boxes.stem}")
    output = args.output or args.pcd.parent.parent / "semantic_label" / f"{args.pcd.stem}.label"
    if output.suffix != ".label":
        parser.error("Output filename must end with .label")
    if output.exists() and not args.overwrite:
        parser.error(f"Output already exists: {output}; use --overwrite to replace it")

    points = read_pcd_xyz(args.pcd)
    boxes = json.loads(args.boxes.read_text(encoding="utf-8"))
    if not isinstance(boxes, list):
        raise ValueError("SUSTechPOINTS annotation must be a JSON list")
    labels, conflicts = label_points(points, boxes)

    output.parent.mkdir(parents=True, exist_ok=True)
    write_class_map(output.parent / "classes.json")
    with output.open("wb" if args.overwrite else "xb") as stream:
        stream.write(labels.tobytes())

    print(f"PCD points: {len(points)}; boxes: {len(boxes)}; conflicting-class points: {conflicts}")
    for class_id, category in [(0, "unlabeled"), *[(v, k) for k, v in CLASS_IDS.items()]]:
        print(f"{class_id:2d} {category:12s} {np.count_nonzero(labels == class_id):6d}")
    print(f"Wrote {output} ({output.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
