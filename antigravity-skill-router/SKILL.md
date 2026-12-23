---
name: antigravity-skill-router
description: Master router for mounted Antigravity + Gemini skills. Load only the cluster relevant to the user request; each cluster lists its own sub-skills, CLI tools, and example. Use when the user asks what skills exist, asks to do anything in the Antigravity IDE, or when you need to pick the right skill without loading all skills.
---

# Antigravity Skill Router

Do not load all skills simultaneously. Pick **one cluster**, load only its files, then act.
Each cluster below is a compressed view of related skills.

---

## 1. Platform & Customization (the OS of Antigravity)

| Skill | What it does |
|---|---|
| `agy-customizations` | Explain rules / skills / plugins / hooks / MCP discovery + load priority |
| `antigravity_guide` | Sitemap for `agy` CLI, IDE, 2.0, Python SDK |
| `plugin` | Create / enable / disable / install / uninstall plugin bundles |
| `migrate-workflows` | Convert legacy `.agents/workflows/*.md` → `skills/<name>/SKILL.md` |
| `automation` | Create cron sidecars (daily email digest, Monday PR check) |
| `run-workflow` | Python script that fans out over many sub-agents (`parallel`, `pipeline`, `phase`) |
| `generative_ui` | Inline HTML widget in chat via `<agent-embed>` |
| `ui-plugin-navigation` | Emit `sidecar://` pill links to open side panels |

**Tools:** `agy`, `run_workflow()`, `ask_question()`, `write_to_file`, `sidecar://`, `customization://`
**Example:** *"Summarize my unread email every weekday at 9am"* → cluster 1, load `automation`.
**Redundancy:** none — each is a distinct mechanism.

---

## 2. Google APIs (Gemini + Drive)

| Skill | What it does |
|---|---|
| `gemini-api-dev` | `google-genai` SDK, current models, interactions API, streaming, agents |
| `gemini-live-api-dev` | Live API over WebSocket, VAD, live transcription, live translation |
| `gemini-omni-flash-api` | `gemini-omni-1.2-flash` for text/image/video-to-video, extensions, edits |
| `gdrive` | `gdrive readonly …` / `gdrive mutate …` for Drive files |
| `google-antigravity-sdk` | Build autonomous agents with `LocalAgentConfig`, MCP, subagents, hooks |

**Tools:** `pip install -U google-genai`, `gdrive`, `pyslick` (indirect), `LocalAgentConfig(...)`, `client.interactions.create(...)`
**Example:** *"Write a Python script that calls Gemini 3.8 Flash"* → cluster 2, load `gemini-api-dev`.
**Redundancy:** Load `gemini-api-dev` first; only add `live` or `omni` if the task is real-time or video.

---

## 3. 21st.dev UI Suite (`21st`)

| Role | Capability & Command |
|---|---|
| **Entry** (Browse & Install) | `21st search <query>`, `21st get @user/slug`, `21st add <item>`, `21st theme` |
| **Generate** (AI Sketch) | `21st generate "<prompt>"`, `21st iterate <variant> "<change>"`, `21st take <id>` |
| **Explore** (3 Directions) | Draft 3 grounded directions matching project design context |
| **Build** (Implementation) | Implement chosen component in real project stack (`components.json`) |
| **Review** (Audit) | `21st review <path>` — deterministic a11y, layout, responsive audit |
| **Publish** (Registry) | `21st publish <path>`, `21st publish-theme` (sync design tokens) |

**Tools:** `npx @21st-dev/cli`, `21st usage --json`, `21st init --design-context`
**Example:** *"Build a pricing page in my existing Next.js project"* → cluster 3, run `21st search` → `21st get` → `21st` build.

---

## 4. Anti-Slop Design (`hallmark`)

| Capability | What it does | When to pick |
|---|---|---|
| `hallmark` | 21 macrostructures, 21 themes, 58 slop-test gates, `study`/`audit`/`redesign` | **Default** for greenfield pages & redesigns |
| `impeccable` commands | `craft`, `shape`, `critique`, `polish`, `bolder`, `quieter`, `animate` | When specific verb is requested |
| `design-taste` | Direction library from 247 curated gallery sites | When user says "looks AI-made" |
| `anti-ai-slop` laws | Visual hierarchy, 1 primary action, zero emoji slop, tactile buttons | Core design rules |
| `ui-remodel-guardian` | Protect backend logic/handlers/auth from breaking during UI redesigns | Safe refactoring |

**Tools:** `hallmark redesign`, `impeccable polish`, `node scripts/inspect.mjs`
**Example:** *"This landing page looks generic, fix it"* → cluster 4 (`hallmark redesign` / `impeccable bolder`).

---

## 5. Design System & Brand (`design`)

| Capability | What it does |
|---|---|
| `tokens` | 3-layer design tokens (primitive → semantic → component), CSS variables |
| `brand` | Brand voice, palette extraction, asset validation (`validate-asset.cjs`) |
| `ui-styling` | shadcn/ui components + Tailwind CSS utility styling |
| `apple-design` | Apple Human Interface Guidelines (HIG) audit across 5 core lenses |
| `design` router | Dispatches to logo (55 styles), CIP mockups (50 deliverables), slides, banners |

**Tools:** `node scripts/sync-brand-to-tokens.cjs`, `python scripts/logo/generate.py`, `npx shadcn@latest add`
**Example:** *"Create brand tokens and check Apple HIG compliance"* → cluster 5 (`design`).

---

## 6. Animation Suite (`animation`)

| Area | Tools & Patterns |
|---|---|
| **GSAP Core & Timeline** | `gsap.to()`, `fromTo()`, easings, `gsap.timeline({ defaults })`, position parameter (`"+=0.2"`, `"<"`) |
| **GSAP React** | `useGSAP(() => { ... }, { scope: containerRef })`, auto-cleanup |
| **GSAP ScrollTrigger** | Scroll-linked animations, `pin: true`, `scrub: 1`, `ScrollTrigger.refresh()` |
| **Plugins & Utils** | SplitText, Flip, Draggable, MorphSVG; `gsap.utils.clamp()`, `mapRange()`, `snap()` |
| **Framer Motion** | `motion/react` declarative springs, layout animations, exit animations |
| **Kinetic Camera** | 3D CSS camera rigs, diagonal polygon shearing, perspective transforms |

**Tools:** `gsap.registerPlugin(ScrollTrigger)`, `useGSAP({ scope })`, `motion.div`
**Example:** *"Add scroll-linked parallax in React"* → cluster 6 (`animation`).

---

## 7. Web Platform & Diagnostics (`spatial`)

| Capability | What it does |
|---|---|
| `spatial` inspector | Headless Chromium layout inspection: P0 unclickable/occluded buttons, text collisions |
| Stacking Contexts | Detects z-index traps (`transform`, `opacity < 1`, `filter`, `isolation: isolate`) |
| 3D Viewer | Interactive 3D WebGL stacking context view (`export_3d_stacking_view`) |
| Web Standards | Complements `modern-web-guidance` & `chrome-extensions` |

**Tools:** `inspect_layout_anomalies`, `node scripts/inspect.js <url>`, `spatial_anomalies.json`
**Example:** *"My button isn't clickable on mobile"* → cluster 7 (`spatial`).

---

## 8. Code Intelligence (`pyslick`)

| Capability | What it does |
|---|---|
| `pyslick consult` / `ask` | Delegate complex tasks, 3D math, and architecture to **Gemini 4 Argon** |
| `pyslick graphify` | Instant AST call-graph search, caller/callee tracing (`explain`, `flow`) without scanning |
| `pyslick ast` / `grep` | Structural AST pattern search and hybrid semantic search |
| `pyslick integrate` | One-command integration into Antigravity global & workspace skills |

**Tools:** `pyslick consult "<findings>"`, `pyslick graphify explain <symbol>`, `pyslick flow <A> <B>`
**Example:** *"Trace how saveSession is called across the codebase"* → cluster 8 (`pyslick`).

---

## 9. Security & Reverse Engineering

| Skill | What it does |
|---|---|
| `security-audit` | 6-phase source audit: recon → hunt → validate → report (`findings.json`, `REPORT.md`) |
| `reverse-engineer-anything` (REA) | Reverse engineer native binaries, ASAR, APK, WASM, PE, ELF, pyc, crash reports |
| `awesome-ctf` | CTF tool navigator: CyberChef, zsteg, Ghidra, jadx, pwntools |
| `cybertutor` | TCM 15-hour ethical hacking BM25 search, nmap/burp/hashcat recipes, mobile forensics |

**Tools:** `npx -y rea-agents@latest doctor`, `python scripts/query_ctf.py`, `python scripts/search_transcript.py`
**Example:** *"Audit this repo for auth bypasses"* → cluster 9 (`security-audit`).

---

## 10. Android & Mobile (`pnpm-android`)

| Capability | What it does |
|---|---|
| `pnpm-android` | Next.js + Capacitor + PNPM standalone APK engine; handles 11 known pitfalls |
| Android CLI & Preview | CLI management (`android create/run`), Compose preview sidecar, Device Hub mirror |

**Tools:** `pnpm run build && node scripts/sync-android-assets.js && ./gradlew.bat assembleDebug`
**Example:** *"Build a standalone Android APK from Next.js"* → cluster 10 (`pnpm-android`).

---

## 11. Knowledge, Vision & Data

| Skill | What it does |
|---|---|
| `obsigravity` | Generate Obsidian `.canvas` mindmaps (hub-spoke, linear, PARA) |
| `segment-anything` | SAM / MobileSAM zero-shot image segmentation & spatial landmark mapping |
| `neural-math-animator` | MathBERT + PyTorch compiler: exam formulas to SVG animations |
| `slides` | Chart.js HTML presentations from design tokens |
| `banner-design` | Multi-platform banner generation across 22 styles |
| `ui-ux-pro-max` | UX intelligence engine: 79 styles, 192 palettes, 74 font pairings, 119 UX rules |

**Tools:** `python scripts/build_master_career_canvas.py`, `sam "photo.jpg" --spatial`, `python scripts/search.py`
**Example:** *"Make an Obsidian canvas from my study notes"* → cluster 11 (`obsigravity`).

---

## 12. Frontier AI Stack Router (`frontier-ai-stack`)

| Skill | What it does |
|---|---|
| `frontier-ai-stack` | Unified decision matrix for Graphify, LlamaIndex, BM25, DSPy, PySlick, inflect, spaCy, SAM, Spatial, GDrive |

**Tools:** `graphify update`, `rank-bm25`, `dspy.ChainOfThought`, `Levenshtein.ratio`
**Example:** *"I have 40 PDFs of exam questions, build a question bank"* → cluster 12 (`frontier-ai-stack`).

---

## Master Dispatch Rule

| User Request | Load Cluster |
|---|---|
| "how does Antigravity do X" / "create an automation" | **1** (Platform) |
| "call Gemini / Drive / build an agent" | **2** (Google APIs) |
| "build UI with 21st / sketch / find component" | **3** (`21st`) |
| "this looks AI-made / generic / redesign" | **4** (`hallmark`) |
| "brand / tokens / shadcn / HIG review" | **5** (`design`) |
| "animate / GSAP / scroll / Framer / kinetic" | **6** (`animation`) |
| "modern web / Chrome extension / button won't click" | **7** (`spatial`) |
| "trace code / ask Argon" | **8** (`pyslick`) |
| "security audit / reverse a binary / CTF" | **9** (Security) |
| "Android / Capacitor / APK" | **10** (`pnpm-android`) |
| "mindmap / segment image / math animation / slides" | **11** (Knowledge & Vision) |
| "which tool for PDFs / BM25 / DSPy" | **12** (`frontier-ai-stack`) |
