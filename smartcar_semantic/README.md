# Smartcar 点云语义标签

本目录包含两个脚本：`bbox_to_semantic.py` 将 SUSTechPOINTS 的 3D 框转成逐点语义标签；`visualize_semantic.py` 在纯黑背景上按类别显示点云。

## 环境

使用 Python 3，安装 `numpy` 和 `open3d`；可视化需要图形桌面。当前脚本读取 ASCII PCD，并保持原始点顺序。

## 生成标签

在本仓库根目录下运行：

```bash
python3 smartcar_semantic/bbox_to_semantic.py
```

默认输入：

- `data/smartcar_20261008_170406/lidar/000172.pcd`
- `data/smartcar_20261008_170406/label/000172.json`

默认输出：`data/smartcar_20261008_170406/semantic_label/000172.label`，并在同目录保存 `classes.json`。已有 `.label` 不会自动覆盖；确认需要重新生成时加 `--overwrite`。

指定其他已标注帧（例如 `000000`）：

```bash
python3 smartcar_semantic/bbox_to_semantic.py \
  --pcd data/smartcar_20261008_170406/lidar/000000.pcd \
  --boxes data/smartcar_20261008_170406/label/000000.json
```

PCD 与 JSON 必须同帧。输出是按 PCD 点顺序排列的小端 `uint32` 数组，每点 4 字节；`0` 表示 `unlabeled`。这是由 3D 框推导的弱标签：框中的地面等点也可能被赋予该框类别，异类框重叠区域会标为 `0`。

## 黑色背景可视化

```bash
python3 smartcar_semantic/visualize_semantic.py
```

默认显示 `000172.pcd` 与 `000172.label`。生成其他帧的 `.label` 后，可这样指定：

```bash
python3 smartcar_semantic/visualize_semantic.py \
  --pcd data/smartcar_20261008_170406/lidar/000000.pcd \
  --label data/smartcar_20261008_170406/semantic_label/000000.label \
  --point-size 3
```

颜色：`0` 未标注（灰）、`1` Shelf（橙）、`2` Clutter（紫）、`3` PalletJack（粉）、`4` Bucket（青）、`5` TrashCan（蓝）、`6` Wall（黄）。显示脚本不修改 PCD 或 `.label` 文件；它会检查帧名、点数及类别 ID。鼠标左键旋转、滚轮缩放。SUSTechPOINTS 网页当前不会自动读取这里的逐点 `.label`；此脚本用于独立查看。
