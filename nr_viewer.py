import os, sys, struct, queue, threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import subprocess, tempfile

if getattr(sys, "frozen", False):
    sys.path.insert(0, sys._MEIPASS)
else:
    sys.path.insert(0, os.path.dirname(__file__))

import nrfile
import nrtools

VERSION = "1.0.4"

def parse_nr(filepath):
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
            if not vert or not vatrs or not indx: continue
            if indx.getIndexTopology() != nrfile.IndexTopology.TriangleList: continue
            if indx.getIndexCount() == 0: continue
            vd = vert.read()
            pa = vatrs.getAttr(0)
            if not pa: continue
            pos = nrtools.unpackVertexComponentAsList(vert, vd, pa)
            if pos is None: continue
            idata = indx.read()
            faces = [struct.unpack_from("iii", idata, 12*i) for i in range(int(indx.getIndexCount()/3))]
            meshes.append({"idx":mesh_idx,"name":f"mesh_{mesh_idx}","verts":len(pos),"faces":len(faces),
                "positions":[(v[0],v[1],v[2]) if len(v)>=3 else(v[0],v[1],0.0) for v in pos],"faces":faces})
            break
    return meshes, None

def export_obj(meshes, outpath):
    vo = 0
    with open(outpath,'w',encoding='utf-8') as f:
        f.write("# NR Viewer\nmtllib default.mtl\n\n")
        for m in meshes:
            f.write(f"o {m['name']}\n")
            for v in m['positions']: f.write(f"v {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
            f.write("usemtl default\ns off\n")
            for fc in m['faces']: f.write(f"f {fc[0]+1+vo} {fc[1]+1+vo} {fc[2]+1+vo}\n")
            vo+=m['verts']

def export_stl(meshes, outpath):
    with open(outpath,'w',encoding='utf-8') as f:
        f.write("solid NR_Viewer\n")
        for m in meshes:
            for fc in m['faces']:
                v0,v1,v2=m['positions'][fc[0]],m['positions'][fc[1]],m['positions'][fc[2]]
                f.write("  facet normal 0 0 0\n    outer loop\n")
                for v in(v0,v1,v2): f.write(f"      vertex {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
                f.write("    endloop\n  endfacet\n")
        f.write("endsolid NR_Viewer\n")

def export_ply(meshes, outpath):
    tv, tf = sum(m['verts'] for m in meshes), sum(m['faces'] for m in meshes)
    with open(outpath,'w',encoding='utf-8') as f:
        f.write(f"ply\nformat ascii 1.0\nelement vertex {tv}\nproperty float x\nproperty float y\nproperty float z\n")
        f.write(f"element face {tf}\nproperty list uchar int vertex_indices\nend_header\n")
        for m in meshes:
            for v in m['positions']: f.write(f"{v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
        vo=0
        for m in meshes:
            for fc in m['faces']: f.write(f"3 {fc[0]+vo} {fc[1]+vo} {fc[2]+vo}\n")
            vo+=m['verts']

class DropTarget:
    def __init__(self,widget,callback):
        self.widget=widget;self.callback=callback
        try:widget.drop_target_register("*");widget.dnd_bind("<<Drop>>",self._on_drop)
        except:pass
    def _on_drop(self,event):
        for f in self.widget.tk.splitlist(event.data):
            if f.lower().endswith('.nr'): self.callback(f)

class NRViewer:
    def __init__(self,root,filepath=None):
        self.root=root
        root.title(f"NR Viewer v{VERSION}")
        root.geometry("900x600")
        root.minsize(600,400)
        self.meshes=[]
        self.current_file=None
        self._parse_q=queue.Queue()
        self._parse_dots=0
        self._build_ui()
        try:DropTarget(self.root,self.load_file)
        except:pass
        if filepath and os.path.isfile(filepath):root.after(100,lambda:self.load_file(filepath))

    def _build_ui(self):
        mb=tk.Menu(self.root)
        fm=tk.Menu(mb,tearoff=0)
        fm.add_command(label="open .nr",command=self.open_file,accelerator="Ctrl+O")
        fm.add_separator()
        fm.add_command(label="export OBJ",command=lambda:self.export_as("obj"))
        fm.add_command(label="export STL",command=lambda:self.export_as("stl"))
        fm.add_command(label="export PLY",command=lambda:self.export_as("ply"))
        fm.add_separator()
        fm.add_command(label="exit",command=self.root.quit)
        mb.add_cascade(label="file",menu=fm)
        vm=tk.Menu(mb,tearoff=0)
        vm.add_command(label="3D Preview",command=self.preview_3d)
        mb.add_cascade(label="view",menu=vm)
        self.root.config(menu=mb)
        self.root.bind("<Control-o>",lambda e:self.open_file())

        tf=ttk.Frame(self.root,padding=10)
        tf.pack(fill=tk.X)
        self.df=ttk.LabelFrame(tf,text="Drag .nr file here",padding=20)
        self.df.pack(fill=tk.X,pady=5)
        self.sl=ttk.Label(self.df,text="Waiting for .nr file...",font=("",11))
        self.sl.pack()
        self.ob=ttk.Button(tf,text="Select .nr file...",command=self.open_file)
        self.ob.pack(pady=5)

        self.ifr=ttk.LabelFrame(self.root,text="Model Info",padding=10)
        self.ifr.pack(fill=tk.X,padx=10,pady=5)
        self.it=tk.Text(self.ifr,height=5,wrap=tk.WORD,state=tk.DISABLED,
                         font=("Consolas",10),bg="#1e1e1e",fg="#d4d4d4")
        self.it.pack(fill=tk.X)

        lf=ttk.LabelFrame(self.root,text="Mesh List",padding=5)
        lf.pack(fill=tk.BOTH,expand=True,padx=10,pady=5)
        self.tv=ttk.Treeview(lf,columns=("v","f"),show="headings",height=8)
        self.tv.heading("#0",text="Mesh");self.tv.heading("v",text="Verts");self.tv.heading("f",text="Faces")
        self.tv.column("#0",width=200);self.tv.column("v",width=100,anchor="center");self.tv.column("f",width=100,anchor="center")
        self.tv.pack(fill=tk.BOTH,expand=True,side=tk.LEFT)
        sb=ttk.Scrollbar(lf,orient=tk.VERTICAL,command=self.tv.yview)
        self.tv.configure(yscrollcommand=sb.set);sb.pack(side=tk.RIGHT,fill=tk.Y)

        bf=ttk.Frame(self.root,padding=10);bf.pack(fill=tk.X)
        ttk.Button(bf,text="3D Preview",command=self.preview_3d).pack(side=tk.LEFT,padx=5)
        ttk.Button(bf,text="Export OBJ",command=lambda:self.export_as("obj")).pack(side=tk.LEFT,padx=5)
        ttk.Button(bf,text="Export STL",command=lambda:self.export_as("stl")).pack(side=tk.LEFT,padx=5)
        ttk.Button(bf,text="Export PLY",command=lambda:self.export_as("ply")).pack(side=tk.LEFT,padx=5)

    def load_file(self,filepath):
        if not os.path.isfile(filepath):return
        self.current_file=filepath
        self.sl.config(text="Parsing: "+os.path.basename(filepath)+"...")
        self.ob.config(state=tk.DISABLED)

        def w():
            try:meshes,error=parse_nr(filepath)
            except Exception as e:meshes,error=None,str(e)
            self._parse_q.put((meshes,error,filepath))

        threading.Thread(target=w,daemon=True).start()
        self._parse_dots=0
        self.root.after(200,self._poll_parse)

    def _poll_parse(self):
        try:
            meshes,error,filepath=self._parse_q.get(block=False)
            self._parse_done(meshes,error,filepath)
            return
        except queue.Empty:
            self._parse_dots=(self._parse_dots+1)%4
            dots="."*(self._parse_dots+1)
            self.sl.config(text="Parsing: "+os.path.basename(self.current_file)+dots)
            self.root.after(200,self._poll_parse)

    def _parse_done(self,meshes,error,filepath):
        self.ob.config(state=tk.NORMAL)
        if meshes is None:
            self.sl.config(text="Parse failed: "+error)
            messagebox.showerror("Parse Error","Failed:\n"+error)
            return
        self.meshes=meshes
        tv=sum(m['verts'] for m in meshes);tf=sum(m['faces'] for m in meshes)
        self.sl.config(text=f"{os.path.basename(filepath)} - {len(meshes)} meshes, {tv:,} verts, {tf:,} faces")
        self.it.config(state=tk.NORMAL);self.it.delete(1.0,tk.END)
        self.it.insert(tk.END,f"File: {filepath}\nMeshes: {len(meshes)}\nVerts: {tv:,}\nFaces: {tf:,}\nMode: T-pose\n")
        self.it.config(state=tk.DISABLED)
        self.tv.delete(*self.tv.get_children())
        for i,m in enumerate(meshes):self.tv.insert("",tk.END,iid=str(i),text=m['name'],values=(f"{m['verts']:,}",f"{m['faces']:,}"))
        self.root.title(f"NR Viewer v{VERSION} - {os.path.basename(filepath)}")

    def open_file(self):
        p=filedialog.askopenfilename(title="Select .nr file",filetypes=[("Ninja Ripper 2","*.nr"),("All","*.*")])
        if p:self.load_file(p)

    def export_as(self,fmt):
        if not self.meshes:messagebox.showwarning("No Data","Please load a .nr file first");return
        p=filedialog.asksaveasfilename(title=f"Export {fmt.upper()}",defaultextension=f".{fmt}",filetypes=[(f"{fmt.upper()}","*.{fmt}")])
        if not p:return
        try:{"obj":export_obj,"stl":export_stl,"ply":export_ply}[fmt](self.meshes,p);messagebox.showinfo("OK","Exported to:\n"+p)
        except Exception as e:messagebox.showerror("Error",str(e))

    def preview_3d(self):
        if not self.meshes:messagebox.showwarning("No Data","Please load a .nr file first");return
        try:
            tmp=os.path.join(tempfile.gettempdir(),"nr_preview.obj");export_obj(self.meshes,tmp);os.startfile(tmp)
        except Exception as e:messagebox.showerror("Error",str(e))

def main():
    fp=sys.argv[1] if len(sys.argv)>1 else None
    root=tk.Tk();NRViewer(root,fp);root.mainloop()

if __name__=="__main__":main()