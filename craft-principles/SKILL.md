---
name: craft-principles
description: "Unified software engineering principles (KISS, DRY, YAGNI, SOLID, Fail Fast, Boy Scout, parent-level root fixes, clean asset separation), 30 anti-AI-design-slop principles, and 20 Laws of UX. Activate whenever architecting code, fixing bugs, organizing assets, or designing/reviewing UI & UX."
version: 1.0.0
---

# Craft Principles: Engineering, Anti-AI Design & Laws of UX

Apply this skill whenever writing or refactoring code, fixing bugs, organizing assets, or designing and reviewing user interfaces.

---

## 1. Parent-First Fixes & Asset Hygiene (Non-Negotiable)

- **Fix the Parent, Not the Child**: When a fix is important, solve it at the **parent / root / shared abstraction level** so every dependent module, component, and page inherits the fix automatically. Never band-aid individual child instances, one-off URLs, or symptoms when the root cause lives upstream.
- **Externalize & Organize Assets**: Keep static assets (images, favicons, icons, fonts, 3D `.glb`/`.gltf` models, shaders, audio) in dedicated `assets/` directories referenced cleanly by relative paths — never bloat source code with inline base64 blobs or scattered one-off copies.

---

## 2. 13 Software Engineering Principles

| Principle | Meaning & How to Apply |
| :--- | :--- |
| **KISS (Keep It Simple, Stupid)** | Choose the simplest solution that works. Avoid unnecessary indirection or cleverness. |
| **DRY (Don't Repeat Yourself)** | Write each piece of logic once in a single source of truth and reuse it everywhere. |
| **YAGNI (You Aren't Gonna Need It)** | Don't build speculative features, flags, or abstractions until there is a real need. |
| **SRP (Single Responsibility)** | Each function, module, or class does one job cleanly. |
| **Separation of Concerns** | Keep UI, business logic, data/persistence, and assets in separate layers/files. |
| **Open/Closed** | Add new capabilities by extending clean hooks/interfaces without rewriting working core code. |
| **Liskov Substitution** | Any subtype or implementation must work seamlessly wherever its parent/base contract is expected. |
| **Interface Segregation** | Keep interfaces small and focused; don't force callers to depend on methods or options they don't use. |
| **Dependency Inversion** | Depend on stable abstractions/contracts, not fragile concrete details. |
| **Composition over Inheritance** | Build complex behavior by composing small, reusable parts instead of deep class hierarchies. |
| **Law of Demeter** | Talk only to direct neighbors (`a.doThing()`), never reach deep into internal chains (`a.b.c.d`). |
| **Fail Fast** | Validate inputs and surface errors immediately at the boundary, not silently downstream. |
| **Boy Scout Rule** | Leave every file, module, and asset folder cleaner than you found it. |

---

## 3. 30 AI Design Habits to Eliminate (and the Principle That Fixes Each)

| # | What AI Often Does | Principle to Follow |
| :-: | :--- | :--- |
| 1 | Makes everything the same weight | **Hierarchy**: rank by importance |
| 2 | Highlights many things | **Focal point**: one star per screen |
| 3 | Uses similar text sizes | **Scale**: make clear size jumps |
| 4 | Bolds everything | **Weight contrast**: save bold for priority |
| 5 | Uses default fonts | **Character**: match type to the brand |
| 6 | Mixes too many fonts | **Consistency**: 1 or 2 families |
| 7 | Adds random gradients | **Purpose**: color needs a reason |
| 8 | Uses many accents | **Restraint**: one action color |
| 9 | Puts faint text on backgrounds | **Contrast**: keep it readable |
| 10 | Relies on color alone | **Accessibility**: add text or icons |
| 11 | Puts glass everywhere | **Clarity**: use effects sparingly |
| 12 | Adds glows and shadows | **Consistent light**: one direction |
| 13 | Boxes everything in cards | **Common region**: box only real groups |
| 14 | Spaces things evenly everywhere | **Proximity**: related things sit closer |
| 15 | Places items loosely | **Alignment**: share edges |
| 16 | Uses random spacing | **Rhythm**: follow a spacing scale |
| 17 | Fills every gap | **White space**: let content breathe |
| 18 | Centers everything | **Composition**: guide the eye |
| 19 | Makes identical three-card rows | **Emphasis**: layout follows content |
| 20 | Adds pills and badges | **Simplicity**: remove clutter |
| 21 | Invents statistics | **Honesty**: show real data |
| 22 | Writes vague slogans | **Specificity**: say what it does |
| 23 | Uses emoji as icons | **Coherence**: one icon style |
| 24 | Uses generic imagery | **Storytelling**: show the real subject |
| 25 | Offers competing buttons | **Hick's Law**: limit choices |
| 26 | Makes tiny controls | **Fitts's Law**: bigger targets |
| 27 | Reinvents navigation | **Jakob's Law**: stay familiar |
| 28 | Shows only the perfect state | **Feedback**: design loading and errors |
| 29 | Shrinks desktop onto phones | **Responsiveness**: rearrange the layout |
| 30 | Animates everything | **Motion with meaning**: guide attention |

---

## 4. 20 Laws of UX

| # | Law | What to Do |
| :-: | :--- | :--- |
| 1 | **Jakob** | Follow familiar patterns. |
| 2 | **Hick** | Fewer choices mean faster decisions. |
| 3 | **Fitts** | Make key buttons big and easy to reach. |
| 4 | **Miller** | Don't overload short-term memory. |
| 5 | **Chunking** | Break information into small groups. |
| 6 | **Cognitive Load** | Cut mental effort. |
| 7 | **Proximity** | Put related items close together. |
| 8 | **Similarity** | Style same-function items alike. |
| 9 | **Common Region** | Group related items in one area. |
| 10 | **Uniform Connectedness** | Visually link connected items. |
| 11 | **Prägnanz** | Keep shapes and layouts simple. |
| 12 | **Von Restorff** | Make only the priority stand out. |
| 13 | **Serial Position** | Put key items first or last. |
| 14 | **Aesthetic-Usability** | Attractive design feels easier to use. |
| 15 | **Doherty Threshold** | Respond within 400ms or show progress. |
| 16 | **Tesler** | Let the system handle complexity. |
| 17 | **Postel** | Accept flexible input, output consistently. |
| 18 | **Peak-End** | Perfect the key moment and the ending. |
| 19 | **Goal-Gradient** | Show progress toward the goal. |
| 20 | **Occam's Razor** | Remove what isn't needed. |

---

## 5. Quick Pre-Ship Checklist

Before finishing any feature, bugfix, or UI screen:
1. **Root-Cause Check**: Is this fix at the parent/shared level rather than a child workaround?
2. **Simplicity Check (KISS + Occam's Razor + Tesler)**: Can any jargon, extra controls, or complexity be hidden in a collapsible dropdown or handled automatically by the system?
3. **Feedback Check (Doherty Threshold + Goal-Gradient)**: Does any action taking >400ms show a real progress bar and clear completion/error state?
4. **Visual Craft Check**: One focal point, one primary action color, clear scale jumps, real icons (no emoji slop), generous white space, and rearranged mobile layout.
