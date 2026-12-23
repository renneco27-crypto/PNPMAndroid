# Modern Web Platform Motion, Scroll-Driven Animations & View Transitions

Standardized modern web platform motion best practices covering native CSS Scroll-Driven Animations, Same- & Cross-Document View Transitions, `linear()` Physics Easing, Discrete Entry/Exit (`@starting-style`), `sibling-index()` Staggers, and Accessibility/Reduced-Motion compliance.

---

## 1. Motion Performance & Accessibility Laws

### Compositor-Only Properties
- Animate **`transform`** (or individual `translate`, `scale`, `rotate`), **`opacity`**, **`clip-path`**, and **`mask-image`**.
- When `clip-path` or `mask-image` is applied to a focusable container, render `:focus-visible` outlines on an unclipped parent so focus rings are never sliced off.
- Access `Animation` instances directly via `event.animation` on `AnimationEvent` / `TransitionEvent` (`'animation' in AnimationEvent.prototype`) rather than filtering `getAnimations()` by name.

### WCAG & `prefers-reduced-motion` Architecture
- **WCAG 2.2.2 (Pause, Stop, Hide)**: Any auto-starting motion lasting `> 5s` alongside other content MUST expose a keyboard-accessible Pause/Stop/Skip `<button>` (do not combine toggling `"Pause"`/`"Play"` text with `aria-pressed`).
- **WCAG 2.3.1 (Three Flashes)**: Never flash light-to-dark more than 3 times per second, regardless of motion preference.
- **Never use global `* { animation-duration: 0.01ms !important }`**: Handle reduced motion per component:
  - Opt **in** with `@media (prefers-reduced-motion: no-preference)` when motion should be omitted entirely for sensitive users (defaulting to the final legible static state).
  - Override parameters with `@media (prefers-reduced-motion: reduce)` when keeping gentle opacity fades while zeroing spatial `translate`/`scale`/`rotate`.
  - When JS awaits `transitionend`/`animationend` before cleanup, proceed immediately if `el.getAnimations().length === 0`.

---

## 2. Physics-Based Easing with CSS `linear()`

Baseline Widely Available (`Chrome 113+`, `Edge 113+`, `Firefox 112+`, `Safari 17.2+`). Approximates multi-stop spring and bounce ODEs natively on the compositor thread.

```css
:root {
  --spring-easing: linear(
    0, 0.016 0.5%, 0.06 1%, 0.226 2%, 1.116 5.4%, 1.375 6.6%, 1.527 7.7%,
    1.585 8.8%, 1.458 10.9%, 0.937 14.3%, 0.693 16.6%, 0.657 17.7%,
    0.729 19.8%, 1.042 23.3%, 1.201 26.7%, 1.156 28.8%, 0.977 32.2%,
    0.882 35.6%, 0.907 37.7%, 1.069 44.5%, 0.96 53.4%, 1.024 62.3%,
    0.986 71.2%, 1.008 79.9%, 0.995 88.9%, 1
  );
  --bounce-easing: linear(
    0, 0.214 14.7%, 0.386 23.7%, 0.598 31.9%, 0.999 44.7%, 0.807 52.6%,
    0.747 59.4%, 0.793 65.6%, 0.999 77.4%, 0.949 84.8%, 0.993 95.5%, 1
  );
}

.spring-card {
  /* Fallback declaration first, then linear() override; always specify explicit duration */
  transition: transform 0.75s cubic-bezier(0.22, 1, 0.36, 1);
  transition-timing-function: var(--spring-easing);
}

@media (prefers-reduced-motion: reduce) {
  .spring-card { transition: none; }
}
```
- **Rule**: Never apply overshooting spring/bounce `linear()` curves to `opacity` (clamping at `0`/`1` causes flicker); apply only to spatial `transform` / `scale` / `translate`.

---

## 3. Native CSS Scroll-Driven Animations (`scroll()` & `view()`)

### Declaration & Feature-Detection Rules
1. Always gate with `@supports ((animation-timeline: view()) and (animation-range: entry))` (or `(animation-timeline: scroll()) and (animation-range: 0% 100%)`). Never use `scroll-timeline-polyfill`.
2. Declare `animation-timeline` and `animation-range` **after** the `animation` shorthand so the shorthand does not reset them.
3. Hoist named `<dashed-ident>` timelines across non-ancestor DOM branches with `timeline-scope: --tl-1, --tl-2` on a shared ancestor (e.g., `html`).

### Scrollytelling & Entry/Exit Ranges
```css
@media (prefers-reduced-motion: no-preference) {
  @supports ((animation-timeline: view()) and (animation-range: entry)) {
    @keyframes reveal-and-depart {
      entry 0%   { opacity: 0; translate: 0 36px; scale: 0.94; }
      entry 100%,
      exit 0%    { opacity: 1; translate: 0 0;    scale: 1; }
      exit 100%  { opacity: 0; translate: 0 -28px; scale: 0.96; }
    }

    .scroll-card {
      animation: reveal-and-depart auto linear both;
      animation-timeline: view(block);
    }
  }
}
```

### Multi-Layer Scroll Parallax
```css
@media (prefers-reduced-motion: no-preference) {
  @supports ((animation-timeline: view()) and (animation-range: entry)) {
    .parallax-stage {
      overflow: clip;
      view-timeline: --parallax-stage block;
    }
    .parallax-layer {
      animation: parallax-shift linear both;
      animation-timeline: --parallax-stage;
    }
    @keyframes parallax-shift {
      from { transform: translateY(var(--offset, 120px)); }
    }
  }
}
```
- **JS Fallback**: Only execute `IntersectionObserver` + `scroll` fallback when `!CSS.supports('(animation-timeline: view()) and (animation-range: entry)') && !matchMedia('(prefers-reduced-motion: reduce)').matches`.

---

## 4. View Transitions API (Same-Document, Cross-Document, Directional & Group)

### A. Same-Document Shared-Element Morphs (`document.startViewTransition`)
- **Uniqueness Invariant**: At most **one** rendered element may hold a given `view-transition-name` in the old snapshot and **one** in the new snapshot (duplicates abort the transition).
- **Prevent Text Aspect-Ratio Stretching**: Set `width: fit-content` on morphed headings, or configure `::view-transition-old(hero), ::view-transition-new(hero) { height: 100%; object-fit: cover; }`.
- **Mandatory Focus Routing**: Shift focus (`headingEl?.focus()` on `tabindex="-1"`) inside `transition.finished.finally(...)` so keyboard/screen-reader focus is never stranded.

```javascript
function transitionToView(applyDOMUpdate, targetHeadingEl) {
  if (!document.startViewTransition) {
    applyDOMUpdate();
    targetHeadingEl?.focus();
    return;
  }
  const vt = document.startViewTransition(() => applyDOMUpdate());
  vt.finished.finally(() => targetHeadingEl?.focus());
}
```

### B. Cross-Document MPA View Transitions (`@view-transition`)
Opt in on **both** origin and destination stylesheets:
```css
@media (prefers-reduced-motion: no-preference) {
  @view-transition {
    navigation: auto;
  }
}

/* Shared persistent brand anchor across HTML files */
.brand-emblem {
  view-transition-name: brand-emblem;
}

@media (prefers-reduced-motion: reduce) {
  ::view-transition-group(*),
  ::view-transition-old(*),
  ::view-transition-new(*) {
    animation: none !important;
  }
}
```

### C. Directional Transitions (`types` & `:active-view-transition-type()`)
```javascript
document.startViewTransition({
  update: () => renderStep(nextIdx),
  types: [nextIdx > prevIdx ? 'forward' : 'backward']
});
```
```css
::view-transition-group(root) { animation: 0.42s cubic-bezier(0.22, 1, 0.36, 1) both; }
html:active-view-transition-type(forward)::view-transition-old(root)  { animation-name: vt-out-left; }
html:active-view-transition-type(forward)::view-transition-new(root)  { animation-name: vt-in-right; }
html:active-view-transition-type(backward)::view-transition-old(root) { animation-name: vt-out-right; }
html:active-view-transition-type(backward)::view-transition-new(root) { animation-name: vt-in-left; }
```

### D. Group / List Reordering (`view-transition-class`)
Assign unique inline `view-transition-name: item-${id}` per card plus a shared CSS `view-transition-class: card-item`, then style all cards via `::view-transition-group(.card-item)` and target insertions/removals via `::view-transition-new(.card-item):only-child` / `::view-transition-old(.card-item):only-child`. Set `::view-transition { pointer-events: none; }` so surrounding UI stays clickable.

---

## 5. Discrete `display: none` & Top-Layer Entry/Exit (`@starting-style`)

- Declare `transition-behavior: allow-discrete` **separately** after `transition` (never inside the `transition` shorthand, which breaks older parsers).
- Include `overlay` alongside `display` when animating `<dialog>` or `[popover]`.
- Probe real discrete `display` support (working around Firefox bug 1882408) or separate `[data-closing]` visual exit state from `[hidden]` (`display: none`) before `el.remove()`.

```css
.drawer-panel {
  display: block;
  opacity: 1;
  translate: 0 0;
  transition: display 0.38s, overlay 0.38s, opacity 0.38s ease-out, translate 0.38s cubic-bezier(0.22, 1, 0.36, 1);
  transition-behavior: allow-discrete;
}
@starting-style {
  .drawer-panel { opacity: 0; translate: 0 18px; }
}
.drawer-panel:where([hidden], [data-closing]) {
  opacity: 0;
  translate: 0 18px;
}
.drawer-panel[hidden] { display: none; }
```

---

## 6. Dynamic Sibling Staggers (`sibling-index()`)

Always test `@supports` with a **literal unit** (`0.1s`, never `var()` which always parses true):

```css
.stagger-group > * {
  --step: 60ms;
  animation: item-rise 0.45s cubic-bezier(0.22, 1, 0.36, 1) both;
  animation-delay: calc(var(--i, 0) * var(--step));
}

@supports (animation-delay: calc(sibling-index() * 0.1s)) {
  .stagger-group > * {
    animation-delay: calc((sibling-index() - 1) * var(--step));
  }
}

@media (prefers-reduced-motion: reduce) {
  .stagger-group > * { animation: none; }
}
```
