import argparse
import os
import numpy as np
import trimesh
from PIL import Image


def parse_hex_color(hex_str: str) -> list[int]:
    s = hex_str.lstrip("#")
    if len(s) == 6:
        return [int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255]
    if len(s) == 8:
        return [int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), int(s[6:8], 16)]
    raise ValueError(f"Invalid hex color: {hex_str}")


def main():
    parser = argparse.ArgumentParser(description="Color or texture a GLB/glTF mesh (solid PBR, planar texture projection, or xatlas auto-UV).")
    parser.add_argument("input", help="Input .glb/.gltf path")
    parser.add_argument("output", help="Output .glb path")
    parser.add_argument("--color", help="Solid hex color, e.g. '#1848AE'")
    parser.add_argument("--texture", help="2D PNG/JPG texture path to project or apply")
    parser.add_argument("--mode", choices=["planar-xz", "planar-xy", "xatlas", "keep-uv"], default="planar-xz",
                        help="UV generation mode when --texture is provided")
    parser.add_argument("--rotate-deg", type=float, default=0.0, help="Clockwise rotation in degrees for planar projection")
    parser.add_argument("--roughness", type=float, default=0.45, help="PBR roughnessFactor (0..1)")
    parser.add_argument("--metallic", type=float, default=0.0, help="PBR metallicFactor (0..1)")
    args = parser.parse_args()

    loaded = trimesh.load(args.input)
    mesh = loaded.to_mesh() if isinstance(loaded, trimesh.Scene) else loaded
    verts = np.asarray(mesh.vertices)

    if args.texture:
        tex = Image.open(args.texture).convert("RGB")
        if args.mode == "keep-uv":
            if not hasattr(mesh.visual, "uv") or mesh.visual.uv is None:
                raise RuntimeError("Mesh has no existing UVs; use --mode planar-xz, planar-xy, or xatlas")
            uv_trimesh = np.asarray(mesh.visual.uv, dtype=np.float32)
        elif args.mode == "xatlas":
            import xatlas
            vmapping, indices, uvs = xatlas.parametrize(verts.astype(np.float32), np.asarray(mesh.faces, dtype=np.uint32))
            mesh = trimesh.Trimesh(vertices=verts[vmapping], faces=indices, process=False)
            uv_trimesh = np.column_stack([uvs[:, 0], 1.0 - uvs[:, 1]]).astype(np.float32)
        else:
            x = verts[:, 0]
            y = -verts[:, 2] if args.mode == "planar-xz" else verts[:, 1]
            rad = np.radians(args.rotate_deg)
            ca, sa = np.cos(rad), np.sin(rad)
            rx = x * ca + y * sa
            ry = -x * sa + y * ca
            u = (rx - rx.min()) / max(rx.max() - rx.min(), 1e-8)
            v_img = 1.0 - (ry - ry.min()) / max(ry.max() - ry.min(), 1e-8)
            uv_trimesh = np.column_stack([np.clip(u, 0.001, 0.999), 1.0 - np.clip(v_img, 0.001, 0.999)]).astype(np.float32)

        mat = trimesh.visual.material.PBRMaterial(
            name="TexturedPBR",
            baseColorTexture=tex,
            baseColorFactor=[255, 255, 255, 255],
            metallicFactor=args.metallic,
            roughnessFactor=args.roughness,
        )
        mesh.visual = trimesh.visual.TextureVisuals(uv=uv_trimesh, material=mat)
    elif args.color:
        rgba = parse_hex_color(args.color)
        mat = trimesh.visual.material.PBRMaterial(
            name="SolidPBR",
            baseColorFactor=rgba,
            metallicFactor=args.metallic,
            roughnessFactor=args.roughness,
        )
        mesh.visual = trimesh.visual.TextureVisuals(material=mat)
    else:
        raise ValueError("Provide either --color '#RRGGBB' or --texture path.png")

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    mesh.export(args.output, file_type="glb")
    print(f"Exported: {os.path.abspath(args.output)} ({os.path.getsize(args.output):,} bytes)")


if __name__ == "__main__":
    main()
