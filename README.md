# Ninja Ripper 2 Blender Plus

[![Blender](https://img.shields.io/badge/Blender-2.80~5.1-orange?logo=blender)](https://www.blender.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Release](https://img.shields.io/badge/Release-v1.1.1-blue)](https://github.com/chengjinglin/ninjaripper2-blender-plus/releases)

> Ninja Ripper 2 `.nr` 模型文件的 Blender 导入插件增强版 — 中文界面、N 键面板、一键导入，支持 Blender 2.80 ~ 5.x。

## 功能亮点

- **N 键快捷面板** — 3D 视图右侧栏 `NR增强` 标签，一键导入，无需翻菜单
- **全中文界面** — 属性名、选项、错误提示均已汉化
- **错误弹窗** — 导入失败时自动弹出具体原因，不再静默失败
- **智能分组** — 自动按 mesh 批次创建 Collection
- **材质自动创建** — 自动关联纹理贴图，生成 Principled BSDF 节点
- **渲染状态过滤** — 可忽略 HUD、天空盒、Z-Prepass、RenderTarget 等无关模型
- **双模式支持** — 世界空间（World Space）和本地空间（T-pose）两种导入模式
- **灵活的参数配置** — 手动/矩阵投影、多种纹理坐标提取、法线自动/手动

## 兼容性

| Blender | 状态 |
|--------:|:----:|
| 2.80 ~ 4.x | ✓ |
| 5.0 ~ 5.1 | ✓ |

## 安装

1. 从 [Releases](https://github.com/chengjinglin/ninjaripper2-blender-plus/releases) 下载 `io_import_nr_enhanced.zip`
2. Blender → 编辑 → 偏好设置 → 插件 → 安装
3. 选择 zip，勾选启用
4. 3D 视图按 `N` → `NR增强` 面板即可使用

## 使用指南

### N 键面板（推荐）

| 操作 | 说明 |
|-----|------|
| 按 `N` | 打开 3D 视图侧边栏 |
| 切换到 `NR增强` | 找到插件面板 |
| 点击导入按钮 | 世界空间 / 本地空间 T-pose |
| 选择 `.nr` 文件 | 支持单选或多选 |

### 菜单导入

`文件 → 导入 → Ninja Ripper 2 World Space`  
`文件 → 导入 → Ninja Ripper 2 Local Space (T-pose)`

### 参数说明

**世界空间模式**

| 参数组 | 选项 | 说明 |
|--------|------|------|
| 几何参数 | 手动 | 设置 FOV、屏幕分辨率、近远裁面 |
| | 矩阵 | 使用 Ripper 日志中的精确投影矩阵 |
| 纹理参数 | 自动 | 自动匹配 TEXCOORD 属性 |
| | 按名称 | 手动指定属性名和分量索引 |
| | 分散属性 | 从多个属性中分别提取 U/V |
| 法线向量 | 自动 | 自动检测 NORMAL 语义 |
| | 手动 | 指定法线分量的属性索引 |
| | 禁用 | 不分配法线 |
| 渲染过滤 | — | 忽略 HUD、天空盒、Z-Prepass、RT 等 |

**本地空间模式**（T-pose）

| 参数组 | 说明 |
|--------|------|
| 顶点布局 | 自动或手动指定位置 / 纹理坐标的属性索引 |
| 纹理参数 | 同世界空间模式 |
| 法线向量 | 同世界空间模式 |

## 项目结构

```
io_import_nr_enhanced/
├── __init__.py        # 插件注册、N 键面板定义
├── gui.py             # 导入操作符和属性
├── guibase.py         # 导入对话框 UI 和执行逻辑
├── nrblendimp.py      # 网格构建核心
├── nrblendtools.py    # 材质、纹理坐标、错误处理
├── nrfile.py          # .nr 二进制格式解析
├── nrtools.py         # 矩阵运算、顶点解包
└── nrdump.py          # 调试用数据转储
```

## 更新日志

### v1.1.1 (2025)

- 全面汉化中文界面
- 新增 N 键侧边面板，支持快捷设置
- 导入失败改为弹窗提示
- 移除旧的代码模板生成方案，合并为单文件 GUI
- 清理 pre-2.8 兼容代码
- 适配 Blender 5.x 上下文覆盖 API
- 移除 `noesis_temp` 开发残留和无用导入
- 支持 Blender 2.80 ~ 5.1

### v1.0.7

- 原作者 Rustem Fasikhov (blackninja) 的最后一版

## 致谢

- 原作者 [Rustem Fasikhov](https://github.com/blackninja) — Ninja Ripper 2 全套工具链
- 社区贡献 — 汉化、优化与持续维护

## 许可证

[MIT](LICENSE)