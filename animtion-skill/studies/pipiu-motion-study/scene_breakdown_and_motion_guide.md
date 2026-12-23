# Pipiu Launch Video — Scene-by-Scene Motion Breakdown & Craft Guide

> **Source Study**: Pipiu (`@pipiu/core`, `pipiu.madebyallen.fun`) Launch Promo  
> **Specs**: `640×360` (16:9) · `30 fps` · `27.00s` · `810 frames`  
> **Companion Assets**:
> - Machine-readable 810-frame tracker: [`frame_by_frame_tracking.json`](./frame_by_frame_tracking.json)
> - Live interactive frame-by-frame recreation: [`pipiu_frame_by_frame_recreation.html`](./pipiu_frame_by_frame_recreation.html)
> - Extracted contact sheets & 30 fps transition strips: [`frames/`](./frames/)

---

## 1. Visual & Typographic DNA

| Token | Specification | Usage in Video |
| :--- | :--- | :--- |
| **Primary Sans Font** | **Inter** (or **Geist Sans** / SF Pro Display) | Headlines (`700`, `-0.035em` to `-0.04em`), subheadlines (`500`, `-0.02em`), UI labels (`600`), tabular counters (`font-variant-numeric: tabular-nums`) |
| **Monospace Font** | **JetBrains Mono** / Geist Mono | `> npm install @pipiu/core`, sound duration badges (`145 ms`, `105 ms`, `165 ms`, `270 ms`, `320 ms`) |
| **Canvas** | `#FFFFFF` (Pure White) | Uncluttered gallery backdrop so micro-motion carries 100% of the attention |
| **Primary Ink** | `#111111` (Near-Black) | Active surfaces, primary headlines, focused borders, active icons, app mark |
| **Secondary / Muted Ink** | `#737373` / `#8A8A8A` | Receding hierarchy (`Little sounds.`, unlit `feel alive.`, `Just now`, `Free. Open source.`, URL) |
| **Elevated Surface** | `#FAFAFA` + `1px solid #E5E5E5` | 24-sound tray, spatial radar card, `npm install` pill, soft shadows (`0 2px 10px rgba(0,0,0,0.04)`) |

---

## 2. Exact Scene-by-Scene Breakdown (Frames 0–809)

### Scene 1 — Intro Waveform & Pushing Hierarchy (`f000–f087` · `0.00s–2.90s`)
- **`f000–f016` (Waveform Bloom)**: On pure white, a 35-bar symmetric vertical audio waveform expands outward from the horizontal center (`center_out_expand`), pulsing rhythmically in sync with soft procedural audio blips.
- **`f017–f025` (First Layout Push)**: `"Little sounds."` (`500` medium, `#111111`) fades and glides upward from below, **physically pushing the waveform upward** (`y: 180px → 152px`) so the pair stays optically centered.
- **`f041–f049` (Second Layout Push + Hierarchy Re-Ranking)**: `"Big feelings."` (`700` bold, larger display scale, `-0.04em` tracking) enters beneath `"Little sounds."`. Simultaneously:
  1. Both the waveform and `"Little sounds."` are **pushed upward** another `26px`.
  2. `"Little sounds."` **dims from `#111111` → `#6B6B6B`** and **scales down slightly (`1.0 → 0.88`)**, yielding visual dominance to `"Big feelings."`.
- **`f075–f085` (Exit)**: The entire lockup dissolves with a gentle `scale(1 → 0.96)` exhale into white.

---

### Scene 2 — Single-Surface UI Morphing + Bell Continuity Handoff (`f088–f241` · `2.93s–8.03s`)
One **single persistent container** sits at `(320, 152)` above the subtitle `"Make every interaction feel alive."` (where `"feel alive."` starts muted `#8A8A8A`) and morphs continuously through **6 real UI components** without a single hard cut:

1. **`f088–f115` — `Click me` Pill**: Black pill (`128×46`, `r: 23px`, `#111`) springs in. A simulated pointer glides in from bottom-right and clicks (`f102–f108`, tactile press `scale: 0.94`, click SFX).
2. **`f116–f137` — Morph to Toggle Switch**:
   - **Horizontal Collapse (`f116–f122`)**: Width contracts `128px → 76px`, height holds `44px`, radius holds `22px`, fill interpolates `#111 → #E5E5E5`. `"Click me"` fades out while a white circular thumb appears on the left.
   - **Interaction (`f129–f135`)**: Pointer clicks → track turns `#111`, thumb springs smoothly to the right (`toggle_on` SFX).
3. **`f138–f163` — Morph to Checkbox**:
   - **Collapse to Square (`f138–f144`)**: Width collapses `76px → 44px`, `border-radius` morphs `22px → 11px`, fill turns `#FFFFFF` with `#D4D4D4` border as the thumb dissolves inward.
   - **Interaction (`f151–f156`)**: Pointer clicks → fills `#111` and a white SVG checkmark draws in via `stroke-dashoffset` (`check` SFX).
4. **`f164–f189` — Morph to `♡ Like 24` Pill**:
   - **Horizontal Expansion (`f164–f170`)**: Width expands `44px → 128px`, `border-radius` morphs `11px → 21px`, fill shifts `#111 → #FFFFFF` with `#E5E5E5` border.
   - **Interaction (`f177–f183`)**: Pointer clicks → heart fills `#111` with scale pop, `Like` → `Liked`, `24` → `25`, AND **`"feel alive."` illuminates from `#8A8A8A` → `#111111`** (`like_pop` SFX).
5. **`f190–f205` — Morph to `🔔 Notify` Pill**:
   - Width gently adjusts (`128px → 114px`). At midpoint **`f194`**, the pill briefly holds an **empty neutral breathing frame** before `🔔 Notify` fades in—preventing overlapping text muddiness.
6. **`f206–f229` — Anchored-Icon Expansion to Notification Toast**:
   - Pointer clicks (`f206`) and fades away.
   - The pill expands into a toast card (`114×42` → `248×60`, `r: 21px → 16px`) while the **Bell icon stays continuously mounted and slides left** into the toast's icon slot as `"New notification"`, `"Just now"`, and `×` fade in (`notification_chime` SFX).
7. **`f230–f241` — ICON CONTINUITY HANDOFF (Toast → Scene 3 Grid Tile)**:
   - Subtitle and toast text fade out (`f230–f234`).
   - The `248×60` toast **collapses horizontally around the Bell icon** into a `49×46` square tile (`r: 16px → 11px`) and **glides down-right** to `(348.5, 224.5)` — the exact coordinates of **Row 3, Column 5** in Scene 3's 24-sound grid!

---

### Scene 3 — 24 Procedural UI Sounds Grid (`f242–f388` · `8.07s–12.93s`)
- **`f240–f254` (Radial Wave Bloom from Bell Anchor)**: `"24 procedural UI sounds."` fades in at the top (`y: 52px`). Starting from the landed Bell tile (Row 3, Col 5), the remaining **23 sound tiles radiate outward in a staggered radial wave** (`delay = euclideanDistance(tile, bellTile) * 63ms`) inside a soft `#FAFAFA` rounded container (`472×178`, `r: 18px`).
- **`f258–f378` (Live Soundboard Demo + Inspector)**: Five sounds play in sequence. Each active tile receives a `1.5px solid #111` outline and a top-right black indicator dot while a live inspector bar (`[Name] [36-bar decaying waveform] [ms]`) updates below:
  - `f258–f275`: **Bubble** (`145 ms`, Row 3 Col 2)
  - `f276–f299`: **Pop** (`105 ms`, Row 1 Col 4)
  - `f300–f323`: **Send** (`165 ms`, Row 3 Col 6)
  - `f324–f353`: **Success** (`270 ms`, Row 1 Col 5)
  - `f354–f378`: **Sparkle** (`320 ms`, Row 3 Col 1)
- **`f379–f388` (Container-Persistent Handoff to Scene 4)**: The 24 tiles implode radially inward toward the center and vanish—**while the outer `472×178` rounded container stays locked in place** to become Scene 4's Spatial Audio Radar stage!

---

### Scene 4 — Spatial Audio Radar & Stereo Meters (`f389–f539` · `12.97s–17.97s`)
- **`f389–f398` (Enter)**: Headline swaps to `"Sound that follows interaction."`. Inside the persistent card, crosshair axes (`Left`, `Right`, `Up`, `Down`) and concentric radar rings fade in as a black ring puck blooms at dead center.
- **`f399–f531` (2D Spatial Tracking & Real-Time Stereo Meters)**:
  - The puck orbits: **Center → Left (`f412–f426`) → Arc Up-Right → Far Right (`f450–f476`) → Arc Down-Left → Far Left (`f496–f512`) → Center (`f522`)**.
  - On each stop, expanding concentric **ripple rings** radiate from the puck while stereo-panned audio pings fire.
  - Below the card, a live **L / R stereo bar meter** reacts dynamically to the puck's X coordinate (`leftLevel ∝ 1 - panX`, `rightLevel ∝ 1 + panX`).
- **`f532–f539` (Pinpoint Collapse Exit)**: The puck shrinks cleanly to a pinpoint dot (`scale: 1 → 0`) as the radar and headline dissolve.

---

### Scene 5 — Framework Stagger & NPM Install Push (`f540–f681` · `18.00s–22.70s`)
- **`f542–f560` (Framework Stagger)**: `React · Next.js · Vue · Nuxt · JavaScript · TypeScript` stagger in left-to-right at vertical center (`y: 180px`).
- **`f571–f583` (Expand & Upward Push)**: The `> npm install @pipiu/core [copy]` pill expands horizontally from center (`28px → 304px`), **pushing the framework row smoothly upward** (`y: 180px → 118px`).
- **`f588–f620` (Copy Click Morph)**: Pointer enters, clicks the copy icon (`f610`), and the copy icon **morphs with a spring pop into a black circle with a white checkmark** (`copy_success` chime), then the pointer glides away.
- **`f626–f660` (Value-Prop Stagger & Gentle Push)**: `"Free."` (`#737373`) → `"Open source."` (`#737373`) → `"Built for the web."` (`#111111` bold) appear sequentially below, **nudging the entire stack gently upward** to maintain optical balance.

---

### Scene 6 — Install Pill Collapse → Pipiu Brand Lockup (`f682–f809` · `22.73s–26.97s`)
- **`f675–f681` (Clear Chrome)**: Frameworks, value props, and the `npm install` command text fade out, leaving **only the pill container**.
- **`f682–f694` (Collapse-to-Logo Morph)**: The wide `304×50` light-gray pill **collapses horizontally into a `54×54` rounded square** (`r: 14px`) while darkening smoothly (`#FAFAFA → #A3A3A3 → #111111`) directly into the **Pipiu app icon**!
- **`f694–f701` (Visual Callback)**: Four white waveform bars bloom inside the black icon (`scaleY: 0 → 1`), visually echoing Scene 1's opening waveform.
- **`f701–f710` (Horizontal Push)**: `"Pipiu"` wordmark slides in on the right, **pushing the icon horizontally left** (`x: 320px → 270px`) so `[Icon] Pipiu` stays dead-center.
- **`f722–f758` (Vertical Push & Hold)**: `"Little sounds. Big feelings."` enters below (pushing `[Icon] Pipiu` up `20px`), followed by `"pipiu.madebyallen.fun"` in muted gray (nudging up `8px`), holding cleanly to `f809` (`27.00s`).

---

## 3. How to Turn One Element Into Another Smoothly (Technical Recipes)

### A. Is it collapsing?
**Yes — purposeful horizontal/radial collapse is used 4 times** to eliminate hard cuts:
1. **Toggle (`76×44`) → Checkbox (`44×44`)**: Collapses width while tightening `border-radius` from `22px → 11px`.
2. **Notification Toast (`248×60`) → Grid Tile (`49×46`)**: Collapses width around the anchored Bell icon before translating it into the grid.
3. **24-Icon Grid → Spatial Radar**: Tiles implode radially inward to center while the outer tray persists.
4. **NPM Install Pill (`304×50`) → Pipiu App Icon (`54×54`)**: Collapses width by `82%` while darkening from `#FAFAFA` to `#111111`.

### B. The 4 Rules of Seamless Single-Surface Morphing
1. **One Persistent DOM Container**: Never unmount Component A and mount Component B. Animate `width`, `height`, `border-radius`, `background-color`, and `border-color` on a single `#morphSurface` element.
2. **Exact Pixel `border-radius` Invariant**: Never use `border-radius: 9999px` on a pill that will morph into a card or checkbox—interpolating `9999px → 11px` stalls visually for 90% of the duration. Always use exact `height / 2` (`22px → 11px`).
3. **Decoupled Content Layers + Breathing Midpoint**: Place each state's inner content in an `position: absolute; inset: 0` layer. Fade outgoing content out in the first `35%` of the morph and fade incoming content in during the final `55%`, leaving a crisp `10%` neutral surface midpoint (seen at `f194`).
4. **Anchored Shared Tokens**: If two states share an icon (e.g., the Bell in `Notify` → `New notification` → `Grid Tile`), hoist that icon into its own persistent layer so it slides continuously instead of cross-fading with itself.

---

## 4. What Makes This Scene So Good (7 Craft Principles for AI)

1. **Pushing Elements When Adding New Ones (Layout-Push Choreography)**: Nothing sits awkwardly off-center waiting for its future siblings. Every element starts optically centered and **physically yields space** (`translateY` upward or `translateX` leftward) when a new element enters. This makes the UI feel alive, elastic, and spacious.
2. **Continuing an Element / Icon Across Scene Cuts**: The Bell icon bridges Scene 2 → Scene 3; the outer rounded card bridges Scene 3 → Scene 4; the `npm install` pill collapses into the Pipiu logo to bridge Scene 5 → Scene 6. The viewer's eye never loses its anchor.
3. **Explaining the Product by Using the Product Itself**: Pipiu is a procedural UI sound library. Instead of showing slides *describing* UI sounds, every single interaction in the video (click, toggle, checkbox, like, notification, 24-tile soundboard, 2D stereo panner, copy button) **literally runs the product**—making the demo self-evident in 3 seconds.
4. **Progressive Typographic Re-Ranking**: When `"Big feelings."` arrives, `"Little sounds."` doesn't vanish—it dims to `#6B6B6B` and scales to `0.88`. Similarly, `"feel alive."` stays muted until the user clicks `Like`, then lights up `#111111`. Typography participates in the story.
5. **Distance-Based Radial Staggers**: When the 23 tiles enter around the Bell tile in Scene 3, they don't fade in randomly or left-to-right; they ripple outward by **Euclidean distance from the Bell tile**, reinforcing cause and effect.
6. **One Animation at a Time**: Each morph lasts ~200–267ms (`6–8 frames`), followed by a calm hold (`400–600ms`) so the brain registers both the state and its sound before the next beat fires.
7. **Bookend Visual Symmetry**: The opening 35-bar waveform in Scene 1 is distilled into the 4-bar white mark inside the Pipiu app icon in Scene 6, closing the narrative loop.

---

## 5. Minimal AI Implementation Pattern (CSS / JS)

```js
// 1. Layout Push: yield space when a new sibling enters
const push1 = easeOutCubic(progress(frame, 17, 25));
const push2 = easeOutCubic(progress(frame, 41, 49));
waveform.style.top = `${lerp(180, 152, push1) - lerp(0, 26, push2)}px`;
littleText.style.color = lerpHex('#111111', '#6b6b6b', push2);
littleText.style.transform = `translate(-50%, -50%) scale(${lerp(1, 0.88, push2)})`;

// 2. Single-Surface Collapse Morph (Toggle -> Checkbox)
const m = easeInOutCubic(progress(frame, 138, 144));
surface.style.width = `${lerp(76, 44, m)}px`;
surface.style.borderRadius = `${lerp(22, 11, m)}px`; // exact px, never 9999px!
surface.style.background = lerpHex('#111111', '#ffffff', m);

// 3. Radial Distance Stagger from Anchor Tile (Bell at row=2, col=4)
const dist = Math.hypot(row - 2, col - 4);
const tileIn = easeOutBack(progress(frame, 242 + dist * 1.9, 246 + dist * 1.9));
tile.style.opacity = clamp01(tileIn);
tile.style.transform = `scale(${lerp(0.55, 1, clamp01(tileIn))})`;
```
