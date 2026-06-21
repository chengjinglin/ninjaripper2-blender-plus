# Ninja Ripper 2 Blender 导入插件

将 Ninja Ripper 2 截取的 `.nr` 模型文件导入 Blender，支持世界空间和本地空间（T-pose）两种模式。

## 特性

- 导入 Ninja Ripper 2 世界空间和本地空间（T-pose）模型
- **N 键侧边面板** — 3D 视图右侧 `NR增强` 面板，一键导入
- **中文界面** — 所有属性、描述、错误提示均已汉化
- **错误弹窗提示** — 导入失败时显示具体错误原因，不再静默失败
- 支持手动/矩阵两种反向投影参数
- 支持多种纹理坐标提取方式
- 支持法线向量自动/手动分配
- 支持按渲染状态过滤（忽略 HUD、天空盒、Z-Prepass 等）
- 自动创建材质和纹理节点
- 自动按 mesh 分组（Collection）

## 兼容性

| Blender 版本 | 状态 |
|-------------|------|
| 2.80 ~ 4.x | ✓ |
| 5.0 ~ 5.1 | ✓ |

## 安装

1. 下载 `io_import_nr_enhanced.zip`
2. Blender → 编辑 → 偏好设置 → 插件 → 安装
3. 选择 zip 文件，勾选启用
4. 3D 视图右侧 `N 键` → `NR增强` 面板即可使用

## 使用

### 方式一：N 键面板
1. 3D 视图按 `N` 键
2. 切换到 `NR增强` 标签
3. 点击 **世界空间** 或 **本地空间 T-pose** 按钮
4. 选择 `.nr` 文件导入

### 方式二：菜单
- 文件 → 导入 → Ninja Ripper 2 World Space
- 文件 → 导入 → Ninja Ripper 2 Local Space (T-pose)

### 导入参数

**世界空间模式：**

| 参数 | 说明 |
|-----|------|
| 几何参数 | 手动设置 FOV、屏幕尺寸、远近裁面，或使用精确投影矩阵 |
| 纹理参数 | 自动/按属性名/分散属性 提取纹理坐标 |
| 法线向量 | 自动检测、手动指定或禁用 |
| 渲染过滤 | 忽略 HUD、天空盒、Z-Prepass、RT 等 |

**本地空间模式：**

| 参数 | 说明 |
|-----|------|
| 顶点布局 | 自动或手动指定位置/纹理坐标的属性索引 |
| 纹理参数 | 同上 |
| 法线向量 | 同上 |

## 文件结构

```
io_import_nr_enhanced/
├── __init__.py        # 插件注册、N 键面板
├── gui.py             # 导入操作符和属性定义
├── guibase.py         # 导入对话框 UI 和导入逻辑入口
├── nrblendimp.py      # Blender 网格构建核心
├── nrblendtools.py    # 材质、纹理坐标、错误日志工具
├── nrfile.py          # .nr 文件格式解析器
├── nrtools.py         # 矩阵运算、顶点数据解包
└── nrdump.py          # 调试用的数据转储函数
```

## 版本

### v1.1.1
- 中文界面汉化
- 添加 N 键侧边面板，支持快捷设置
- 错误提示改用 `self.report()` 弹窗
- 清理代码生成方案，合并为单文件 GUI
- 移除 pre-2.8 兼容代码
- 修复 Blender 5.x 上下文覆盖 API
- 清理无用导入和开发残留文件
- 支持 Blender 2.80 ~ 5.x

### v1.0.7
- 原版：Rustem Fasikhov (blackninja)

## 致谢

- 原作者：Rustem Fasikhov (blackninja)
- 汉化 & 优化：Codex CLI