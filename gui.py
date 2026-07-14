import bpy
import os
from bpy.props import *
from bpy_extras.io_utils import ImportHelper

import guibase
import nrtools


class IMPORT_MESH_OT_nr(bpy.types.Operator, ImportHelper, guibase.BaseGui):
    bl_idname = "import_mesh.nr_enhanced"
    bl_label = "导入 Ninja Ripper 2"
    filename_ext = ".nr"

    filter_glob: StringProperty(name="*.nr", default="*.nr", options={'HIDDEN'})
    files: CollectionProperty(name="File Path", type=bpy.types.OperatorFileListElement)
    directory: StringProperty(maxlen=1024, subtype='DIR_PATH', options={'HIDDEN', 'SKIP_SAVE'})
    projTab: EnumProperty(
        name="几何参数",
        default='MANUAL',
        description="反向投影参数设置",
        items=[('MANUAL', "手动", "手动设置投影变换参数"),
               ('PROJMAT', "矩阵", "使用精确投影矩阵（来自 Ripper 日志）"),
              ],
    )
    scrWidth: FloatProperty(name="屏幕宽度", description="屏幕宽度（像素）", default=1024.0, min=1.0)
    scrHeight: FloatProperty(name="屏幕高度", description="屏幕高度（像素）", default=768.0, min=1.0)
    fov: FloatProperty(name="垂直视野 (度)", description="垂直视野角度（度）", default=45.0, min=0.0, max=180.0)
    nearDist: FloatProperty(name="近裁面", description="近裁面距离", default=0.01, min=0.0)
    farDist: FloatProperty(name="远裁面", description="远裁面距离", default=1000.0, min=1.0)
    exactProjMat: StringProperty(name="", maxlen=1024, default="[[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0],[0, 0, 0, 1]]", description="投影矩阵（4x4），Python 列表格式")
    transposeProjMat: BoolProperty(name="转置", description="使用前先转置矩阵", default=False)
    texturingTab: EnumProperty(
        name="纹理参数",
        description="纹理坐标参数",
        default='AUTO',
        items=[('AUTO', "自动", "自动纹理坐标"),
               ('TEXCOORDBYNAME', "按名称找纹理坐标", "手动指定 TEXCOORD 属性名"),
               ('SCATTERTEXCOORD', "分散纹理坐标", "多属性中的纹理坐标"),
               ('EXTRA_TEXCOORDBYNAME', "从 PreVS 按名称找纹理坐标 (T-Pose)", "从 PreVS 手动指定 TEXCOORD 属性名 (T-Pose)"),
               ('EXTRA_SCATTERTEXCOORD', "从 PreVS 分散纹理坐标 (T-Pose)", "从 PreVS 多属性中的纹理坐标 (T-Pose)"),
              ],
    )
    texCoordAttribName: StringProperty(name="纹理坐标属性名", maxlen=128, default="TEXCOORD", description="纹理坐标属性名称")
    texUvComponentIdx: IntVectorProperty(name="纹理 U/V 分量索引", description="纹理 U/V 分量索引 (0~3)", default=(0, 1), size=2, min=0, max=3)
    texScatterU: IntVectorProperty(name="U 属性索引/分量索引", description="U 属性索引/分量索引", default=(1, 0), size=2, min=0, max=128, update=guibase.update_funcPostVs)
    texScatterV: IntVectorProperty(name="V 属性索引/分量索引", description="V 属性索引/分量索引", default=(1, 1), size=2, min=0, max=128, update=guibase.update_funcPostVs)

    ignoreDepthEnableFalse: BoolProperty(name="忽略 HUD、2D 元素", description="忽略 DepthEnable==False 的模型（通常是 HUD、2D 元素）", default=False)
    ignoreDepthWriteEnableFalse: BoolProperty(name="忽略天空盒", description="忽略 DepthWriteEnable==False 的模型（通常是天空盒）", default=False)
    ignoreRGBWriteDisabled: BoolProperty(name="忽略颜色写入禁用", description="忽略颜色写入被禁用的模型（通常是 Z-Prepass）", default=False)
    ignoreIfRenderedToRenderTarget: BoolProperty(name="忽略渲染到 RT 的模型", description="忽略渲染到渲染目标 (RT) 的模型", default=False)
    ignoreIfRenderedToBackBuffer: BoolProperty(name="忽略渲染到后备缓冲", description="忽略渲染到后备缓冲区的模型", default=False)
    ignoreIfRenderTargetWidthDoesNotMatchToBackBuffer: BoolProperty(name="忽略 RT 宽度不匹配", description="忽略渲染目标宽度与后备缓冲不一致的模型", default=False)

    normalsTab: EnumProperty(
        name="法线向量",
        description="法线向量设置",
        default='AUTO',
        items=[('AUTO', "自动", "自动检测法线"),
               ('DISABLED', "禁用", "不分配法线向量"),
               ('MANUAL', "手动", "手动设置参数"),
              ],
    )
    normalAttrCompX: IntVectorProperty(name="法线.X 属性索引/分量索引", description="法线 X 分量属性索引/分量索引", default=(1, 0), size=2, min=0, max=128, update=guibase.update_funcPostVs)
    normalAttrCompY: IntVectorProperty(name="法线.Y 属性索引/分量索引", description="法线 Y 分量属性索引/分量索引", default=(1, 1), size=2, min=0, max=128, update=guibase.update_funcPostVs)
    normalAttrCompZ: IntVectorProperty(name="法线.Z 属性索引/分量索引", description="法线 Z 分量属性索引/分量索引", default=(1, 2), size=2, min=0, max=128, update=guibase.update_funcPostVs)

    drop_mode: EnumProperty(
        name="导入模式",
        description="拖放导入时使用的模式",
        items=[("WORLD", "世界空间", "使用反向投影还原模型"),
               ("TPOSE", "本地空间 T-pose", "使用原始顶点数据（推荐）")],
        default="TPOSE",
    )

    def draw(self, context):
        layout = self.layout

        # 拖放导入模式选择
        if self.filepath and os.path.basename(self.filepath).endswith(".nr"):
            box = layout.box()
            box.label(text="拖放导入: " + os.path.basename(self.filepath), icon='FILE')
            row = box.row()
            row.prop(self, "drop_mode", expand=True)

        super().draw(context)

    def invoke(self, context, event):
        nrOutDir = nrtools.getNrOutputDir()
        if nrOutDir:
            self.directory = nrOutDir + "/"
        scene = context.scene
        if hasattr(scene, "nr_ignore_hud"):
            self.ignoreDepthEnableFalse = scene.nr_ignore_hud
        if hasattr(scene, "nr_ignore_skybox"):
            self.ignoreDepthWriteEnableFalse = scene.nr_ignore_skybox
        if hasattr(scene, "nr_ignore_zprepass"):
            self.ignoreRGBWriteDisabled = scene.nr_ignore_zprepass

        if self.filepath and os.path.basename(self.filepath).endswith(".nr"):
            context.window_manager.invoke_props_dialog(self, width=420)
            return {'RUNNING_MODAL'}

        wm = context.window_manager
        wm.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        # 拖放导入时根据 drop_mode 切换到 T-pose 模式
        if self.drop_mode == "TPOSE" and self.filepath:
            # 直接调用 T-pose 导入
            options = {}
            options['logger'] = __import__('nrfile', fromlist=['Logger']).Logger()
            options['vertexLayoutTab'] = 'AUTO'
            options['texMode'] = 'AUTO'
            options['texCoordAttribName'] = 'TEXCOORD'
            options['texUvComponentIdx'] = (0, 1)
            options['texScatterU'] = (1, 0)
            options['texScatterV'] = (1, 1)
            options['posX'] = (0, 0)
            options['posY'] = (0, 1)
            options['posZ'] = (0, 2)
            options['normalsTab'] = 'AUTO'
            options['normalAttrCompX'] = (1, 0)
            options['normalAttrCompY'] = (1, 1)
            options['normalAttrCompZ'] = (1, 2)

            import nrblendtools
            import nrblendimp
            nrblendtools.clearErrors()
            nrblendimp.importNrFilesPreVs([self.filepath], options)
            for e in nrblendtools.getErrors():
                self.report({'ERROR'}, e)
            return {'FINISHED'}

        return super().execute(context)


class IMPORT_MESH_OT_nr_prevs(bpy.types.Operator, ImportHelper, guibase.BaseGuiPreVs):
    bl_idname = "import_mesh_prevs.nr_enhanced"
    bl_label = "导入 Ninja Ripper 2"
    filename_ext = ".nr"

    filter_glob: StringProperty(name="*.nr", default="*.nr", options={'HIDDEN'})
    files: CollectionProperty(name="File Path", type=bpy.types.OperatorFileListElement)
    directory: StringProperty(maxlen=1024, subtype='DIR_PATH', options={'HIDDEN', 'SKIP_SAVE'})
    vertexLayoutTab: EnumProperty(
        name="顶点布局",
        description="顶点布局参数",
        default='AUTO',
        items=[('AUTO', "自动", "位置索引=(0,1,2)，纹理坐标按名称=TEXCOORD，索引=(0,1)"),
               ('MANUAL', "手动", "手动设置顶点布局"),
              ],
    )
    texturingTab: EnumProperty(
        name="纹理参数",
        description="纹理坐标参数",
        default='AUTO',
        items=[('AUTO', "自动", "自动纹理坐标"),
               ('TEXCOORDBYNAME', "按名称找纹理坐标", "手动指定 TEXCOORD 属性名"),
               ('SCATTERTEXCOORD', "分散纹理坐标", "多属性中的纹理坐标"),
               ('EXTRA_TEXCOORDBYNAME', "从 PostVS 按名称找纹理坐标 (世界)", "从 PostVS 手动指定 TEXCOORD 属性名 (世界)"),
               ('EXTRA_SCATTERTEXCOORD', "从 PostVS 分散纹理坐标 (世界)", "从 PostVS 多属性中的纹理坐标 (世界)"),
              ],
    )
    posX: IntVectorProperty(name="位置.X 属性索引/分量索引", description="位置 X 分量", default=(0, 0), size=2, min=0, max=128, update=guibase.update_funcPreVs)
    posY: IntVectorProperty(name="位置.Y 属性索引/分量索引", description="位置 Y 分量", default=(0, 1), size=2, min=0, max=128, update=guibase.update_funcPreVs)
    posZ: IntVectorProperty(name="位置.Z 属性索引/分量索引", description="位置 Z 分量", default=(0, 2), size=2, min=0, max=128, update=guibase.update_funcPreVs)
    texScatterU: IntVectorProperty(name="U 属性索引/分量索引", description="U 属性索引/分量索引", default=(1, 0), size=2, min=0, max=128, update=guibase.update_funcPreVs)
    texScatterV: IntVectorProperty(name="V 属性索引/分量索引", description="V 属性索引/分量索引", default=(1, 1), size=2, min=0, max=128, update=guibase.update_funcPreVs)
    texCoordAttribName: StringProperty(name="纹理坐标属性名", maxlen=128, default="TEXCOORD", description="纹理坐标属性名称")
    texUvComponentIdx: IntVectorProperty(name="纹理 U/V 分量索引", description="纹理 U/V 分量索引 (0~3)", default=(0, 1), size=2, min=0, max=3)
    normalsTab: EnumProperty(
        name="法线向量",
        description="法线向量设置",
        default='AUTO',
        items=[('AUTO', "自动", "自动检测法线"),
               ('DISABLED', "禁用", "不分配法线向量"),
               ('MANUAL', "手动", "手动设置参数"),
              ],
    )
    normalAttrCompX: IntVectorProperty(name="法线.X 属性索引/分量索引", description="法线 X 分量属性索引/分量索引", default=(1, 0), size=2, min=0, max=128, update=guibase.update_funcPostVs)
    normalAttrCompY: IntVectorProperty(name="法线.Y 属性索引/分量索引", description="法线 Y 分量属性索引/分量索引", default=(1, 1), size=2, min=0, max=128, update=guibase.update_funcPostVs)
    normalAttrCompZ: IntVectorProperty(name="法线.Z 属性索引/分量索引", description="法线 Z 分量属性索引/分量索引", default=(1, 2), size=2, min=0, max=128, update=guibase.update_funcPostVs)

    def invoke(self, context, event):
        nrOutDir = nrtools.getNrOutputDir()
        if nrOutDir:
            self.directory = nrOutDir + "/"
        wm = context.window_manager
        wm.fileselect_add(self)
        return {'RUNNING_MODAL'}