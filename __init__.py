import bpy
import os
import sys
import importlib

sys.path.append(os.path.dirname(__file__))

bl_info = {
    "name": "Ninja Ripper 2 导入工具（增强版）",
    "author": "Rustem Fasikhov (blackninja)",
    "version": (1, 1, 2),
    "blender": (2, 80, 0),
    "location": "File > Import > Ninja Ripper 2 / View3D > Sidebar > NR",
    "description": "导入 Ninja Ripper 2 模型，支持 N 面板快捷操作",
    "warning": "",
    "category": "Import-Export",
}

if "gui" in locals():
    importlib.reload(gui)

from . import gui
from bpy_extras.io_utils import ImportHelper


def menu_func(self, context):
    self.layout.operator(gui.IMPORT_MESH_OT_nr.bl_idname, text="世界空间 (.nr)")

def menu_func_prevs(self, context):
    self.layout.operator(gui.IMPORT_MESH_OT_nr_prevs.bl_idname, text="本地空间 T-pose (.nr)")


class VIEW3D_PT_nr_enhanced_panel(bpy.types.Panel):
    bl_label = "Ninja Ripper 2 增强版"
    bl_idname = "VIEW3D_PT_nr_enhanced_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "NR Enhanced"

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        box = layout.box()
        box.label(text="导入 Rip 文件", icon='IMPORT')
        col = box.column(align=True)
        col.operator(gui.IMPORT_MESH_OT_nr.bl_idname, text="世界空间 (.nr)", icon='MESH_DATA')
        col.operator(gui.IMPORT_MESH_OT_nr_prevs.bl_idname, text="本地空间 T-pose (.nr)", icon='ARMATURE_DATA')

        layout.separator()

        box = layout.box()
        box.label(text="快捷设置", icon='PREFERENCES')
        col = box.column(align=True)
        col.prop(scene, "nr_ignore_hud")
        col.prop(scene, "nr_ignore_skybox")
        col.prop(scene, "nr_ignore_zprepass")

        layout.separator()

        box = layout.box()
        box.label(text="信息", icon='INFO')
        col = box.column()
        col.label(text="Ninja Ripper 2.0.5")
        col.label(text="插件 v1.1.1")



# 拖放导入：从外部直接拖 .nr 文件到 Blender 窗口即可导入
class NR_FH_drop(bpy.types.FileHandler):
    bl_idname = "NR_FH_drop"
    bl_label = "Ninja Ripper 2 拖放导入"
    bl_import_operator = "import_mesh.nr_enhanced"
    bl_file_extensions = ".nr"

    @classmethod
    def poll_drop(cls, context):
        return context.area is not None

classes = [
    NR_FH_drop,
    gui.IMPORT_MESH_OT_nr,
    gui.IMPORT_MESH_OT_nr_prevs,
    VIEW3D_PT_nr_enhanced_panel,
]


def register():
    bpy.types.Scene.nr_ignore_hud = bpy.props.BoolProperty(
        name="忽略 HUD / 2D 元素",
        description="忽略 DepthEnable==False 的模型（通常是 HUD、2D 元素）",
        default=False,
    )
    bpy.types.Scene.nr_ignore_skybox = bpy.props.BoolProperty(
        name="忽略天空盒",
        description="忽略 DepthWriteEnable==False 的模型（通常是天空盒）",
        default=False,
    )
    bpy.types.Scene.nr_ignore_zprepass = bpy.props.BoolProperty(
        name="忽略 Z-Prepass",
        description="忽略颜色写入被禁用的模型（通常是 Z-Prepass）",
        default=False,
    )

    for cls in classes:
        bpy.utils.register_class(cls)

    bpy.types.TOPBAR_MT_file_import.append(menu_func)
    bpy.types.TOPBAR_MT_file_import.append(menu_func_prevs)


def unregister():
    bpy.types.TOPBAR_MT_file_import.remove(menu_func)
    bpy.types.TOPBAR_MT_file_import.remove(menu_func_prevs)

    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)

    del bpy.types.Scene.nr_ignore_hud
    del bpy.types.Scene.nr_ignore_skybox
    del bpy.types.Scene.nr_ignore_zprepass


if __name__ == "__main__":
    register()