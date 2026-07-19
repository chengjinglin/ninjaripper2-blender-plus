"""
NR Viewer — Ninja Ripper 2 .nr 模型查看与转换工具
拖放 .nr 文件即可预览和导出
"""

import os
import sys
import struct
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import subprocess
import tempfile

sys.path.insert(0, os.path.dirname(__file__))
import nrfile
import nrtools

VERSION = "1.0.0"
WINDOW_TITLE = f"NR Viewer v{VERSION}"


def parse_nr(filepath):
    """Parse .nr file and extract mesh data"""
    nr = nrfile.NRFile()
    if not nr.parse(filepath):
        return None, nr.getErrorString()

    meshes = []
    for mesh_idx in range(nr.getMeshCount()):
        nrmesh = nr.getMesh(mesh_idx)
        for vert_set in range(2):
            vert = nrmesh.getVertexes(vert_set)
            vatrs = nrmesh.getVertexAttributes(vert_set)
            indx = nrmesh.getIndexes(vert_set)
            if not vert or not vatrs or not indx:
                continue
            if indx.getIndexTopology() != nrfile.IndexTopology.TriangleList:
                continue
            if indx.getIndexCount() == 0:
                continue

            vertex_data = vert.read()
            pos_attr = vatrs.getAttr(0)
            if not pos_attr:
                continue

            positions = nrtools.unpackVertexComponentAsList(vert, vertex_data, pos_attr)
            if positions is None:
                continue

            index_data = indx.read()
            faces = []
            for i in range(int(indx.getIndexCount() / 3)):
                p = struct.unpack_from("iii", index_data, 12 * i)
                faces.append(p)

            meshes.append({
                "idx": mesh_idx,
                "name": f"mesh_{mesh_idx}",
                "verts": len(positions),
                "faces": len(faces),
                "positions": [(v[0], v[1], v[2]) if len(v) >= 3 else (v[0], v[1], 0.0) for v in positions],
                "faces": faces,
            })
            break
    return meshes, None


def export_obj(meshes, outpath):
    """Export meshes to OBJ format"""
    vert_offset = 0
    with open(outpath, 'w', encoding='utf-8') as f:
        f.write("# NR Viewer Export\n")
        f.write("mtllib default.mtl\n\n")
        for m in meshes:
            f.write(f"o {m['name']}\n")
            for v in m['positions']:
                f.write(f"v {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
            f.write(f"usemtl default\n")
            f.write(f"s off\n")
            for face in m['faces']:
                f.write(f"f {face[0]+1+vert_offset} {face[1]+1+vert_offset} {face[2]+1+vert_offset}\n")
            vert_offset += m['verts']
    return True


def export_stl(meshes, outpath):
    """Export meshes to ASCII STL format"""
    with open(outpath, 'w', encoding='utf-8') as f:
        f.write("solid NR_Viewer_Export\n")
        for m in meshes:
            for face in m['faces']:
                v0, v1, v2 = m['positions'][face[0]], m['positions'][face[1]], m['positions'][face[2]]
                f.write(f"  facet normal 0 0 0\n")
                f.write(f"    outer loop\n")
                for v in (v0, v1, v2):
                    f.write(f"      vertex {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
                f.write(f"    endloop\n")
                f.write(f"  endfacet\n")
        f.write("endsolid NR_Viewer_Export\n")
    return True


def export_ply(meshes, outpath):
    """Export meshes to PLY format"""
    total_v = sum(m['verts'] for m in meshes)
    total_f = sum(m['faces'] for m in meshes)
    with open(outpath, 'w', encoding='utf-8') as f:
        f.write("ply\nformat ascii 1.0\n")
        f.write(f"element vertex {total_v}\n")
        f.write("property float x\nproperty float y\nproperty float z\n")
        f.write(f"element face {total_f}\n")
        f.write("property list uchar int vertex_indices\n")
        f.write("end_header\n")
        for m in meshes:
            for v in m['positions']:
                f.write(f"{v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
        vo = 0
        for m in meshes:
            for face in m['faces']:
                f.write(f"3 {face[0]+vo} {face[1]+vo} {face[2]+vo}\n")
            vo += m['verts']
    return True


class DropTarget:
    """Handle drag-and-drop on Windows"""
    def __init__(self, widget, callback):
        self.widget = widget
        self.callback = callback
        try:
            widget.drop_target_register("*")
            widget.dnd_bind("<<Drop>>", self._on_drop)
        except Exception:
            pass

    def _on_drop(self, event):
        files = self.widget.tk.splitlist(event.data)
        for f in files:
            if f.lower().endswith('.nr'):
                self.callback(f)


class NRViewer:
    def __init__(self, root, filepath=None):
        self.root = root
        self.root.title(WINDOW_TITLE)
        self.root.geometry("900x600")
        self.root.minsize(600, 400)
        self.meshes = []
        self.current_file = None

        self._build_ui()

        # Register drag-drop
        try:
            DropTarget(self.root, self.load_file)
        except Exception:
            pass

        if filepath and os.path.isfile(filepath):
            self.root.after(100, lambda: self.load_file(filepath))

    def _build_ui(self):
        # Menu
        menubar = tk.Menu(self.root)
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="打开 .nr 文件...", command=self.open_file, accelerator="Ctrl+O")
        file_menu.add_separator()
        file_menu.add_command(label="导出 OBJ...", command=lambda: self.export_as("obj"))
        file_menu.add_command(label="导出 STL...", command=lambda: self.export_as("stl"))
        file_menu.add_command(label="导出 PLY...", command=lambda: self.export_as("ply"))
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit)
        menubar.add_cascade(label="文件", menu=file_menu)

        view_menu = tk.Menu(menubar, tearoff=0)
        view_menu.add_command(label="在 3D 查看器中预览", command=self.preview_3d)
        menubar.add_cascade(label="查看", menu=view_menu)
        self.root.config(menu=menubar)
        self.root.bind("<Control-o>", lambda e: self.open_file())

        # Main layout
        top_frame = ttk.Frame(self.root, padding=10)
        top_frame.pack(fill=tk.X)

        # Drop zone
        self.drop_frame = ttk.LabelFrame(top_frame, text="拖放 .nr 文件到此处", padding=20)
        self.drop_frame.pack(fill=tk.X, pady=5)
        self.status_label = ttk.Label(self.drop_frame, text="等待导入 .nr 文件...", font=("", 11))
        self.status_label.pack()

        self.open_btn = ttk.Button(top_frame, text="选择 .nr 文件...", command=self.open_file)
        self.open_btn.pack(pady=5)

        # Info frame
        self.info_frame = ttk.LabelFrame(self.root, text="模型信息", padding=10)
        self.info_frame.pack(fill=tk.X, padx=10, pady=5)

        self.info_text = tk.Text(self.info_frame, height=5, wrap=tk.WORD, state=tk.DISABLED,
                                  font=("Consolas", 10), bg="#1e1e1e", fg="#d4d4d4")
        self.info_text.pack(fill=tk.X)

        # Mesh list
        list_frame = ttk.LabelFrame(self.root, text="网格列表", padding=5)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        self.tree = ttk.Treeview(list_frame, columns=("verts", "faces"), show="headings", height=8)
        self.tree.heading("#0", text="网格")
        self.tree.heading("verts", text="顶点数")
        self.tree.heading("faces", text="面数")
        self.tree.column("#0", width=200)
        self.tree.column("verts", width=100, anchor="center")
        self.tree.column("faces", width=100, anchor="center")
        self.tree.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)

        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Bottom buttons
        btn_frame = ttk.Frame(self.root, padding=10)
        btn_frame.pack(fill=tk.X)

        ttk.Button(btn_frame, text="3D 预览", command=self.preview_3d).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="导出 OBJ", command=lambda: self.export_as("obj")).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="导出 STL", command=lambda: self.export_as("stl")).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="导出 PLY", command=lambda: self.export_as("ply")).pack(side=tk.LEFT, padx=5)

    def load_file(self, filepath):
        if not os.path.isfile(filepath):
            return
        self.current_file = filepath
        self.status_label.config(text=f"正在解析: {os.path.basename(filepath)}...")
        self.root.update()

        meshes, error = parse_nr(filepath)
        if meshes is None:
            messagebox.showerror("解析失败", f"无法解析文件:\n{error}")
            self.status_label.config(text="解析失败")
            return

        self.meshes = meshes
        total_v = sum(m['verts'] for m in meshes)
        total_f = sum(m['faces'] for m in meshes)

        self.status_label.config(
            text=f"{os.path.basename(filepath)} — {len(meshes)} 个网格, {total_v} 顶点, {total_f} 面")

        # Update info
        self.info_text.config(state=tk.NORMAL)
        self.info_text.delete(1.0, tk.END)
        self.info_text.insert(tk.END,
            f"文件: {filepath}\n"
            f"网格数: {len(meshes)}\n"
            f"总顶点: {total_v:,}\n"
            f"总面数: {total_f:,}\n"
            f"模式: 本地空间 (T-pose)\n")
        self.info_text.config(state=tk.DISABLED)

        # Update tree
        self.tree.delete(*self.tree.get_children())
        for i, m in enumerate(meshes):
            self.tree.insert("", tk.END, iid=str(i), text=m['name'],
                            values=(f"{m['verts']:,}", f"{m['faces']:,}"))

        self.root.title(f"{WINDOW_TITLE} — {os.path.basename(filepath)}")

    def open_file(self):
        path = filedialog.askopenfilename(
            title="选择 Ninja Ripper 2 文件",
            filetypes=[("Ninja Ripper 2", "*.nr"), ("All files", "*.*")])
        if path:
            self.load_file(path)

    def export_as(self, fmt):
        if not self.meshes:
            messagebox.showwarning("无数据", "请先导入 .nr 文件")
            return

        path = filedialog.asksaveasfilename(
            title=f"导出为 {fmt.upper()}",
            defaultextension=f".{fmt}",
            filetypes=[(f"{fmt.upper()} files", f"*.{fmt}")])
        if not path:
            return

        try:
            exporters = {"obj": export_obj, "stl": export_stl, "ply": export_ply}
            exporters[fmt](self.meshes, path)
            messagebox.showinfo("导出成功", f"已导出到:\n{path}")
        except Exception as e:
            messagebox.showerror("导出失败", str(e))

    def preview_3d(self):
        """Export to temp OBJ and open in Windows 3D Viewer"""
        if not self.meshes:
            messagebox.showwarning("无数据", "请先导入 .nr 文件")
            return

        try:
            tmp = os.path.join(tempfile.gettempdir(), "nr_viewer_preview.obj")
            export_obj(self.meshes, tmp)
            os.startfile(tmp)
        except Exception as e:
            messagebox.showerror("预览失败", f"无法打开 3D 查看器:\n{e}\n\n请确保系统安装了 3D 查看器应用")


def main():
    filepath = sys.argv[1] if len(sys.argv) > 1 else None
    root = tk.Tk()
    app = NRViewer(root, filepath)
    root.mainloop()


if __name__ == "__main__":
    main()