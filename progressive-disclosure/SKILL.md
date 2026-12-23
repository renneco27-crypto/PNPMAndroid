---
name: progressive-disclosure
description: "Progressive disclosure & minimalism UI/UX audit skill. Prevents cognitive overload by hiding complexity until needed using 20 core patterns (accordions, conditional fields, drawers, steppers, empty states, advanced toggles, tooltips, master-detail views) paired with anti-ai-slop minimalism laws."
version: 1.0.0
---

# Progressive Disclosure & Minimalism UI Audit Skill

Use this skill whenever designing, building, refactoring, or auditing any web/app interface alongside [`anti-ai-slop`](file:///C:/Users/yuze2/.gemini/config/skills/anti-ai-slop/SKILL.md).

**Core Principle:** Show only what the user needs to make the **next single decision**. Hide secondary options, edge-case inputs, and power-user controls behind clean, predictable reveal mechanisms until the user asks for them.

---

## 1. The 20 Progressive Disclosure Patterns (Grouped by Interaction)

### A. Expandable & Inline Controls (Reveal in-place without leaving context)
1. **Accordions** — Stacked headers that expand vertically for grouped sections, multi-part forms, or FAQs (`<details>` / `<summary>`).
2. **Dropdown Menus** — Compact option lists triggered by a selector or button to save screen space.
3. **Inline Text Truncation ("Read More")** — Short previews of long text/clauses that expand in place to keep cards and lists uniform.
4. **Expandable Table Rows** — Summary rows in dense tables that unfold downward to show secondary details or child items.
5. **Conditional Form Fields** — Inputs that appear *only* after a prerequisite condition is met (e.g., showing PhilGEPS Ref # only when `ABC > ₱50,000`, or "Company Name" only when "Business" is selected).

### B. Contextual Overlays & Floating UI (Supplemental details without losing workspace context)
6. **Tooltips** — Lightweight hover/focus labels clarifying icons, truncated labels, or unfamiliar terms at the moment of relevance.
7. **Popovers** — Click-triggered floating cards for mini-forms, quick links, or compact controls.
8. **Modals & Dialogs** — Focused overlays that pause the main workflow for secondary creation forms, confirmations, or destructive actions.
9. **Slide-Over Drawers (Side Sheets)** — Edge panels for inspecting item details, contacts, version history, or settings while keeping the primary workspace visible.
10. **Context / Overflow Menus (`•••`)** — Secondary, less-frequent actions tucked behind an ellipsis button or right-click menu.

### C. Navigation & Structural Containers (Digestible compartments)
11. **Tabs** — Horizontal or vertical switches separating distinct views within one container.
12. **Collapsible Sidebars / Navigation** — Panels that collapse to icons or tuck off-screen until toggled.
13. **Mega Menus** — Multi-column dropdowns for deep hierarchies (use only when taxonomy genuinely requires it).
14. **Carousels & Horizontal Sliders** — Horizontally scrollable tracks hinting at additional items off-screen.
15. **Progressive Pagination ("Load More")** — Render the initial relevant batch first; fetch more on demand.

### D. Staged Workflows & Guided Onboarding (Pace complexity over time)
16. **Multi-Step Wizards & Steppers** — Break long processes into sequential stages with a clear progress indicator so the user makes one decision at a time.
17. **Master-Detail Views (Split View)** — Summary list or visual reference on the left; active details or editable data on the right.
18. **"Advanced Settings" Toggles** — Keep defaults clean for everyday users; let power users opt into granular knobs, raw JSON, or technical configs.
19. **Interactive Hotspots & Contextual Hints** — Lightweight, non-blocking guidance triggered only when a feature becomes relevant.
20. **Onboarding Checklists & Actionable Empty States** — Never show a dead blank screen; prompt the single most valuable first action and track momentum through small steps.

---

## 2. Quick Selection Guide (Goal → Pattern)

| User Goal | Best Patterns |
|---|---|
| Clarify a single unfamiliar term or icon | Tooltips, Popovers, Inline Truncation |
| Hide secondary settings or infrequent actions | Overflow Menus (`•••`), Advanced Toggles, Accordions |
| Inspect or edit details without leaving the main list | Slide-Over Drawers, Master-Detail Views, Expandable Rows |
| Simplify a long setup, intake, or multi-stage workflow | Multi-Step Steppers/Wizards, Conditional Fields, Checklists |
| Guide a first-time user with no data yet | Actionable Empty States, Branched Starting Choices |

---

## 3. SaaS Best Practices for High-Craft Interfaces

1. **Actionable Empty States:** Replace blank boxes with a calm, focused prompt and **one** clear starter CTA.
2. **Multiple Focused Steps > One-Page Overload:** Never dump 5 stages of forms onto one viewport. Let a stepper or drawer handle one decision per screen.
3. **Multi-Layer Controls:** Expose only essential controls by default; tuck secondary/audience/technical settings behind a clean toggle.
4. **Prioritize Core vs. Secondary Features:** Surface the 1–2 actions that create immediate value; defer setup utilities (e.g., calibrators, contact directories, raw inspectors) to drawers or secondary tabs.
5. **Branched & Conditional Paths:** Show only the fields relevant to the current item's state (e.g., hide PhilGEPS fields when `ABC <= ₱50,000`; show Failure of Bidding actions only when all quotes fail).
6. **Checklists for Momentum:** Break multi-step workflows into visible checkable milestones so the user always sees what is done and what is next.
7. **Contextual Tooltips Over Static Paragraphs:** Replace walls of instructional text with concise labels + contextual tooltips on hover/focus.
8. **Iterate with Friction Logs:** Whenever a user hesitates, asks "where do I click next?", or ignores a section, either move it into a progressive layer or cut it.

---

## 4. Visual Hierarchy & Squint-Test Audit Framework

Progressive disclosure decides **what** to show; **Visual Hierarchy** decides **what the eye sees 1st, 2nd, and 3rd**. Never ship a screen where everything speaks in a monotone.

### A. The 7 Tools of Visual Hierarchy
1. **Size & Modular Type Scale (1.25× ratio):** Use distinct steps (`h1` ~24–28px, `h2` ~20–22px, `h3` ~15–16px, body `14px`, field label `12.5–13px` regular weight) — subtle 1–2px differences create ambiguity instead of order.
2. **Color & Contrast:** Reserve high-contrast dark/brand fills for **one** primary focal CTA; keep utility links, metadata, and badges quiet so a random red badge never hijacks the page.
3. **Typography Weight Separation:** Never make titles, subheadings, and form labels the same bold weight. Pair a bold/semibold heading with regular-weight (`400–500`) muted labels.
4. **Spacing, Isolation & Proximity (Gestalt):** Isolation creates emphasis; proximity creates grouping. Insert generous vertical breathing room (`24–32px`) between distinct workflow phases (e.g., *Import* vs. *Draft-Check Review*) and tighter spacing (`6–12px`) within a single group.
5. **Position & Reading Order (F-Pattern / Z-Pattern):** Align visual weight with task order (top-left → bottom-right). Don't let a heavy bottom CTA pull the eye before the user completes the top intake step.
6. **Repetition & Component Distinction (Gestalt Similarity):** Similar controls must look identical; *different* control types must look distinct. Never style **mode-selector tabs** the same way as **action buttons**, and never leave unstyled native browser `<input type="file">` controls clashing with custom UI.
7. **Alignment & Clean Chrome:** Eliminate heavy horizontal scrollbars under tab strips (shorten labels cleanly or use subtle fade/arrows). Keep secondary navigation quieter than the main workflow stepper.

### B. Verification Tests & Common Mistakes
- **The 2-Second Squint Test:** Blur your eyes at the screen. You should see a clear **1 → 2 → 3** hierarchy (Title → Active Input/Content → Single Primary CTA), NOT three competing dark masses or a screaming utility badge.
- **The 5-Second Test:** After 5 seconds, a first-time viewer should immediately recall the screen's purpose and its single next action.
- **Hierarchy Failure Blocklist:**
  - *Everything Is Bold:* Labels, subheadings, and card titles all bold at nearly the same size.
  - *Competing Navigation Systems:* Top-right utility links competing visually with the main stage stepper.
  - *Tabs vs. Buttons Ambiguity:* Mode tabs and action buttons sharing the same outlined pill/box style.
  - *Invisible Micro-Actions:* Low-contrast tiny `+ Add Row` links or `×` delete icons that vanish on the squint test.
  - *Too Many Visual Weights:* Keep screens to **3–4 distinct hierarchical levels** (Primary, Secondary, Tertiary, Metadata).

---

## 5. Combined Progressive Disclosure + Visual Hierarchy + Anti-AI Slop Audit Checklist

Run this audit on every HTML/React/CSS interface before shipping:

- [ ] **Squint Test Pass (1 → 2 → 3):** When squinting, is there ONE dominant focal point and a clear reading order from top intake to bottom CTA?
- [ ] **Type Scale & Weight Contrast:** Is the stage/card title noticeably larger (`>= 1.3×`) than section subheadings, and are field labels lighter (`400–500`) than headings?
- [ ] **No Competing Navigation:** Are top-bar utility links quieter than the primary stepper, with badges shrunk so they don't hijack attention?
- [ ] **Tabs ≠ Buttons:** Do segmented mode selectors have one unmistakable active state, visually distinct from secondary action buttons (`Fetch`, `Parse`, `Next`)?
- [ ] **Styled Controls (Zero Raw Native Clashes):** Are file inputs styled as clean upload dropzones instead of default gray browser buttons?
- [ ] **Deliberate Proximity & Isolation:** Is there clear vertical separation (`>= 24px`) between distinct task zones (e.g., Import vs. Review) and zero heavy tab scrollbars?
- [ ] **Visible Row Controls:** Are `+ Add Row` and delete (`×`) controls crisp and legible on hover and rest?
- [ ] **One-Decision Focus & Conditional Fields:** Max **1** filled primary CTA per view; irrelevant inputs hidden until triggered; advanced knobs collapsed inside `<details>`.
- [ ] **Actionable Empty State & Zero Backend Internals (`anti-ai-slop`):** Clean starter empty state, zero card-in-card nesting, zero emoji slop, zero raw enum/dev jargon, tactile press feedback.
