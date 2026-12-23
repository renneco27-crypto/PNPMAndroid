---
name: animation
description: Unified web animation master suite covering Modern Web Platform Motion (Scroll-Driven Animations, View Transitions, linear() spring easing, @starting-style, sibling-index()), GSAP (Core, Timeline, ScrollTrigger, React useGSAP, Flip, 15 Showreel Choreography Primitives), WebGL/Canvas velocity-advected fluid reveal masks, Framer Motion (motion/react), single-surface UI morphing, kinetic typography, procedural Web Audio SFX, and 3D camera morphing. Use for all interactive, scroll-linked, choreographed, and high-performance UI motion.
---

# Web Animation Master Suite

Unified reference and execution router for modern web platform motion, GSAP showreel choreography, 3D spatial camera rigs, single-surface UI morphing, WebGL fluid masks, and Framer Motion.

---

## 0. Specialized Reference Modules (Load On-Demand)

Read the matching reference module in `references/` whenever your task involves that capability:

1. **[references/modern-web-motion.md](references/modern-web-motion.md)** — Native CSS Scroll-Driven Animations (`scroll()`, `view()`, `timeline-scope`, `animation-range`), Same- & Cross-Document View Transitions (`startViewTransition()`, `@view-transition`, `view-transition-class`, directional `types`), CSS `linear()` spring/bounce physics easing, `@starting-style` + `transition-behavior: allow-discrete`, `sibling-index()` staggers, WCAG 2.2.2 Pause/Skip controls, and `@media (prefers-reduced-motion)` patterns.
2. **[references/showreel-choreography.md](references/showreel-choreography.md)** — **15 GSAP Showreel Choreography Primitives** (spline wordmark morphs, 3D barrel-rolling prism stacks, arc-to-3D accordion decks, spatial numbered grid anchors, type waves & S-ribbons, stepped filmstrips, radial Z-explosions, FLIP 2D space canvases, `58/42` split seam drawers, collinear diagonal chevron wipes, video-clipped type + 3D spheres, vanishing-point tunnels, inverse monogram portals + **WebGL velocity-advected liquid/fluid hover reveal masks**, sliced kinetic type + pointer sticker chains, and 4-corner symmetrical cross-slit collapses), **Smooth Sideways + Gently-Downward Diagonal Scrollytelling**, **One-Animation-at-a-Time Pacing**, and **Shrinking/Transforming Section Handoffs**.
3. **[references/3d-spatial-scrolling.md](references/3d-spatial-scrolling.md)** — Tilted 3D page slabs (`rotateX(48deg)`), dynamic sinusoidal focal-zone Z-axis card pop, top/bottom DOF blur masks, and 4-phase exhibition camera loops.
4. **[references/ui-morphing-engine.md](references/ui-morphing-engine.md)** — Single-surface persistent container morphing, the pixel `border-radius` half-height invariant (never `9999px` when morphing to cards), decoupled `.state-layer` cross-blur transitions, and real-time cubic-bezier SVG path interpolation.
5. **[references/camera-mechanics.md](references/camera-mechanics.md)** — Fixed virtual stage (`1920x1080`) + inverted 3D camera rig math (`-camX, -camY`), organic dual-sine handheld drift, decaying impact shake, anisotropic SVG `<feGaussianBlur>` velocity motion blur, and `easeOutExpo` / `easeOutBack` whip math.
6. **[references/kinetic-typography.md](references/kinetic-typography.md)** — Brutalist condensed display hierarchy, dual-polygon `clip-path` katana shear cuts, vertical world-space whip tracks, and multi-plane `translateZ` depth parallax.
7. **[references/procedural-audio.md](references/procedural-audio.md)** — Zero-asset Web Audio API procedural SFX synchronized to animation shot boundaries (sub-bass impact booms, swept-bandpass katana slashes, mechanical shutter ticks).
8. **Inspiration Catalog (`C:\Users\yuze2\Documents\antigravity\lucid-faraday\PNPMAndroid\animtion-skill\motion_catalog.json`)** — Read this catalog when choosing visual inspiration for a launch reel or UI motion:
   - **`studies/pipiu-motion-study/`** (*Video→HTML*): Layout-push hierarchy, 6-state single-surface UI morphing, Bell-icon cross-scene continuity, radial grid staggers, 2D Bezier spatial radar, pill-to-logo collapse.
   - **`studies/open-mograph-launch/`** (*Video→HTML*): Circle iris wipes (`#06110A` ↔ `#C6F97D`), 3D trefoil knot, prompt-bar typing over topographic waves, counter-scrolling hollow-stroke kinetic marquee, `Publish → Spinner → Check` collapse, 3D sinusoidal ribbon equalizer, live tabular counter + neon area chart, fanned 3D file badges.
   - **`studies/church-pro-playback/`** (*Video→HTML*): Oversized countdown camera pullback, coral-red outline marquee + 3D `rotateY` app-icon flip, giant search-bar typing → golden kinetic reveal, **3D Z-axis passthrough of floating square/screen divs** synced by one button, Stream Deck + Phone remote, 8-card dark Bento feature wall with golden spotlight sweep.
   - **`assets/metric-cards/`**: Dark-mode editorial KPI/traction cards (tight `-0.04em` geometric numerals, massive scale jumps, single lime radial vignette glow, `1px` hairline dividers, zero boxed divs).

---

## 1. Choreography Pacing & Continuity Laws

1. **One Animation at a Time**: Partition multi-beat timelines into non-overlapping phase windows (`1 Primary Spatial Goal` + at most `1 Ambient Side Goal` like subtle `gsap.quickTo` cursor sway). Let beat `N` settle before beat `N+1` begins.
2. **Shrinking / Transforming Section Handoffs**: Never hard-cut between major acts. Carry a visual element from the end of act `N` (e.g., an emblem, prism bar, vertical axis line, or rule) that shrinks or transforms directly into the structural anchor of act `N+1`.
3. **Smooth Diagonal Scrollytelling**: Pair a sticky `100vh` viewport inside a tall vertical scroll track (`350vh+`) with exponential lerp damping (`0.10`), coupled sideways-and-slightly-downward translation `translate3d(-x, +x * 0.16, 0)`, stepped card baselines, and zero layout reads inside `requestAnimationFrame`.

---

## 2. GSAP Core, Timelines & ScrollTrigger

```javascript
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
gsap.registerPlugin(ScrollTrigger);

// Disjoint-beat scrubbed scroll timeline ("one animation at a time")
const tl = gsap.timeline({
  scrollTrigger: {
    trigger: "#pinnedTrack",
    start: "top top",
    end: "bottom bottom",
    scrub: 0.75
  },
  defaults: { ease: "power2.inOut" }
});

tl.to("#heroFigure", { x: 0, scale: 1, duration: 0.22 })
  .to("#heroTitle",  { x: 0, autoAlpha: 1, duration: 0.20 }, "<")
  // Beat 2 starts only after Beat 1 finishes (0.26)
  .to("#heroFigure", { xPercent: -34, scale: 1.48, duration: 0.26 }, 0.26)
  .to("#visionCopy", { autoAlpha: 1, y: 0, duration: 0.22 }, 0.30)
  // Beat 3: Return to center
  .to("#visionCopy", { autoAlpha: 0, y: -24, duration: 0.14 }, 0.56)
  .to("#heroFigure", { xPercent: 0, scale: 1.05, duration: 0.22 }, 0.58)
  // Beat 4: Exit upward outside viewport
  .to("#heroFigure", { yPercent: -135, duration: 0.18, ease: "power2.in" }, 0.82);
```

### High-Frequency Cursor Sway (`gsap.quickTo`)
Always mount mouse sway on an **inner child wrapper** separate from the `ScrollTrigger`-animated outer container so pointer movement and scroll transforms compose cleanly without conflict:
```javascript
const swayX = gsap.quickTo("#figureInner", "x", { duration: 0.65, ease: "power3.out" });
const swayY = gsap.quickTo("#figureInner", "y", { duration: 0.65, ease: "power3.out" });
const swayRot = gsap.quickTo("#figureInner", "rotation", { duration: 0.85, ease: "power3.out" });

window.addEventListener("pointermove", (e) => {
  const nx = (e.clientX / window.innerWidth - 0.5) * 2;
  const ny = (e.clientY / window.innerHeight - 0.5) * 2;
  swayX(nx * 18);
  swayY(ny * 10);
  swayRot(nx * 2.4);
}, { passive: true });
```

---

## 3. GSAP in React (`@gsap/react`) & Framer Motion (`motion/react`)

- **React + GSAP**: Always wrap timelines and ScrollTriggers in `useGSAP(() => { ... }, { scope: containerRef })` for automatic revert/cleanup on unmount.
- **Framer Motion**: Prefer `<motion.div layout transition={{ type: "spring", stiffness: 300, damping: 26 }} />` and `<AnimatePresence>` for declarative React component mount/unmount and layout FLIP transitions.

---

## 4. Performance & Accessibility Checklist

- Animate only compositor-friendly properties (`transform`, `opacity`, `clip-path`, `mask-image`).
- Gate CSS Scroll-Driven Animations with `@supports ((animation-timeline: view()) and (animation-range: entry))` and place `animation-timeline` / `animation-range` **after** `animation`.
- Wrap SPA DOM swaps in `document.startViewTransition()` with feature detection and focus routing, or opt MPAs into `@view-transition { navigation: auto; }` inside `@media (prefers-reduced-motion: no-preference)`.
- Respect `@media (prefers-reduced-motion: reduce)` and provide a visible Pause/Skip control for auto-running intros lasting `> 5s`.
