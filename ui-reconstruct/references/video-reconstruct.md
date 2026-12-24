# Video-to-HTML Frame-by-Frame Reconstruction (`video_reconstruct.py` + `fit_3d_pose.py`)

Part of `/ui-reconstruct` (**Video Mode**). Use whenever the user provides a reference video (`.mp4`, `.mov`, `.webm`) and wants a pixel-accurate, frame-by-frame interactive HTML/CSS/JS recreation, a frame-tracking JSON, or a motion-design study.

**Locked Rule (same as Image Mode):** `video_reconstruct.py` and `fit_3d_pose.py` **never** emit HTML or SVG. They give the LLM ground-truth frames, visual coordinate-plot overlays, ready-to-paste `(frame, cx, cy, w, h)` lookup tables, fitted 3D `(rotX, rotY, rotZ)` angles, and **50% opacity color-coded onion-skin verification sheets with Foreground Pink/Cyan Ghost Error (%)**. The LLM writes 100% of the deterministic, interactive HTML/CSS/JS directly.

**Script paths:**
```text
C:\Users\yuze2\.gemini\config\skills\ui-reconstruct\scripts\video_forensics.py
C:\Users\yuze2\.gemini\config\skills\ui-reconstruct\scripts\video_reconstruct.py
C:\Users\yuze2\.gemini\config\skills\ui-reconstruct\scripts\fit_3d_pose.py
```

---

## Senior-Dev Forensics & Anti-Snap Gates (`video_forensics.py`)
Powered by **PySceneDetect** (`Breakthrough/PySceneDetect`), **edge-only Small-Pink Onion Skin** (Sobel/Canny + 3× auto-crop), and **automated pop/snap detection** (ported from `gokayfem/video-to-css`):

1. **Auto Scene Discovery (`scenes`):** Run `PySceneDetect` first so zero seconds or 3D pass-throughs are ever skipped:
   ```powershell
   python "C:\Users\yuze2\.gemini\config\skills\ui-reconstruct\scripts\video_forensics.py" scenes "<video.mp4>" "<work_dir>\forensics"
   ```
2. **1-Second 5-Frame Strip + Motion Transcript (`cut-second`):** Never inspect 8-row mega-sheets for micro-motion. Cut **1 second = 5 frames** into ONE crisp 1-row PNG (`sec_XX.png`) and fill `sec_XX.json` (`camera`, `micro_fx`, `easing`, `handoff_out`) BEFORE coding:
   ```powershell
   python "C:\Users\yuze2\.gemini\config\skills\ui-reconstruct\scripts\video_forensics.py" cut-second "<video.mp4>" 5 "<work_dir>\forensics"
   ```
3. **Duration & Gap Parity Gate (`coverage`):** Blocks completion if `abs(html_duration - video_duration) > 0.5s` or any second is missing/bland:
   ```powershell
   python "C:\Users\yuze2\.gemini\config\skills\ui-reconstruct\scripts\video_forensics.py" coverage "<video.mp4>" "<work_dir>\forensics" --html-duration 90.0
   ```
4. **Edge-Only Small-Pink Onion Skin + 3× Auto-Crop (`onion-micro`):** Immune to flat red backgrounds and flash frames; isolates `0.15%–18%` small-pink micro-animations (pulsing waves, cursors, chords, sliding words) and emits a 3× zoomed `REF | HTML | SMALL-PINK EDGE` strip:
   ```powershell
   python "C:\Users\yuze2\.gemini\config\skills\ui-reconstruct\scripts\video_forensics.py" onion-micro "<ref.png>" "<html.png>" "<out_micro.png>"
   ```
5. **Automated Pop/Snap Detector (`jumps`):** Measures consecutive frame-to-frame `|Δluma|` in the rendered HTML and flags every hard cut or abrupt modulo snap:
   ```powershell
   python "C:\Users\yuze2\.gemini\config\skills\ui-reconstruct\scripts\video_forensics.py" jumps "<recreation.html>" --start 0 --end 300 --step 2
   ```

---

## 5 Non-Negotiable Hard Rules (Learned From Live QA)
1. **One HTML at a Time:** Never split focus across two videos/recreations simultaneously. Finish, onion-verify, and lock HTML #1 before touching HTML #2.
2. **2-Tier FPS Extraction:** Always extract a **`5 fps` overview** first, then cut **mandatory `15–30 fps` (`--step 1` or `--step 2`) strips** for every transition, morph, iris wipe, and micro-animation window.
3. **Shared Top-Level Morph Layer:** Never put a cross-scene morph element (transition dot, shared icon, iris circle) inside a scene `<div>` that toggles `display: none`. Place shared morph actors at stage root (`z-index: 25+`) so grow/shrink animations are never clipped.
4. **Continuous Float `f` Playback + 3-Digit HUD Readout:** Inside `window.renderFrame(f)`, do **not** call `Math.round(f)` (which turns 6-frame morphs into choppy jumps on 60–120 Hz screens). Keep `f` as a continuous float for smooth motion, and use `Math.floor(f)` **only** for the slider & HUD readout (`f045 / 449`).
5. **Hard Visual Medium Gate:** Zoom into **both** the raw `REF` frame **and** the `ONION` overlay before coding:
   - **3D Shaded / Glossy Objects** → Render with **Three.js / WebGL** (`MeshPhysicalMaterial`, clearcoat, studio rim lights) and fit `(rotX, rotY, rotZ, scale, tube)` using `fit_3d_pose.py`.
   - **Photoreal / Overly Complex Scenes** (live crowds, bands, photography) → Copy the native frame into `<study>/assets/` and composite it directly behind the recreated UI/type overlays.

---

## 6-Step Video Reconstruction Workflow

### Step 1 — Extract Native Frames, Overview Contact Sheets & Auto-Detected Cuts
```powershell
python "C:\Users\yuze2\.gemini\config\skills\ui-reconstruct\scripts\video_reconstruct.py" extract "<video.mp4>" -o "<work_dir>" --overview-fps 5
```
- Read `<work_dir>/video_manifest.json` (`width`, `height`, `fps`, `totalFrames`, `suggestedSceneTransitions`).
- Inspect `<work_dir>/sheets/overview_sheet_*.png` via `read_file` to map every scene, layout push, morph, and cross-scene handoff.

---

### Step 2 — Cut High-Frequency Strips (`15–30 fps`) & Zoom Both Skins
```powershell
python "C:\Users\yuze2\.gemini\config\skills\ui-reconstruct\scripts\video_reconstruct.py" strip "<work_dir>" --start 85 --end 95 --step 1 --name t2_exact
```
Pass `--crop x0,y0,x1,y1` for waveforms, cursors, 3D objects, or micro-icons. Inspect every strip via `read_file` to spot double-circle glows, bold rotating arrows, or subtle ease-in arcs invisible at 5 fps.

---

### Step 3 — Visual Coordinate Plots (`plot-coords`), Auto Lookup Tables (`track-table`) & Pixel Bands (`measure`)
Never eyeball coordinates or curved arcs — plot them visually and emit exact JS arrays:
```powershell
# 1. Visual 50/100px ruler grid + labeled bboxes + centroid crosshairs + trajectory polyline PNG:
python "C:\Users\yuze2\.gemini\config\skills\ui-reconstruct\scripts\video_reconstruct.py" plot-coords "<work_dir>" `
  --frames 87,89,90,91,92,94 --mode dark --roi 200,90,480,270 --name t2_dot_plot

# 2. Ready-to-paste [frame, cx, cy, w, h] JS sampleTbl array:
python "C:\Users\yuze2\.gemini\config\skills\ui-reconstruct\scripts\video_reconstruct.py" track-table "<work_dir>" `
  --start 87 --end 94 --step 1 --mode dark --roi 200,90,480,270 --name t2_dot

# 3. Classic horizontal bands, frame diffs (cursors), and dark centroid tracking:
python "C:\Users\yuze2\.gemini\config\skills\ui-reconstruct\scripts\video_reconstruct.py" measure "<work_dir>" `
  --frames 20,66,90,108,156,192,213,246,300,336,400 --diff 98,90
```
Inspect `<work_dir>/plots/<name>.png` via `read_file` before writing HTML.

---

### Step 4 — Fit 3D Rotation & Silhouette (`fit_3d_pose.py`) for Every 3D Object
Whenever a scene contains a 3D shaded object (e.g., trefoil knot, torus, sphere, box), optimize `(rotX, rotY, rotZ, scale, tube)` against its native frame mask instead of guessing angles:
```powershell
python "C:\Users\yuze2\.gemini\config\skills\ui-reconstruct\scripts\fit_3d_pose.py" `
  --ref "<work_dir>\frames_native\f_0020.png" --roi 350,55,620,320 `
  --geom torusKnot --p 2 --q 3 --mode green --out "<work_dir>\fit_s1_knot"
```
Inspect `<work_dir>/fit_s1_knot/fit_3d_verify.png` (`REF MASK | 3D FIT | ONION`) and paste the emitted `threeSnippet` values into your Three.js code.

---

### Step 5 — Author Deterministic Frame-Driven HTML (`window.renderFrame(f)`) + Tracking JSON
- **Anti-Typo & Targeted-Edit Rule:** Transcribe every visible text string, label, and number from the sheets verbatim. On follow-up fixes, only edit the exact rows/elements requested.
- Fixed virtual stage (`width × height`) scaled via CSS `transform: scale(...)`.
- Continuous float `f` inside `window.renderFrame(f)`, with `Math.floor(f)` only for the readout (`f045 / 449`).
- Shared top-level morph actors (`#transDot`, iris overlays) outside `display: none` scene containers.

---

### Step 6 — Mandatory 50% Onion-Skin Verification + Foreground Pink-Ghost Error (%) Table
```powershell
python "C:\Users\yuze2\.gemini\config\skills\ui-reconstruct\scripts\video_reconstruct.py" onion "<work_dir>" `
  --html "<recreation.html>" `
  --frames 20,66,85,86,87,88,90,92,94,108,144,180,192,213,246,300,310,336,400 `
  --selector "#stageFrame" --channel msedge
```
**Do NOT trust flat-background IoU.** Read the printed **Worst Frames table** (`Pink%`, `Cyan%`, `TotalErr%` computed on **foreground pixels only** using border-median background detection) and inspect **every row** of `<work_dir>/onion_verify/onion_skin_sheet_*.png`:
- **Pink/Magenta ghost** = element present in Reference Video but missing or shifted in HTML.
- **Cyan ghost** = element present in HTML but missing or shifted in Reference Video.
- **Solid Black/Neutral** = exact pixel overlap.
- Fix the worst pink-error rows first and re-run `onion` until every scene and transition locks cleanly.
