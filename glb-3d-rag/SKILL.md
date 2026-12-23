---
name: glb-3d-rag
description: >-
  Low-token 3D GLB/glTF inspection, asset-manifest ("3D RAG") indexing, UV texturing,
  material swapping, and optimization using gltf-transform CLI, trimesh, and pygltflib.
  Use whenever inspecting, coloring, retexturing, UV-mapping, compressing, or debugging
  .glb/.gltf 3D assets without wasting context tokens.
---

# GLB / glTF 3D-RAG & Texturing Skill

Avoid trial-and-error token waste on binary 3D files by indexing any `.glb`/`.gltf` into a tiny **3D-RAG bundle** (`<name>_meta.json` + `<name>_ortho.png`) first, then editing UVs/materials/compression deterministically.

## 1. One-Shot 3D-RAG Indexing (Run First)

Before writing any custom 3D code, run the bundled indexer script on the target `.glb`:

```powershell
python "C:\Users\yuze2\.gemini\config\skills\glb-3d-rag\scripts\index_glb.py" "<path\to\model.glb>" --out-dir "<output_dir>"
```

This produces two tiny files (~2 KB JSON + 1 PNG):
1. **`<name>_meta.json`** — vertex/face counts, bounding box (`min`/`max`/`extents`), node transforms, primitive attributes (`POSITION`, `NORMAL`, `TEXCOORD_0`, `COLOR_0`), materials, embedded textures, and extensions (`KHR_mesh_quantization`, `KHR_draco_mesh_compression`, etc.).
2. **`<name>_ortho.png`** — orthographic Top-Down (`X` vs `-Z`) and Front (`X` vs `Y`) projections with coordinate grid ticks so you can read exact landmark coordinates in one glance.

## 2. Fast CLI Operations (`gltf-transform`)

`@gltf-transform/cli` is installed globally. Use it for inspection, compression, and cleanup:

```powershell
# Full tabular report of scenes, meshes, materials, textures, and memory
gltf-transform inspect model.glb

# Optimize (prune unused data, weld vertices, dedup, quantize, compress)
gltf-transform optimize input.glb output.glb

# Draco or Meshopt geometry compression
gltf-transform draco input.glb output.glb
gltf-transform meshopt input.glb output.glb

# Resize embedded textures (e.g. cap at 2048x2048) or convert to WebP
gltf-transform resize input.glb output.glb --width 2048 --height 2048
gltf-transform webp input.glb output.glb
```

## 3. Coloring / Retexturing a GLB (`color_glb.py`, `xatlas`, `trimesh`, `pygltflib`)

Use the bundled CLI helper for one-command coloring, planar projection, or automatic `xatlas` UV unwrapping:

```powershell
# Solid PBR color
python "C:\Users\yuze2\.gemini\config\skills\glb-3d-rag\scripts\color_glb.py" in.glb out.glb --color "#1848AE" --roughness 0.45

# Top-down planar texture projection (e.g. maps, logos, signs)
python "C:\Users\yuze2\.gemini\config\skills\glb-3d-rag\scripts\color_glb.py" in.glb out.glb --texture flag.png --mode planar-xz --rotate-deg 34

# Automatic UV unwrapping for arbitrary 3D meshes (via xatlas)
python "C:\Users\yuze2\.gemini\config\skills\glb-3d-rag\scripts\color_glb.py" in.glb out.glb --texture paint.png --mode xatlas

# Swap texture while preserving existing UVs
python "C:\Users\yuze2\.gemini\config\skills\glb-3d-rag\scripts\color_glb.py" in.glb out.glb --texture new_albedo.png --mode keep-uv
```

### Custom Python UV Mapping (`trimesh` + `PIL`)
When you need exact landmark alignment (e.g. matching a reference image):

```python
import numpy as np
import trimesh
from PIL import Image

scene = trimesh.load("input.glb")
mesh = scene.to_mesh() if isinstance(scene, trimesh.Scene) else scene
verts = np.asarray(mesh.vertices)

# Compute u, v_img in [0, 1] where v_img=0 is TOP of the texture PNG
# CRITICAL: trimesh TextureVisuals expects bottom-left origin (v_trimesh = 1 - v_img)
# and flips it back to glTF top-left origin on export.
uv_trimesh = np.column_stack([u, 1.0 - v_img]).astype(np.float32)

tex = Image.open("texture.png").convert("RGB")
mat = trimesh.visual.material.PBRMaterial(
    name="CustomPBR",
    baseColorTexture=tex,
    baseColorFactor=[255, 255, 255, 255],
    metallicFactor=0.0,
    roughnessFactor=0.45,
)
mesh.visual = trimesh.visual.TextureVisuals(uv=uv_trimesh, material=mat)
mesh.export("output.glb", file_type="glb")
```

## 4. Mandatory UV Orientation Verification

Never assume V-axis orientation succeeded blindly. After exporting, verify two opposite extreme vertices directly from the raw GLB binary (`TEXCOORD_0` + embedded image buffer):
- In glTF 2.0, `UV (0, 0)` is **top-left** of the PNG and `UV (1, 1)` is **bottom-right**.
- Sample `img[int(v * (H - 1)), int(u * (W - 1))]` at known extreme vertices (e.g. `argmin(Z)` vs `argmax(Z)`) and confirm the RGB values match the expected regions.
