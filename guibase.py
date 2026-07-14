import bpy
import os
from bpy.props import *

import nrblendimp
import nrblendtools
import nrfile
import nrtools


class BaseGui:
    def draw(self, context):
        layout = self.layout

        box = layout.box()
        row = box.row()
        row.prop(self, "projTab")
        if self.projTab == 'PROJMAT':
            row = box.row()
            row.prop(self, "exactProjMat")
            row = box.row()
            row.prop(self, "transposeProjMat")
        elif self.projTab == 'MANUAL':
            row = box.row()
            row.prop(self, "fov")
            box.separator()
            row = box.row()
            row.prop(self, "scrWidth")
            row = box.row()
            row.prop(self, "scrHeight")
            box.separator()
            row = box.row()
            row.prop(self, "nearDist")
            row = box.row()
            row.prop(self, "farDist")

        layout.separator()

        box = layout.box()
        row = box.row()
        row.prop(self, "texturingTab")
        if (self.texturingTab == 'TEXCOORDBYNAME') or (self.texturingTab == 'EXTRA_TEXCOORDBYNAME'):
            row = box.row()
            row.prop(self, "texCoordAttribName")
            row = box.row()
            row.prop(self, "texUvComponentIdx")
        elif (self.texturingTab == 'SCATTERTEXCOORD') or (self.texturingTab == 'EXTRA_SCATTERTEXCOORD'):
            row = box.row()
            row.prop(self, "texScatterU")
            row = box.row()
            row.prop(self, "texScatterV")

        layout.separator()

        box = layout.box()
        row = box.row()
        row.prop(self, "normalsTab")
        if self.normalsTab == 'MANUAL':
            row = box.row()
            row.prop(self, "normalAttrCompX")
            row = box.row()
            row.prop(self, "normalAttrCompY")
            row = box.row()
            row.prop(self, "normalAttrCompZ")

        layout.separator()

        box = layout.box()
        row = box.row()
        row.prop(self, "ignoreDepthEnableFalse")
        row = box.row()
        row.prop(self, "ignoreDepthWriteEnableFalse")
        row = box.row()
        row.prop(self, "ignoreRGBWriteDisabled")
        row = box.row()
        row.prop(self, "ignoreIfRenderedToRenderTarget")
        row = box.row()
        row.prop(self, "ignoreIfRenderedToBackBuffer")
        row = box.row()
        row.prop(self, "ignoreIfRenderTargetWidthDoesNotMatchToBackBuffer")

    def execute(self, context):
        options = {
            "projmat": [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]],
        }
        options['logger'] = nrfile.Logger()

        if self.projTab == 'PROJMAT':
            options['projmat'] = nrtools.stringToMat44(self.exactProjMat)
            if self.transposeProjMat:
                options['projmat'] = nrtools.transposeMat(options['projmat'])
            invProjMat = nrtools.matrixinvert(options['projmat'])
            if invProjMat is None:
                self.report({'ERROR'}, "投影矩阵求逆失败，请从 Ripper 日志中获取另一个矩阵。")
                return {'CANCELLED'}
        elif self.projTab == 'MANUAL':
            options['projmat'] = nrtools.perspMatFovLH(
                self.fov, self.scrWidth, self.scrHeight, self.nearDist, self.farDist)

        if self.files:
            paths = [os.path.join(self.directory, name.name) for name in self.files]
        elif self.filepath:
            paths = [self.filepath]
        else:
            self.report({'ERROR'}, '未选择文件')
            return {'CANCELLED'}

        options['texMode'] = str(self.texturingTab)
        options['texCoordAttribName'] = self.texCoordAttribName
        options['texUvComponentIdx'] = self.texUvComponentIdx
        options['texScatterU'] = self.texScatterU
        options['texScatterV'] = self.texScatterV
        options['normalsTab'] = str(self.normalsTab)
        options['normalAttrCompX'] = self.normalAttrCompX
        options['normalAttrCompY'] = self.normalAttrCompY
        options['normalAttrCompZ'] = self.normalAttrCompZ
        options['ignoreDepthEnableFalse'] = self.ignoreDepthEnableFalse
        options['ignoreDepthWriteEnableFalse'] = self.ignoreDepthWriteEnableFalse
        options['ignoreRGBWriteDisabled'] = self.ignoreRGBWriteDisabled
        options['ignoreIfRenderedToRenderTarget'] = self.ignoreIfRenderedToRenderTarget
        options['ignoreIfRenderedToBackBuffer'] = self.ignoreIfRenderedToBackBuffer
        options['ignoreIfRenderTargetWidthDoesNotMatchToBackBuffer'] = self.ignoreIfRenderTargetWidthDoesNotMatchToBackBuffer

        nrblendtools.clearErrors()
        nrblendimp.importNrFiles(paths, options)
        for e in nrblendtools.getErrors():
            self.report({'ERROR'}, e)
        return {'FINISHED'}


def update_funcPostVs(self, context):
    if self.texScatterU[1] > 3:
        self.texScatterU[1] = 3
    if self.texScatterV[1] > 3:
        self.texScatterV[1] = 3
    if self.normalAttrCompX[1] > 3:
        self.normalAttrCompX[1] = 3
    if self.normalAttrCompY[1] > 3:
        self.normalAttrCompY[1] = 3
    if self.normalAttrCompZ[1] > 3:
        self.normalAttrCompZ[1] = 3


def update_funcPreVs(self, context):
    if self.posX[1] > 3:
        self.posX[1] = 3
    if self.posY[1] > 3:
        self.posY[1] = 3
    if self.posZ[1] > 3:
        self.posZ[1] = 3
    if self.texScatterU[1] > 3:
        self.texScatterU[1] = 3
    if self.texScatterV[1] > 3:
        self.texScatterV[1] = 3


class BaseGuiPreVs:
    def draw(self, context):
        layout = self.layout

        box = layout.box()
        row = box.row()
        row.prop(self, "vertexLayoutTab")
        if self.vertexLayoutTab == 'MANUAL':
            row = box.row()
            row.prop(self, "posX")
            row = box.row()
            row.prop(self, "posY")
            row = box.row()
            row.prop(self, "posZ")
            box.separator()

            box = layout.box()
            row = box.row()
            row.prop(self, "texturingTab")
            if (self.texturingTab == 'SCATTERTEXCOORD') or (self.texturingTab == 'EXTRA_SCATTERTEXCOORD'):
                row = box.row()
                row.prop(self, "texScatterU")
                row = box.row()
                row.prop(self, "texScatterV")
            elif (self.texturingTab == 'TEXCOORDBYNAME') or (self.texturingTab == 'EXTRA_TEXCOORDBYNAME'):
                row = box.row()
                row.prop(self, "texCoordAttribName")
                row = box.row()
                row.prop(self, "texUvComponentIdx")

            box = layout.box()
            row = box.row()
            row.prop(self, "normalsTab")
            if self.normalsTab == 'MANUAL':
                row = box.row()
                row.prop(self, "normalAttrCompX")
                row = box.row()
                row.prop(self, "normalAttrCompY")
                row = box.row()
                row.prop(self, "normalAttrCompZ")

    def execute(self, context):
        options = {}
        options['logger'] = nrfile.Logger()

        if self.files:
            paths = [os.path.join(self.directory, name.name) for name in self.files]
        elif self.filepath:
            paths = [self.filepath]
        else:
            self.report({'ERROR'}, '未选择文件')
            return {'CANCELLED'}

        options['vertexLayoutTab'] = str(self.vertexLayoutTab)
        options['texMode'] = str(self.texturingTab)
        options['texCoordAttribName'] = self.texCoordAttribName
        options['texUvComponentIdx'] = self.texUvComponentIdx
        options['texScatterU'] = self.texScatterU
        options['texScatterV'] = self.texScatterV
        options['posX'] = self.posX
        options['posY'] = self.posY
        options['posZ'] = self.posZ
        options['normalsTab'] = str(self.normalsTab)
        options['normalAttrCompX'] = self.normalAttrCompX
        options['normalAttrCompY'] = self.normalAttrCompY
        options['normalAttrCompZ'] = self.normalAttrCompZ

        nrblendtools.clearErrors()
        nrblendimp.importNrFilesPreVs(paths, options)
        for e in nrblendtools.getErrors():
            self.report({'ERROR'}, e)
        return {'FINISHED'}