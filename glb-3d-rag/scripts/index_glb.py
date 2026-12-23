import argparse
import json
import os
import struct
import numpy as np
import trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def read_glb_header(path: str) -> dict:
    with open(path, "rb") as f:
        magic, version, length = struct.unpack("<4sII", f.read(12))
        if magic != b"glTF":
            return {"format": "non-glb", "size_bytes": os.path.getsize(path)}
        jlen, _ = struct.unpack("<I4s", f.read(8))
        gltf = json.loads(f.read(jlen).decode("utf-8"))
    return {
        "format": "glb",
        "version": version,
        "size_bytes": length,
        "nodes": len(gltf.get("nodes", [])),
        "meshes": len(gltf.get("meshes", [])),
        "materials": len(gltf.get("materials", [])),
        "textures": len(gltf.get("textures", [])),
        "images": len(gltf.get("images", [])),
        "extensionsUsed": gltf.get("extensionsUsed", []),
        "extensionsRequired": gltf.get("extensionsRequired", []),
        "primitives": [
            {
                "mesh": mi,
                "prim": pi,
                "attributes": list(p.get("attributes", {}).keys()),
                "material": p.get("material"),
            }
            for mi, m in enumerate(gltf.get("meshes", []))
            for pi, p in enumerate(m.get("primitives", []))
        ],
    }


def main():
    parser = argparse.ArgumentParser(description="Generate a low-token 3D-RAG manifest and gridded ortho preview for a GLB/glTF asset.")
    parser.add_argument("input", help="Path to .glb or .gltf file")
    parser.add_argument("--out-dir", default=None, help="Output directory (defaults to input file directory)")
    parser.add_argument("--max-points", type=int, default=80000, help="Max vertices to plot in ortho preview")
    args = parser.parse_args()

    in_path = os.path.abspath(args.input)
    out_dir = os.path.abspath(args.out_dir) if args.out_dir else os.path.dirname(in_path)
    os.makedirs(out_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(in_path))[0]

    header = read_glb_header(in_path)
    loaded = trimesh.load(in_path)
    mesh = loaded.to_mesh() if isinstance(loaded, trimesh.Scene) else loaded
    verts = np.asarray(mesh.vertices)
    faces = np.asarray(mesh.faces)

    vmin = verts.min(axis=0).tolist()
    vmax = verts.max(axis=0).tolist()
    ext = (verts.max(axis=0) - verts.min(axis=0)).tolist()

    meta = {
        "file": in_path,
        "header": header,
        "vertices": int(len(verts)),
        "faces": int(len(faces)),
        "bounds_min": [round(x, 6) for x in vmin],
        "bounds_max": [round(x, 6) for x in vmax],
        "extents": [round(x, 6) for x in ext],
        "has_uv": bool(hasattr(mesh.visual, "uv") and mesh.visual.uv is not None),
        "thin_axis": ["X", "Y", "Z"][int(np.argmin(ext))],
    }

    meta_path = os.path.join(out_dir, f"{stem}_meta.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)

    # Subsample for fast crisp ortho scatter
    if len(verts) > args.max_points:
        idx = np.random.RandomState(42).choice(len(verts), args.max_points, replace=False)
        v = verts[idx]
    else:
        v = verts

    fig, axes = plt.subplots(1, 2, figsize=(13, 6.5))

    axes[0].scatter(v[:, 0], -v[:, 2], s=0.25, c="#1f2937", alpha=0.65)
    axes[0].set_aspect("equal")
    axes[0].set_title("Top-Down (X vs -Z, glTF Y-up)")
    axes[0].set_xlabel("X")
    axes[0].set_ylabel("-Z")
    axes[0].grid(True, color="#ef4444", alpha=0.3, linewidth=0.6)

    axes[1].scatter(v[:, 0], v[:, 1], s=0.25, c="#1f2937", alpha=0.65)
    axes[1].set_aspect("equal")
    axes[1].set_title("Front (X vs Y)")
    axes[1].set_xlabel("X")
    axes[1].set_ylabel("Y")
    axes[1].grid(True, color="#3b82f6", alpha=0.3, linewidth=0.6)

    ortho_path = os.path.join(out_dir, f"{stem}_ortho.png")
    plt.tight_layout()
    plt.savefig(ortho_path, dpi=150, facecolor="white")
    plt.close(fig)

    print(f"META:  {meta_path}")
    print(f"ORTHO: {ortho_path}")


if __name__ == "__main__":
    main()
