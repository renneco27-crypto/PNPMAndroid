---
name: ui-reconstruct
description: "Reconstruct any UI screenshot, multi-screen mockup, or UI motion/promo video (.mp4/.mov/.webm) into a smooth, interactive, pixel-accurate HTML/CSS/JS file using multi-screen dissection, Set-of-Mark + edge-line grids, 4x complex-shape coordinate extraction, native-fps video frame extraction + pixel geometry measurement + 50% opacity color-coded onion-skin verification (algorithm = knowledge only, never emits HTML/SVG), background Nano Banana picture & transparent logo recreation, and a mandatory final visual comparison pass."
version: 4.2.0
---

# UI Reconstruction Skill (`ui-reconstruct`)

Use this skill **only when invoked** for UI reconstruction, UI motion/video reconstruction, or fixing specific UI shapes/components from a screenshot or video.

## Mode Router
- **Image / Screenshot Mode (default below):** Single UI screenshot or multi-screen mockup (`.png`, `.jpg`, `.webp`). Uses `dissect_ui.py` + `extract_complex_shape.py` + `trace_curve_centerline.py`.
- **Video / Motion Mode (`references/video-reconstruct.md`):** Reference UI video or promo (`.mp4`, `.mov`, `.webm`). Read **[references/video-reconstruct.md](references/video-reconstruct.md)** and use `scripts/video_reconstruct.py` (`extract` → `strip` → `measure` → deterministic `window.renderFrame(f)` HTML → `onion` 50% opacity color-coded onion-skin verification).

**Scope Rule (Default = Targeted, Not Full-Image):**
- **By default, focus ONLY on the specific component, shape, section, or issue the user asked about** (e.g. a broken nav tab, a leaking card, a specific screen). Dissect/measure only that target, fix it cleanly, verify it, and **stop there**.
- **Only run the full multi-screen / entire-image reconstruction** if the user explicitly asks for the *entire image*, *all screens*, or *"pixel by pixel"* (or similar).

**Locked Rule:** The algorithm **never** emits HTML, **never** pastes traced SVG paths into HTML, and **never** overwrites the LLM's code. It ONLY gives the LLM ground-truth knowledge and starting coordinates (`dissect_ui.py` + `extract_complex_shape.py` JSON). The LLM writes 100% of the smooth, interactive HTML/CSS/JS directly.

**Workspace tools location:** `c:\Users\yuze2\Documents\antigravity\miamico`

---

## 5-Step Workflow

### Step 1 — Multi-Screen Dissection & Set-of-Mark Grid (`dissect_ui.py`)
Run `dissect_ui.py` to split multi-screen mockups into panels, draw **2x-scaled coordinate grids with pixel rulers, cyan/magenta edge lines (`y=`, `x=`), and yellow numbered Set-of-Mark widget boxes (`#0`, `#1`, `#2*`...) so nothing is forgotten**, extract the exact hex palette, estimate typography, and crop photographic/glass regions:

```powershell
python "c:\Users\yuze2\Documents\antigravity\miamico\dissect_ui.py" "<image_path>" -o "<work_dir>"
```

Read `<work_dir>/dissection.json` and inspect `<work_dir>/panels/panel_*_grid.png` via `read_file`.

---

### Step 1b — Recreate Pictures & Unsupplied Brand Logos in the Background with Nano Banana (`image-generator`)
1. **Photos / Illustrations:** If `dissection.json` `assets[]` or the panel images contain a photograph or illustration (hero banner, photo card, avatar), launch `invoke_subagent(TypeName="image-generator", Role="Nano Banana Asset Recreator", Prompt=...)` in the **background** to recreate the full, clean, text-free picture.
2. **Brand Logos:** Check whether the screenshot contains a brand logo and whether the user provided the logo file.
   - If the user **did NOT** supply the logo file, also launch `invoke_subagent(TypeName="image-generator", Role="Nano Banana Logo Recreator", Prompt=...)` in the background to recreate the logo mark on a clean solid flat background (`#ffffff` or `#000000`), then strip that solid background to a **transparent PNG** (alpha cutout) and embed it as `<img>` in the HTML.
   - If the user supplied the logo file, use it directly.
3. **Do not block** — continue immediately to Steps 2–4 and swap in the generated assets when ready.

---

### Step 2 — Extract Exact Coordinates of Complex Shapes (`extract_complex_shape.py` & `trace_curve_centerline.py`), Then Discard Fuzzy Traces
For any complex curved shape marked `*` (`is_complex: true`) on the Set-of-Mark grid (curved folder-tab nav bars, folder-tab card tops, wavy headers, custom badges):

```powershell
python "c:\Users\yuze2\Documents\antigravity\miamico\extract_complex_shape.py" "<work_dir>/panels/panel_0.png" <x> <y> <w> <h> --scale 4
```

**For glowing neon lines, flames, waves, or stylized colored strokes** (where filled-region tracing splits or misses thin glowing curves), run `trace_curve_centerline.py` to skeletonize the exact stroke centerline, prune spurs, plot a green verification overlay (`curve_trace_plot.png`), and output normalized viewBox coordinates + Catmull-Rom cubic Bézier anchor knowledge (`curve_trace.json`):

```powershell
python "c:\Users\yuze2\Documents\antigravity\miamico\trace_curve_centerline.py" "<work_dir>/panels/panel_0.png" --roi <x> <y> <w> <h> --viewbox 1440 900 --color red -o "<work_dir>/curve_trace"
```

Read the JSON output (`bbox`, `paths[].bbox`, `paths[].key_anchors`, `paths[].contains`, or `curve_trace.json` `paths[].points`) and inspect `curve_trace_plot.png` via `read_file`.
- **CRITICAL:** Do **NOT** paste raw fuzzy `vtracer` `<path>` strings into the final HTML.
- Use the extracted coordinates, `key_anchors`, and plotted centerline anchors as ground-truth knowledge to hand-craft a **razor-sharp, smooth cubic Bézier** (`M ... C ... Z`) or CSS shape at those exact coordinates.

---

### Step 3 — LLM Writes 100% of the Smooth, Interactive HTML/CSS/JS
Write `<work_dir>/output.html` directly (real interactive HTML, NOT a static SVG):
1. **Exact Dimensions & Palette:** Pin each screen/panel to its exact `(x, y, w, h)` and `#rrggbb` tokens from `dissection.json`.
2. **Smooth Curves:** Hand-craft minimal, smooth Bézier `<path>`s for curved folder tabs, wavy headers, and card notches using the exact pixel coordinates from Step 2.
3. **Interactive Controls:** Use real `<input>` fields, clickable pill toggles, toggleable checkboxes/to-do rows, clickable buttons with hover/active transitions, and interactive bottom nav tabs.
4. **Checklist Audit:** Cross-check every numbered Set-of-Mark widget (`#0..#N`) so zero shapes, icons, borders, or chevrons are missed.

---

### Step 4 — Mandatory Automatic Visual Comparison & 50% Onion-Skin Self-Fix Pass (Only When This Skill Is Invoked)
Before presenting `output.html` to the user, **automatically** run a visual QA pass (scoped strictly to `ui-reconstruct` invocations):
1. **Render & Generate 50% Opacity Color-Coded Onion-Skin Overlay:** Screenshot `<work_dir>/output.html` at the exact reference dimensions via headless Edge/Chromium (`channel="msedge"`), then composite a **side-by-side (`REF | HTML | 50% ONION`)** image (`Red = Reference`, `Cyan = HTML`, `Black = Exact Pixel Match`) so every shifted card, font size mismatch, or missing border jumps out immediately.
2. **Inspect BOTH Raw & Onion-Skin Views (`read_file`):**
   - **Zoom into both raw and onion views** for 3D shaded objects, curves, and complex backgrounds (use Three.js/WebGL for real 3D shaded objects, and copy/embed the original image plate into `assets/` for photoreal/overly complex crowds or photography).
   - **Section Transitions & Folder-Tab Caps:** Verify curved transitions between adjacent sections match the reference without dropping either layer.
   - **Leaking / Overflowing Divs:** Ensure no card uses negative margins or heights that poke into a hero or parent container.
   - **Icon & Logo Fidelity:** Compare every icon and verify brand logos use transparent PNGs (or user-provided logos).
3. **Swap in Nano Banana Assets:** Embed any completed background `image-generator` picture/logo before finishing.
4. Only deliver `output.html` once the side-by-side + 50% onion-skin check passes cleanly.
