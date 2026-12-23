---
name: emergent-unpack
description: >-
  Unpacks, validates, edits, and repacks large single-file HTML exports from
  Emergent or StylePeek (multi-MB React/Three.js/Tailwind bundles with inline
  Base64 asset caches) into small AI-editable files without context bloat or
  model collapse. Use whenever the user shares a large single-file HTML export
  from Emergent/StylePeek to fix bugs, modify UI/code, validate JS/CSS/HTML
  syntax, or repack into a standalone HTML file.
---

# Emergent Single-File HTML Unpacker & Validator

Large single-file exports from Emergent / StylePeek are typically 5–20 MB because they inline Base64 assets (`sp-network-replay`), minified vendor libraries (React, Three.js, Framer Motion), and static payloads inside one `.html` file. **Never** read the raw multi-MB `.html` directly or slice it into arbitrary fixed-size character chunks—always unpack it first.

Helper script: [emergent_unpack.py](./scripts/emergent_unpack.py)

## Workflow

### 1. Unpack & Auto-Validate
Run the unpacker on the downloaded `.html` file:

```powershell
python "C:\Users\yuze2\.gemini\config\skills\emergent-unpack\scripts\emergent_unpack.py" "<path/to/export.html>"
```

Optional flags:
- `--out-dir <folder>` — choose output folder (defaults to `<stem>-modular`)
- `--deobfuscate` — enable `webcrack` deobfuscation + sandboxed `node:vm` custom cipher (ROT/XOR/Base64/`String.fromCharCode`) string folding for obfuscated bundles
- `--strict-html` — also run `html-validate` (pure Node.js HTML5 spec linter, no Java required)
- `--no-unminify`, `--no-annotate`, `--no-assets`, `--no-format`, `--no-graphify` — opt out of individual stages

This automatically:
- Separates Base64 asset caches into `data-payload.js`, indexes every embedded asset into `src/ASSETS_MANIFEST.md`, decodes any embedded 3D `.glb` models to `assets/*.glb`, and runs `gltf-transform inspect --format md` into `src/*.GLB_INSPECT.md` so AI and Graphify can read 3D meshes, materials, textures, and animations in plain Markdown
- Extracts `<style>` blocks into `styles.css` and removes remote `<base href="http...">` tags so local `./` paths work on `file://` and `localhost`
- Splits the main bundle 3 ways into `vendor/vendor-prefix.js` (minified vendor libs) + `src/app.js` (**`webcrack` AST-unminified + Prettier multi-line formatted + Babel behavioral JSDoc annotations** `/** @symbol ... @renders ... @strings ... @calls ... */`) + `vendor/vendor-suffix.js` (closing IIFE wrapper), keeping `app.bundle.js` synced
- Generates `src/SYMBOL_GRAPH.md` mapping every minified symbol (`Yx`, `Kx`, `Jx`, etc.) to its exact line number, inferred role (`ReactComponent`, `ThreeJSWorld`, `CanvasProcedural`, `MathOrGeometryHelper`), UI text strings, rendered DOM tags, React hooks, WebGL/DOM APIs, and caller/callee graph
- Extracts `window.__*` data blobs into `payloads/` and small inline scripts into `helpers/`
- Writes `PROJECT_MAP.md` and `emergent-manifest.json`
- Runs JS (`node --check` V8 parser), CSS (braces/parens/quotes/comments), HTML (tag balance + local link existence), and 3-way bundle parity checks
- Runs `graphify update <out-dir>/src --force` (0 LLM tokens) and **automatically enriches `src/graphify-out/graph.json`** with behavioral symbol labels/UI strings (`SYMBOL_GRAPH.md`), 3D `.glb` mesh nodes (`*.GLB_INSPECT.md`), and formatted payload sections (`payloads/*.js`) — so `graphify query "<natural language>"` immediately finds minified components, UI text, 3D meshes, and site payloads!
- Automatically activates `webcrack` + sandboxed `node:vm` deobfuscation if obfuscator patterns (`_0x...` or `fromCharCode`/`charCodeAt` cipher loops) are detected (or force with `--deobfuscate`).

### 2. Read `PROJECT_MAP.md`, `src/SYMBOL_GRAPH.md` & `src/ASSETS_MANIFEST.md` First
Open `<stem>-modular/PROJECT_MAP.md`, `src/SYMBOL_GRAPH.md`, and `src/ASSETS_MANIFEST.md` (plus any `src/*.GLB_INSPECT.md` and `src/graphify-out/GRAPH_REPORT.md`) to locate any minified component or 3D mesh/material before reading `src/app.js`:
- **Edit ONLY**: `index.html`, `src/app.js`, `styles.css`, and small `helpers/*.js`
- **NEVER open or read**: `data-payload.js`, `vendor/vendor-prefix.js`, `vendor/vendor-suffix.js`, `app.bundle.js`, or large `payloads/*.js`
- **Query the graph**: `graphify query "<question>" --graph "<stem>-modular/src/graphify-out/graph.json"`

### 3. Rebuild, Syntax-Check & Refresh Graphify After Every Edit
Whenever `src/app.js`, `styles.css`, or `index.html` is edited, run:

```powershell
python "C:\Users\yuze2\.gemini\config\skills\emergent-unpack\scripts\emergent_unpack.py" --rebuild "<stem>-modular"
```

- Re-concatenates `vendor/vendor-prefix.js + src/app.js + vendor/vendor-suffix.js -> app.bundle.js` (strict LF newlines)
- Runs full JS (`node --check`), CSS, HTML, and bundle-sync validation
- Automatically refreshes `src/graphify-out/` via `graphify update` when checks pass
- Exits with code `1` and prints exact file/line errors if any syntax error was introduced

To run checks without rebuilding:

```powershell
python "C:\Users\yuze2\.gemini\config\skills\emergent-unpack\scripts\emergent_unpack.py" --check "<stem>-modular"
# Add --strict-html for full HTML5 spec linting via html-validate
```

### 4. Repack to Single Standalone HTML (When Ready to Ship)
Once verified in the browser (`<stem>-modular/index.html`), repack into one self-contained offline `.html` file:

```powershell
python "C:\Users\yuze2\.gemini\config\skills\emergent-unpack\scripts\emergent_unpack.py" --pack "<stem>-modular" -o "<name>_fixed.html"
```

Packing automatically runs `--rebuild` and all syntax checks first and **aborts** if any check fails.

## Editing Gotchas for Minified Emergent Bundles
- **Minified React scope**: In Webpack-minified components inside `src/app.js`, the outer-scope variable `e` is often React (e.g., `(0,e.useState)`). Never shadow `e` as a component props parameter if hooks are called inside—use `_p` or `props`.
- **Closure continuity**: `src/app.js` is the tail of the bundle IIFE (`vendor/vendor-prefix.js + src/app.js`). Always verify with `--rebuild` (which runs `node --check` on the combined `app.bundle.js`) rather than running `node --check` on `src/app.js` alone.
- **Custom CSS**: The extracted `styles.css` only contains Tailwind classes used in the original build. For new styles not already in `styles.css`, add explicit rules to `styles.css` or use inline `style={{...}}`.
