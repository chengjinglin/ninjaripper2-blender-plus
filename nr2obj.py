#!/usr/bin/env python3
"""
nr2obj — Ninja Ripper 2 .nr to .obj converter
Usage: python nr2obj.py <input.nr> [output.obj] [--world | --tpose]
"""

import os
import sys
import struct
import argparse

sys.path.insert(0, os.path.dirname(__file__))
import nrfile
import nrtools
import nrdump

def conv_nr_to_obj(nr_path, obj_path, use_world=False, proj_params=None):
    nr = nrfile.NRFile()
    if not nr.parse(nr_path):
        print(f"Error: failed to parse {nr_path}: {nr.getErrorString()}")
        return False

    # Setup projection matrix for world space
    proj_mat = None
    inv_proj = None
    if use_world:
        if proj_params:
            proj_mat = nrtools.stringToMat44(proj_params)
        else:
            proj_mat = nrtools.perspMatFovLH(45.0, 1920.0, 1080.0, 0.01, 1000.0)
        inv_proj = nrtools.matrixinvert(proj_mat)
        if inv_proj is None:
            print("Error: cannot invert projection matrix")
            return False

    mesh_count = nr.getMeshCount()
    print(f"Parsed {nr_path}: {mesh_count} mesh(es)")

    all_verts = []
    all_uvs = []
    all_normals = []
    all_faces = []
    vert_offset = 0

    for mesh_idx in range(mesh_count):
        nrmesh = nr.getMesh(mesh_idx)

        for vert_idx in range(2):  # 0=postVS, 1=preVS
            vert = nrmesh.getVertexes(vert_idx)
            vatrs = nrmesh.getVertexAttributes(vert_idx)
            indx = nrmesh.getIndexes(vert_idx)

            if not vert or not vatrs or not indx:
                continue

            # Only triangle list
            topology = indx.getIndexTopology()
            if topology != nrfile.IndexTopology.TriangleList:
                print(f"  Mesh {mesh_idx} vert {vert_idx}: skip, not triangle")
                continue

            if indx.getIndexCount() == 0:
                continue

            vertex_data = vert.read()
            pos_attr = vatrs.getAttr(0)

            if use_world and vert_idx == 0 and pos_attr and pos_attr.compCount == 4:
                positions = nrtools.restorePositionAsList(vert, vertex_data, pos_attr, proj_mat)
            else:
                positions = nrtools.unpackVertexComponentAsList(vert, vertex_data, pos_attr) if pos_attr else None

            if positions is None:
                continue

            # Faces
            index_data = indx.read()
            faces = []
            for idx in range(int(indx.getIndexCount() / 3)):
                p = struct.unpack_from("iii", index_data, 12 * idx)
                faces.append((p[0] + vert_offset, p[1] + vert_offset, p[2] + vert_offset))

            # UVs
            tc_list = vatrs.findSemantic("TEXCOORD")
            uvs = None
            if tc_list:
                tc = tc_list[0]
                raw_uv = nrtools.unpackVertexComponentAsList(vert, vertex_data, tc)
                if raw_uv:
                    uvs = nrtools.extractComponentsAsList(raw_uv, [0, 1])

            # Normals
            n_list = vatrs.findSemantic("NORMAL")
            normals = None
            if n_list and n_list[0].compCount == 3:
                normals = nrtools.unpackVertexComponentAsList(vert, vertex_data, n_list[0])

            vert_count = len(positions)
            for v in positions:
                all_verts.append(v)

            if uvs:
                for uv in uvs:
                    all_uvs.append((uv[0], 1.0 - uv[1]))
            else:
                all_uvs.extend([(0.0, 0.0)] * vert_count)

            if normals:
                for n in normals:
                    all_normals.append(n)
            else:
                all_normals.extend([(0.0, 0.0, 0.0)] * vert_count)

            all_faces.extend(faces)
            vert_offset += vert_count
            break  # Only use first valid vertex set per mesh

    if not all_verts:
        print("No valid geometry found!")
        return False

    # Write OBJ
    with open(obj_path, 'w', encoding='utf-8') as f:
        f.write(f"# Converted from: {os.path.basename(nr_path)}\n")
        f.write(f"# Vertices: {len(all_verts)}  Faces: {len(all_faces)}\n")
        f.write(f"# Mode: {'World Space' if use_world else 'Local Space (T-pose)'}\n")
        f.write("mtllib default.mtl\n")
        f.write("usemtl default\n\n")

        for v in all_verts:
            if len(v) >= 3:
                f.write(f"v {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
            elif len(v) == 2:
                f.write(f"v {v[0]:.6f} {v[1]:.6f} 0.0\n")

        f.write("\n")
        for uv in all_uvs:
            f.write(f"vt {uv[0]:.6f} {uv[1]:.6f}\n")

        f.write("\n")
        for n in all_normals:
            if len(n) >= 3:
                f.write(f"vn {n[0]:.6f} {n[1]:.6f} {n[2]:.6f}\n")

        f.write("\n")
        for face in all_faces:
            f.write(f"f {face[0]+1}/{face[0]+1}/{face[0]+1} "
                    f"{face[1]+1}/{face[1]+1}/{face[1]+1} "
                    f"{face[2]+1}/{face[2]+1}/{face[2]+1}\n")

    print(f"Exported: {obj_path}")
    print(f"  Vertices: {len(all_verts)}")
    print(f"  Faces: {len(all_faces)}")
    return True


def main():
    parser = argparse.ArgumentParser(description="Ninja Ripper 2 .nr to .obj converter")
    parser.add_argument("input", help="Input .nr file or directory")
    parser.add_argument("output", nargs="?", help="Output .obj file")
    parser.add_argument("--world", action="store_true", help="World space mode (needs projection)")
    parser.add_argument("--tpose", action="store_true", help="Local space T-pose (default)")
    parser.add_argument("--fov", type=float, default=45.0, help="FOV for world space (default: 45)")
    parser.add_argument("--width", type=float, default=1920.0, help="Screen width (default: 1920)")
    parser.add_argument("--height", type=float, default=1080.0, help="Screen height (default: 1080)")
    args = parser.parse_args()

    input_path = args.input

    if os.path.isdir(input_path):
        files = [os.path.join(input_path, f) for f in os.listdir(input_path) if f.endswith('.nr')]
        if not files:
            print("No .nr files found in directory")
            return
        for f in sorted(files):
            out = os.path.splitext(f)[0] + ".obj"
            conv_nr_to_obj(f, out, use_world=args.world)
    else:
        out = args.output or os.path.splitext(input_path)[0] + ".obj"
        conv_nr_to_obj(input_path, out, use_world=args.world)


if __name__ == "__main__":
    main()