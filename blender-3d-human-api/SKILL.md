---
name: blender-3d-human-api
description: Workflow for 3D modeling, Blender MCP, and 3D asset sourcing without API keys. Uses Poly Haven (free CC0, no key) and Blender Python (bpy) directly; for Sketchfab, Poly Pizza, Meshy, Tripo, Hyper3D Rodin, Hunyuan 3D, or fal.ai, asks the user first and treats the user as the "human API" to fetch or generate assets from the website.
---

# Blender & 3D Asset Sourcing (Human-as-API)

When working on any 3D / Blender task where external 3D models, textures, HDRIs, or AI-generated 3D meshes would help:

## 1. Never Fail or Demand API Keys
The user does **not** have API keys configured in Blender MCP for:
- **Asset Libraries:** Sketchfab, Poly Pizza
- **AI 3D Generation:** Hyper3D Rodin, Tencent Hunyuan 3D, Tripo, Meshy
- **3D Blockout to Video:** fal.ai / Nano Banana

Do **not** call paid/key-gated MCP tools expecting them to work, and do **not** ask the user to buy or paste API keys.

## 2. What Works Without API Keys
1. **Poly Haven** (`polyhaven.com`) — Free CC0 HDRIs, PBR textures, and models (no API key needed).
2. **Blender Python (`bpy`)** — Procedural geometry, modifiers, materials/nodes, lighting, cameras, animation, and scene assembly directly via `execute_blender_code`.
3. **Local files** — `.glb`, `.gltf`, `.fbx`, `.obj`, `.blend`, or image textures already on disk (use `glb-3d-rag` if inspecting/optimizing `.glb`/`.gltf` files).
4. **Local Blender Reference Library** — Specialist Blender guides are stored locally (zero per-turn token cost) at `references/blender-skills/` inside this skill folder. When doing complex modeling, hard-surface, rigging, shading, lighting, or style-specific work, inspect `references/blender-skills/.claude/skills/` (starting with `blender-director` or the relevant specialist `SKILL.md`) before writing `bpy` scripts.

## 3. Human-as-API Protocol (Ask First!)
Whenever a task would benefit from a complex 3D mesh, character, prop, or AI-generated model that you cannot cleanly build procedurally in `bpy` or pull from Poly Haven:

1. **Ask the user first** if they want to grab/generate it from a website (or if they'd rather have you build a simpler procedural version in Blender).
2. **Give them a ready-to-copy request** depending on what's best:
   - **Free model search (Sketchfab / Poly Pizza):** Give the exact search keywords, preferred format (`.glb` or `.fbx`), and license filter (e.g., Creative Commons / Free downloadable).
   - **AI 3D generation (Meshy / Tripo / Hyper3D Rodin / Hunyuan 3D):** Give the exact **text prompt** (and style/polycount notes) or **reference image** description so they can paste it into the website and download the `.glb` / `.fbx`.
   - **Texture / Image generation (fal.ai / Nano Banana / web):** Give the exact prompt and resolution/aspect ratio.
3. **Tell them where to drop it:** Ask them to either:
   - Import it into the open Blender scene (`File → Import → glTF 2.0 (.glb/.gltf)`), **or**
   - Reply with the downloaded file path (e.g. `C:\Users\yuze2\Downloads\model.glb`) so you can import, scale, position, shade, and light it via `bpy`.
