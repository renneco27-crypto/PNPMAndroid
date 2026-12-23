---
name: kinetic-promo-director
description: Directs original, pixel-accurate kinetic product launch films in interactive HTML/CSS/JS with one-click MP4 export, distilled from frame-by-frame motion study, live browser/mobile viewport capture, and strict visual QA.
version: 1.0.0
---

# Kinetic Promo Director (`kinetic-promo-director`)

Use this skill when turning a product, Chrome/Edge extension, or web app into an original, Apple/Pipiu-caliber kinetic HTML launch film with real live screenshots, smooth single-surface morphs, real music & foley, and one-click `.mp4` export.

---

## 0. Model Routing Gate (Consult Claude First for Creative Planning)
Before planning original video scenes, promo image concepts/prompts, or music/SFX direction:
1. **Check Active Model:** If you are **not** currently running on a Claude model, **pause and tell the user to switch the model selector to Claude and reply `"go"`** so Claude can direct the creative storyboard, original scene ideas, visual/poster prompts, and music/SFX taste.
2. **After Creative Planning (Hand Back to Orchestrator):** Once the creative plan/scenes are locked in (if running on Claude), tell the user to **switch back to the Orchestrator / execution model** to handle heavy frame extraction, pixel measurement, HTML coding, MP4 rendering, and visual QA.

---

## 1. Study Before Building (`/ui-reconstruct` Video Mode)
When referencing an existing motion video:
1. Run `video_reconstruct.py extract` to dump native-fps PNGs and overview contact sheets.
2. Cut high-frequency 30 fps transition strips (`strip`) and measure exact pixel bounding boxes, frame-diff cursor sizes, and smooth moving Bezier trajectories (`measure`).
3. Verify recreations with 50% opacity color-coded onion-skin sheets (`onion`: Red = Ref, Cyan = HTML, Black = Exact Overlap).

---

## 2. Anti-Typo & Targeted-Edit Discipline
- **Transcribe Verbatim First:** Before writing HTML, transcribe every visible heading, menu item, hex color, button label, and extension feature from the source UI / contact sheets so zero typos or invented labels slip in.
- **Diagnose Before Editing:** When the user asks *"why are these bugs bad, tell me first"*, explain every visual flaw and its root cause **without** touching any files until the user says to fix them.
- **Targeted Edits Only:** On follow-up correction passes, modify **only** the exact part requested — never alter untouched acts, styles, or timings.

---

## 3. Originality Law (Borrow Motion Grammar, Never Templates)
Extract the **motion principles**, then invent a **product-native multi-act story**:
- **Layout-Push Choreography:** Elements start optically centered and physically yield space (`translateY` / `translateX` + scale/color re-ranking) when a new sibling enters.
- **Single-Surface Morphing:** Keep one persistent container alive and animate `width`, `height`, exact `px` `border-radius` (never `9999px`), and `background-color` while cross-fading decoupled child layers.
- **Cross-Scene Element Continuity:** Carry an anchor element across acts (e.g., drawn bounding box → live browser viewport; 3D exploded layer → transmutation card → upright Android phone → collapsed brand emblem).
- **Radial Distance Staggers:** Bloom or implode multi-tile feature grids outward/inward by Euclidean distance from the anchor tile.
- **Self-Demonstrating Storytelling + Procedural Web Audio:** Show the product *working on a real live site*, synced to zero-asset Web Audio SFX.

---

## 4. Real Viewport & Zero-Leak Production Polish
1. **Exact Aspect Ratios (Zero Slicing):**
   - Desktop browser frames: fit the `16:9` screenshot cleanly (`object-fit: fill` on a matching `16:9` viewport) so bottom cart bars / CTAs are never clipped.
   - Mobile phone mockups: capture a **real `393×852` mobile viewport** of the target site (crop off any desktop scrollbar and add `padding-top` below the Dynamic Island notch) — **never** slice a `1280×720` desktop screenshot inside a portrait phone.
2. **Pixel-Measured Overlays:** Measure target element `(x, y, w, h)` on the rendered image before placing X-ray circles or selection boxes.
3. **Zero Local Leaks:** Never show `localhost:PORT` URLs or local unpacked extension IDs (`ID: ...`) in promo frames; use clean product URLs and store/local-first copy.
4. **Crisp Vector Brand Marks:** Use inline `<svg>` for logos/emblems that zoom or scale so they stay razor-sharp instead of upscaling raster PNGs.

---

## 5. Real Music & Tactile Foley SFX (No Self-Created Synthetic Music)
Never rely on self-generated Web Audio sine/triangle oscillators for background music or main SFX:
1. **Search the Web for Real Royalty-Free Audio:** Use `search_web` / direct Mixkit (`assets.mixkit.co/music/...`, `assets.mixkit.co/active_storage/sfx/...`), Pixabay, or Freesound CC0 libraries to source studio-recorded MP3/WAV tracks.
2. **Music Bed Selection:** Pick a minimalist, rhythmic/percussive tech underscore (~112–120 BPM, instrumental, zero cheesy corporate ukulele). Duck it to `-16 dB` (`volume: 0.25–0.28`) with a smooth `0.8s` fade-in and `1.8s` fade-out so UI callouts stay crisp.
3. **Tactile Foley Palette:** Layer real **mechanical keyboard typing**, **crisp mouse clicks**, **airy transition whooshes**, and **clean UI pops/chimes** synced to exact frame cues (`f=6`, X-ray hops, 3D explodes, ADB deploy clicks).
4. **Localize Assets:** Save downloaded tracks under `promo/assets/audio/` so both `index.html` (via HTML5 `<audio>` + `AudioContext` `createMediaElementSource` tap for `.MP4` recording) and `ffmpeg` offline muxing work reliably.

---

## 6. Full HD Cinema Framing + Bing/Edge Neural Voiceover (`scripts/promo_studio.py`)
To make every launch film feel like a polished movie-theater / keynote presentation:
1. **1080p Cinema Matte Framing:** Never fill the video frame edge-to-edge so UI looks oversized. Scale the active 16:9 stage to **`1600×900`** centered inside a **`1920×1080` Full HD** dark matte theater canvas (`#0A0A0C`) with crisp top/bottom (`90px`) and left/right (`160px`) padding.
2. **Voiceover Preference (Optional — Bing / Microsoft Edge Neural TTS via `edge-tts`):**
   - **Preference-driven, not forced:** Treat narrator voiceover as a **user preference** (ask or check whether the user wants a talking narrator or a clean music + tactile foley film). When voiceover is **off**, pass `"voiceover": []` in `voiceover_script.json` (or omit it) so `promo_studio.py` mixes music + foley only.
   - **When voiceover is enabled:** Use a warm, confident Microsoft Edge / Bing Neural voice (`en-US-AndrewNeural`, `en-US-ChristopherNeural`, or `en-US-GuyNeural`).
   - **Never save voiceover clips in a temp folder or re-query TTS on every play/render:** `promo_studio.py` permanently records and caches each clip under `<promo_dir>/assets/audio/voiceover/vo_00.mp3 .. vo_NN.mp3` alongside `vo_manifest.json` (keyed by `voice|rate|text` SHA-256). Subsequent runs hit the local cache instantly unless a line changes (`--force-tts` overrides).
   - **Wire recorded `.mp3` clips directly into `promo/index.html`:** Preload `assets/audio/voiceover/vo_XX.mp3` as local HTML5 `<audio>` elements, connect each via `createMediaElementSource` to both `audioCtx.destination` and `audioDest` (so in-browser playback AND `● Launch Film (.MP4)` capture the full neural voiceover offline), duck the BGM bed to `0.14`, and stop active voiceover on pause/scrub/act-jump.
3. **One-Command Reusable Studio Export:**
```powershell
# Pre-record & cache Bing Neural voiceover MP3s for HTML playback (zero re-queries later):
python "C:\Users\yuze2\.gemini\config\skills\kinetic-promo-director\scripts\promo_studio.py" `
  --html "<promo/index.html>" `
  --script "<promo/voiceover_script.json>" `
  --tts-only

# Full 1080p cinema-framed MP4 render using the cached neural voiceover + BGM + foley:
python "C:\Users\yuze2\.gemini\config\skills\kinetic-promo-director\scripts\promo_studio.py" `
  --html "<promo/index.html>" `
  --script "<promo/voiceover_script.json>" `
  --out "<promo/launch_film.mp4>"
```
4. **In-Browser `● Launch Film (.MP4)` Button:** Always pipe `CropTarget`-cropped frames through a fixed even-dimension **`1920×1080` cinema-padded `<canvas>` (`canvas.captureStream(30)`)** before `MediaRecorder` encodes them — never feed a `CropTarget` track directly into `MediaRecorder` H.264 Baseline (which causes green-frame corruption in Windows Media Player).
