# Video-to-HTML Frame-by-Frame Reconstruction (`video_reconstruct.py`)

Part of `/ui-reconstruct` (**Video Mode**). Use whenever the user provides a reference video (`.mp4`, `.mov`, `.webm`) and wants a pixel-accurate, frame-by-frame interactive HTML/CSS/JS recreation, a frame-tracking JSON, or a motion-design study.

**Locked Rule (same as Image Mode):** `video_reconstruct.py` **never** emits HTML or SVG. It gives the LLM ground-truth frames, pixel bounding boxes, smooth Bezier curve sample points, and **50% opacity color-coded onion-skin verification sheets** (`Red = Reference`, `Cyan = HTML`, `Black = Exact Pixel Match`). The LLM writes 100% of the deterministic, interactive HTML/CSS/JS directly.

**Script path:**
```text
C:\Users\yuze2\.gemini\config\skills\ui-reconstruct\scripts\video_reconstruct.py
```

---

## 5-Step Video Reconstruction Workflow

### Step 1 — Extract Native Frames, Overview Contact Sheets & Auto-Detected Cuts
```powershell
python "C:\Users\yuze2\.gemini\config\skills\ui-reconstruct\scripts\video_reconstruct.py" extract "<video.mp4>" -o "<work_dir>" --overview-fps 5
```
- Read `<work_dir>/video_manifest.json` (`width`, `height`, `fps`, `totalFrames`, `suggestedSceneTransitions`).
- Inspect `<work_dir>/sheets/overview_sheet_*.png` via `read_file` to map every scene, layout push, single-surface morph, collapse, and cross-scene icon handoff.

---

### Step 2 — Zoom Into High-Frequency Transition Strips (30 fps) & Both-Skin Inspection
Never guess how a morph, collapse, waveform, 3D shader, or scene fade behaves from a 5 fps overview sheet. Cut native-fps strips and **zoom into BOTH the raw reference frame AND the onion-skin overlay** (`--crop` / full-res frame read) for every hero object and critical transition:
```powershell
python "C:\Users\yuze2\.gemini\config\skills\ui-reconstruct\scripts\video_reconstruct.py" strip "<work_dir>" --start 376 --end 398 --step 2 --name s3_to_s4
```
For waveforms, cursors, 3D objects, or micro-icons, pass `--crop x0,y0,x1,y1` to zoom in cleanly:
```powershell
python "C:\Users\yuze2\.gemini\config\skills\ui-reconstruct\scripts\video_reconstruct.py" strip "<work_dir>" --start 400 --end 528 --step 8 --name stereo_wave --crop 0,280,640,330
```
Inspect every zoomed strip via `read_file` to determine the true rendering medium:
- **3D Shaded / Glossy Objects** (e.g., glass/metallic trefoil knots, 3D spheres, lit extrusions): Never fake with flat 2D strokes — render with **Three.js / WebGL** (`MeshPhysicalMaterial`, clearcoat, studio directional + rim lighting).
- **Photoreal / Overly Complex Scenes** (e.g., live crowds, bands on stage, real photography, complex environments that CSS/SVG cannot faithfully recreate): **Copy the native reference frame (or cropped image) into `<study>/assets/` and composite it directly in the HTML** behind the crisp recreated UI/typography overlays. Never replace a real crowd/photo with an empty gradient.

---

### Step 3 — Measure Exact Pixel Geometry, Cursor Sizes & Smooth Bezier Curves
Never eyeball element widths, heights, Y-push offsets, cursor sizes, or curved trajectories. Measure them directly from the native PNGs:
```powershell
python "C:\Users\yuze2\.gemini\config\skills\ui-reconstruct\scripts\video_reconstruct.py" measure "<work_dir>" `
  --frames 12,30,60,102,134,220,264,564,586,660,780 `
  --diff 98,90 --diff 594,586 `
  --track-dark 390,536,2,95,95,545,265
```
- `--frames`: measures exact horizontal/vertical bands (`x0, y0, x1, y1, w, h, cx, cy`) per frame (supports `--bg white` or `--bg dark`).
- `--diff f_cur,f_clean`: subtracts two frames to measure the exact `w × h` of an added element (like a mouse pointer that changes size between scenes!).
- `--track-dark start,end,step,x0,y0,x1,y1`: extracts the exact 2-frame `(frame, cx, cy)` curve array for moving dark elements (pucks, dots, icons) so curved Bezier paths never kink or stop robotically.

Read `<work_dir>/measurements.json` before writing a single line of HTML.

---

### Step 4 — Author Deterministic Frame-Driven HTML (`window.renderFrame(f)`) + Tracking JSON
**Anti-Typo & Targeted-Edit Rule:**
- Before writing code, **transcribe every visible text string, icon label, number, and UI state from the contact sheets verbatim** so there are zero typos or invented labels.
- On follow-up correction passes, **only modify the exact part the user asked to fix** — do not rewrite or alter untouched scenes, timings, or styles.

Build the HTML recreation on a **fixed virtual stage** matching the video's native resolution (`width × height`) scaled responsively via CSS `transform: scale(...)`:
1. **Pure Frame Function**: Implement `window.renderFrame(f)` so any frame `f ∈ [0, totalFrames - 1]` renders identically whether played forward, scrubbed backward, or jumped directly via `?frame=N`.
2. **Explicit Scene Visibility**: Always hide outgoing layers explicitly for *all* out-of-range frames (never rely on sequential playback to hide an element from a previous scene).
3. **Exact Motion Fidelity**:
   - Use exact pixel `border-radius` (`height / 2`, never `9999px`) for single-surface morphs.
   - Implement layout pushes (`translateY` / `translateX` + scale re-ranking) using the measured `cy` deltas from `measurements.json`.
   - Use the measured curve sample table for curved Bezier trajectories.
   - Add per-icon click/trigger micro-animations and procedural Web Audio SFX when the video demonstrates interactive audio/UI.
4. **AI Study Controls**: Include Play/Pause (`Space`), `←`/`→` single-frame step, speed (`0.25×`/`0.5×`/`1×`), scene jump pills, and a live Technique HUD.

---

### Step 5 — Mandatory 50% Opacity Color-Coded Onion-Skin Verification Pass
Before delivering the HTML to the user, **always** run the onion-skin verifier across key frames from every scene and transition:
```powershell
python "C:\Users\yuze2\.gemini\config\skills\ui-reconstruct\scripts\video_reconstruct.py" onion "<work_dir>" `
  --html "<recreation.html>" `
  --frames 60,102,134,220,260,280,302,384,392,416,438,486,576,660,780 `
  --selector "#stageFrame" --channel msedge
```
Inspect **both** the raw side-by-side frames (`REF` vs `HTML`) **and** the 50% color-coded `ONION` column in `<work_dir>/onion_verify/onion_skin_sheet_*.png` via `read_file` (zooming into any 3D/shaded object to verify depth, material speculars, and silhouette — not just flat 2D overlap):
- **Red/Magenta ghost** = element present in Reference Video but missing or shifted in HTML.
- **Cyan ghost** = element present in HTML but missing or shifted in Reference Video (e.g., leaked layer from an earlier scene!).
- **Solid Black** = exact pixel overlap.
- **Continuous Playback Check**: Always test stepping sequentially across every transition/iris/mask frame (not only jumping to `?frame=N`) so no stateful overlay (`box-shadow`, `clip-path`, `opacity`) leaks into later scenes.

Fix every visible red/cyan misalignment and re-run `onion` until the overlay locks cleanly across all scenes.
