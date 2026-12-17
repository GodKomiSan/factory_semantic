# Factory semantic dataset

本仓库包含 Gazebo 无顶仓库场景中 smartcar 采集的点云、同步相机图像及 SUSTechPOINTS 标注数据。

## 数据内容

`data/smartcar_20261008_170406/`：

- `lidar/`：368 帧 ASCII PCD 点云，文件名为帧编号。
- `camera/front/`：368 张与点云按时间匹配的前视相机图片。
- `camera_sync.csv`：点云与相机时间戳及匹配时间差。
- `calib/camera/front.json`：相机内参及雷达到相机的投影配置。
- `label/`：227 帧 SUSTechPOINTS 三维框 JSON 标注。
- `semantic_label/`：逐点标签和类别表。目前提供 `000172.label` 一帧，由该帧三维框生成。

其他帧并不都拥有标注。点云、图片、框标注及逐点标签均按文件名中的帧编号对应。

## 逐点标签

使用方法见 [smartcar_semantic/README.md](smartcar_semantic/README.md)。`.label` 为每点一个小端 `uint32`，与 PCD 的点顺序一致。类别表记录在 `semantic_label/classes.json`。

标签根据三维框的空间范围生成，是弱语义标签；框内其他物体或地面点可能被赋予框的类别，重叠异类框中的点会设为未标注。数据中部分 JSON 可能包含转换器未支持的类别（例如 `ScooterRider`），转换前需核对类别映射。

## 范围

仓库保留每帧点云、已配对图像、标注及转换工具。ROS bag 原始录制文件及本地缓存未纳入。点云导出为实际文件，克隆后不依赖原电脑上的符号链接。使用 SUSTechPOINTS 标注工具需要另行安装该软件。
