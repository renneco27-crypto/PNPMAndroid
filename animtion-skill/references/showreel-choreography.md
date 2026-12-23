# 15-Scene Showreel Choreography, Diagonal Scrollytelling & Fluid Mask Reveals

This reference codifies the **15 GSAP Showreel Choreography Primitives**, **Relative-Motion Laws**, **Smooth Sideways-Down Diagonal Scrollytelling**, and **Velocity-Advected Fluid Hover Masks** for studio-grade interactive storytelling.

---

## 1. Core Choreography Laws

### Law 1: One Animation at a Time (Non-Overlapping Phase Windows)
Never trigger competing spatial moves simultaneously. Partition every timeline or scroll track into **disjoint phase windows** with brief hold plateaus (`0.03–0.05` normalized progress) between beats:
- **1 Primary Goal per Beat**: The single dominant spatial transformation the user's eye tracks (e.g., center figure shifts to side while zooming into scale).
- **1 Ambient Side Goal**: Subordinate micro-response that never competes for focal hierarchy (e.g., `gsap.quickTo` cursor sway or pendulum settle).

### Law 2: Shrinking / Transforming Bridge Handoffs
Every section exit must hand off **one persistent visual anchor** into the next section rather than hard-cutting:
- Collapse a 3D stack into a `2px` central vertical slit that becomes the next hero's spine.
- Extend a rising figure's vertical axis downward into a diagonal scroll guide rail.
- Shrink a final card's bottom rule horizontally into the pedestal plinth of an interactive canvas, then compress that plinth into the footer's top border.

### Law 3: Relative Motion Decomposition
Award-winning motion separates **shared parent coordinate frames** from **staggered local child phases**:
- Parent group carries macro trajectory (`rotateZ(12deg)`, arc orbit, diagonal track vector, or vanishing-point expansion).
- Child elements run phase-offset local transforms (`rotateX` barrel-roll wave, per-character sine dip, radial Z-falloff, or pointer-chain lag).

---

## 2. Smooth Sideways + Gently-Downward Diagonal Scrollytelling

Why top showcase pages feel effortless when scrolling horizontally with a gentle downward drift:

1. **Sticky `100vh` Stage Inside a Tall Vertical Track (`340vh–420vh`)**: Native vertical scrolling stays untouched (`overflow-x: clip` on stage, zero wheel hijacking).
2. **Exponential Lerp Damping (`0.09–0.12`)**: Decouples discrete mouse-wheel ticks from rendered frames (`smoothP += (targetP - smoothP) * 0.10`).
3. **Coupled Diagonal Vector + Stepped Baselines**:
   - Moving purely horizontally feels rigid like a spreadsheet; coupling `-X` travel with a gentle `+Y` descent (`slope = 0.14..0.18`, ~`8°–10°`) and stepped per-card vertical baselines (`+28px * (i % 3)`) creates natural cinematic flow.
4. **Zero Layout Reads in `rAF`**: Measure `trackWidth`, `stageOffsetTop`, and `maxTravel` only inside `ResizeObserver` / `load`.

```javascript
let targetP = 0, smoothP = 0, maxX = 0, trackTop = 0, trackSpan = 1;

function measureDiagonalTrack(sectionEl, ribbonEl) {
  const rect = sectionEl.getBoundingClientRect();
  trackTop = window.scrollY + rect.top;
  trackSpan = Math.max(1, sectionEl.offsetHeight - window.innerHeight);
  maxX = Math.max(0, ribbonEl.scrollWidth - window.innerWidth + 160);
}

function tickDiagonal(ribbonEl, cards) {
  targetP = gsap.utils.clamp(0, 1, (window.scrollY - trackTop) / trackSpan);
  smoothP += (targetP - smoothP) * 0.10;

  const x = -smoothP * maxX;
  const y = smoothP * (maxX * 0.16); // ~9.1 deg downward drift while moving sideways
  ribbonEl.style.transform = `translate3d(${x.toFixed(2)}px, ${y.toFixed(2)}px, 0)`;

  // Subtle internal counter-parallax per card media
  for (let i = 0; i < cards.length; i++) {
    const localShift = (smoothP - i / Math.max(1, cards.length - 1)) * 36;
    cards[i].style.transform = `translate3d(${localShift.toFixed(1)}px, 0, 0)`;
  }
  requestAnimationFrame(() => tickDiagonal(ribbonEl, cards));
}
```

---

## 3. The 15 Showreel Choreography Primitives

### 01. Spline Wordmark Morph & 3D Barrel-Rolling Prism Stack
- **Phase A (Logo Spline Morph)**: Split wordmark into left prefix (`G` / `Alpha`) and right suffix (`SAP` / `Lex`) flanking an inline `<svg><path id="morphSpline"/></svg>`. Animate prefix `-x`, suffix `+x`, and interpolate the central path `d` from a vertical stroke into a multi-peak elastic easing curve (`elastic.out(1.2, 0.35)`) before collapsing stroke width and opacity to `0`.
- **Phase B (3D Stacked Prism Bars)**: Mount 3 `preserve-3d` prism bars (front face at `translateZ(halfDepth)`, top cream face at `rotateX(90deg) translateZ(halfDepth)`).
- **Relative Motion**: Collapse vertical `gap` to `0`, apply one shared parent `rotateZ(-12deg)` -> `+10deg` swing while each bar flips `rotateX` (`0 -> -360deg`) with `stagger: 0.07` top-to-bottom for a rolling wave.

```javascript
const tl = gsap.timeline({ defaults: { ease: "power3.inOut" } });
tl.to("#wordLeft", { x: -64, duration: 0.55 }, 0)
  .to("#wordRight", { x: 64, duration: 0.55 }, 0)
  .to("#splinePath", { attr: { d: ELASTIC_PEAK_PATH }, duration: 0.65, ease: "elastic.out(1.1, 0.4)" }, 0.08)
  .to("#wordLockup", { scale: 0.85, autoAlpha: 0, duration: 0.3 }, 1.15)
  // 3D Stacked Prisms
  .fromTo(".prism-bar", { y: (i) => (i - 1) * 110, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: 0.55 }, 1.3)
  .to("#prismStack", { rotationZ: 12, duration: 0.45 }, 1.65)
  .to(".prism-bar", { rotationX: -360, duration: 1.15, stagger: 0.08, ease: "power2.inOut" }, 1.75)
  .to("#prismStack", { rotationZ: -9, rotationY: 14, duration: 0.6, ease: "back.out(1.4)" }, 2.45);
```

### 02. Convex Arc Carousel to 3D Accordion Deck Fan-Out
- **Arc Phase**: Position cards along a virtual circle of radius `R`: `x = Math.sin(theta) * R`, `y = (1 - Math.cos(theta)) * R`, `rotationZ = theta * (180 / Math.PI)`. All cards share one angular velocity so spacing stays locked; center apex sits upright (`0deg`).
- **Deck Fan-Out Phase**: Flanking cards exit along the arc (`|theta| -> 1.4`). Solo center card rotates into 3D perspective (`rotateY(-24deg) scale(1.18)`), while `12+` stacked clone cards behind it fan outward (`x: idx * 22`, `z: -idx * 26`, `stagger: 0.028`).

### 03. Fixed Numbered Grid Anchors & Async Staggered Reveal
- Render numeric markers (`01..22`) at fixed asymmetric CSS Grid coordinates (`grid-column` / `grid-row`) visible immediately at `opacity: 1`.
- Reveal paired thumbnails beneath their anchor numbers asynchronously (`fromTo({ y: 18, autoAlpha: 0 }, { y: 0, autoAlpha: 1, stagger: { amount: 0.65, from: "random" } })`) while the top navbar remains `position: fixed`.

### 04. Clipped Type Wave, Sinusoidal S-Ribbon & Multi-Row Grid Pack
- **Type Wave**: Wrap display characters in `overflow: clip` mask boxes; dip characters downward (`yPercent: 105 -> 0`) on a left-to-right `stagger: 0.035`.
- **S-Ribbon to Grid Pack**: Sample `N` thumbnails along a shared sine curve `y(x) = A * Math.sin(k * x + phase)` moving right-to-left, then decouple via GSAP `Flip.from(state)` (or interpolated grid targets) into an `8x5` grid while scaling the grid wrapper down (`1.35 -> 1.0`) so outer rows pack inward toward center.

### 05. Differentiated Vertical Parallax to Stepped Horizontal Filmstrip
- **Vertical Pass**: Stack overlapping frames vertically with distinct scroll multipliers (`data-speed="0.85"`, `1.0`, `1.22`) so foreground edges shear past neighbors.
- **Horizontal Pass**: Transition to a horizontal lockstep strip translating `-X` while each frame holds a fixed zig-zag stepped vertical offset (`y = [-36, 28, -14, 42][i % 4]`).

### 06. Coupled Sine-Wave Ribbon to Radial Z-Explosion
- **Wave Swell**: Increase sine amplitude `A` and scale each miniature card (`1.0 -> 1.25`) while flanking words fade out.
- **Radial Burst**: Compute each card's radial vector `(dx, dy)` from viewport center; propel outward `x += dx * speed`, `y += dy * speed`, `scale: depthScale` where foreground cards travel fast at full opacity and background silhouettes travel slower at `0.18` opacity, clearing dead-center for hero copy.

### 07. Centered Preloader Column Fan-Up & Skew-Compressed Headline
- **Stack Fan**: Spawn 7 hidden square thumbnails upward (`y: -idx * (size + 8)`) out of a single centered base card, then sweep the entire column upward (`yPercent: -130, stagger: 0.03`).
- **Elastic Un-Skew Headline**: Animate 3 stacked display rows from `xPercent: -24, skewX: -22, scaleX: 0.78, autoAlpha: 0` to `xPercent: 0, skewX: 0, scaleX: 1, autoAlpha: 1` (`stagger: 0.08, ease: "expo.out"`) while an inline media tile rises from bottom into the `FOR [video] TODAY` gap.

### 08. Split Product Stage to Pan-Reactive 2D Spatial Canvas
- **Shared-Element Zoom Out/In**: Synchronize header horizontal glide (`top-right <-> top-center`) with sidebar slide-out (`xPercent: 105`). Shrink hero object into a 2D floating field that pans inversely to cursor (`gsap.quickTo(field, "x"/"y")` at `-0.08 * pointerOffset`). Selecting any item fades siblings (`scale: 0.88, autoAlpha: 0`) and FLIP-morphs the chosen object into the `70%` hero stage.

### 09. Draggable Canvas to `58% / 42%` Split Seam Drawer & Pure-Y Swap
- **Drawer Split**: Slide left detail pane from `xPercent: -100` to `0` (`width: 58vw`), shift scatter canvas right into the remaining `42vw`, and pin the close button squarely on the `58vw` vertical divider seam.
- **Pure-Y Swap**: Thumbnail clicks translate outgoing item straight up (`yPercent: -140`) and incoming item from bottom (`yPercent: 140 -> 0`) while chrome, thumbnails, and seam close button stay stationary.

### 10. Collinear Dual-Triangle Diagonal Chevron Wipe Slider
- Draw static chevron guide lines meeting at vertex `(vx, vy)` on the left (`e.g., 22% 52%`) to upper-right `(78% 0%)` and lower-right `(78% 100%)`.
- Wipe incoming full-bleed slide using a `clip-path: polygon(...)` whose leading diagonal edges stay **strictly collinear** with the chevron arms as sweep progress `p` advances `0 -> 1`, synced `1:1` with a bottom-right horizontal thumbnail strip shift.

### 11. 3D Perimeter Confetti, Video-Clipped Type & Floating 3D Eye Sphere
- **Video-Inside-Type**: Use SVG `<clipPath>` or CSS `background-clip: text` / `mask-image` over a live `<video>` while rising from a baseline `overflow: clip` mask.
- **Layered Z-Separation**: Tumble perimeter confetti behind the card (`z-index: 1`), keep video-masked type flat on the card (`z-index: 2`), and float an interactive 3D sphere above (`z-index: 3`, `translateZ(80px)`) tracking pointer gaze.

### 12. First-Person 3D Vanishing-Point Tunnel & Pinned 2D HUD
- **Hold-to-Accelerate**: Scale concentric cloud-wall rings radially outward from `(50%, 50%)` at exponential depth rates (`scale = Math.pow(1 + p, depthLayer * 3.2)`), whip radial SVG speed lines outward (`stroke-dashoffset`), and accelerate the distant target island exponentially (`easeInExpo`) while keeping the 2D HUD completely unscaled and pinned.

### 13. Inverse Monogram Cutout Portal & Velocity-Advected Fluid Hover Reveal
- **Portal Zoom**: Render loader monogram inside a full-screen overlay mask (`mix-blend-mode` or SVG compound `<mask>`), twist `rotation: -8 -> 0`, then scale `1 -> 65` (`easeInExpo`) so the camera flies straight through the letterforms into the hero portrait.
- **Cursor-Reactive Liquid / Fluid Reveal Mask** (Graduate -> Lawyer / Bare Face -> Helmet):
  - Two pixel-registered transparent cutouts (`texBase` and `texReveal`) occupy identical normalized UV space.
  - Pointer velocity `(vx, vy)` injects momentum and dye density into an offscreen 2D fluid field (WebGL ping-pong advection + curl swirl + exponential decay `0.965`, or 2D `<canvas>` advected metaball blob chain).
  - Composite shader reveals `texReveal` inside the fluid density field with smooth organic threshold feathering (`smoothstep(0.08, 0.34, fluidAlpha)`):

```glsl
// Fragment composite for transparent pixel-aligned fluid portrait reveal
precision highp float;
varying vec2 vUv;
uniform sampler2D uBaseTex;    // Transparent cutout A (e.g., Graduate)
uniform sampler2D uRevealTex;  // Pixel-aligned transparent cutout B (e.g., Lawyer w/ books)
uniform sampler2D uFluidTex;   // R = fluid dye density, GB = velocity

void main() {
  vec4 fluid = texture2D(uFluidTex, vUv);
  float density = fluid.r;
  vec2 vel = (fluid.gb - 0.5) * 0.018 * density;

  // Subtle liquid edge refraction along pointer velocity
  vec4 baseCol = texture2D(uBaseTex, vUv);
  vec4 revCol  = texture2D(uRevealTex, vUv - vel);

  float mask = smoothstep(0.09, 0.36, density);
  // Subtle pale fluid mist over empty background where cursor sweeps
  float bgWash = smoothstep(0.06, 0.45, density) * 0.08 * (1.0 - max(baseCol.a, revCol.a));
  vec4 person  = mix(baseCol, revCol, mask);
  gl_FragColor = vec4(mix(vec3(0.04, 0.40, 1.0), person.rgb, person.a > 0.001 ? 1.0 : 0.0), max(person.a, bgWash));
}
```

### 14. Sliced Kinetic Wordmark Snap & Pointer-Chain Sticker Trail
- **Sliced Wordmark**: Duplicate or SVG-clip display text into vertical/diagonal strips offset along their cut angle (`translate(dx, dy)`), snapping to `(0, 0)` with `expo.out`.
- **Pointer Sticker Chain**: Maintain a ring buffer of `M = 10` sticker nodes; spawn/advance nodes when pointer distance exceeds `38px`, trailing with per-node lerp lag and decaying `scale(1 -> 0)` at the tail.

### 15. 4-Corner Mirror-Symmetrical Stepped Cross-Slit Collapse
- Place 4 black corner masks (`top-left`, `top-right`, `bottom-left`, `bottom-right`) driven by symmetric inset variables (`--inset-x`, `--inset-y`).
- Step inward symmetrically (`power3.inOut`) to carve negative space into a stepped plus, tighten into an orthogonal cross, and collapse horizontally to `2px` central vertical slit (`width: 2px; left: calc(50% - 1px)`), handing that slit directly into the next scene's central vertical axis.
