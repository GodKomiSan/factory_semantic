#!/usr/bin/env python3
"""Display a PCD and its per-point semantic .label on a black background."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from bbox_to_semantic import SCENE, read_pcd_xyz


# Match the SUSTechPOINTS warehouse categories; unlabeled points are gray.
CLASS_COLORS = np.array(
    [
        [0.45, 0.45, 0.45],  # 0 unlabeled
        [1.00, 159 / 255, 28 / 255],  # 1 Shelf
        [155 / 255, 93 / 255, 229 / 255],  # 2 Clutter
        [241 / 255, 91 / 255, 181 / 255],  # 3 PalletJack
        [46 / 255, 196 / 255, 182 / 255],  # 4 Bucket
        [0, 170 / 255, 1],  # 5 TrashCan
        [244 / 255, 224 / 255, 77 / 255],  # 6 Wall
    ],
    dtype=np.float64,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcd", type=Path, default=SCENE / "lidar" / "000172.pcd")
    parser.add_argument("--label", type=Path, default=SCENE / "semantic_label" / "000172.label")
    parser.add_argument("--point-size", type=float, default=3.0, help="Rendered point size in pixels")
    args = parser.parse_args()

    if args.pcd.stem != args.label.stem:
        parser.error(f"PCD frame {args.pcd.stem} does not match label frame {args.label.stem}")
    if not np.isfinite(args.point_size) or args.point_size <= 0:
        parser.error("--point-size must be a positive finite number")

    points = read_pcd_xyz(args.pcd)
    labels = np.fromfile(args.label, dtype="<u4")
    if len(points) != len(labels):
        parser.error(f"Point count mismatch: PCD has {len(points)}, label has {len(labels)}")
    unknown = np.setdiff1d(np.unique(labels), np.arange(len(CLASS_COLORS)))
    if len(unknown):
        parser.error(f"Unknown class IDs: {unknown.tolist()}")

    # Import only when rendering; --help and data validation stay lightweight.
    import open3d as o3d

    cloud = o3d.geometry.PointCloud()
    cloud.points = o3d.utility.Vector3dVector(points)
    cloud.colors = o3d.utility.Vector3dVector(CLASS_COLORS[labels])

    vis = o3d.visualization.Visualizer()
    if not vis.create_window(window_name=f"{args.pcd.stem} semantic labels"):
        raise RuntimeError("Cannot create Open3D window; check the desktop display/graphics environment")
    try:
        vis.add_geometry(cloud)
        options = vis.get_render_option()
        options.background_color = np.array([0.0, 0.0, 0.0])
        options.point_size = args.point_size
        vis.run()
    finally:
        vis.destroy_window()


if __name__ == "__main__":
    main()
