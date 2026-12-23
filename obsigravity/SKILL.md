---
name: obsigravity
description: "Architect, synthesize, and dynamically generate Obsidian Second Brain mindmaps (.canvas files), visual knowledge graphs, and interconnected concept trees from raw notes, syllabus tracks, transcripts, and codebases. Use whenever the user asks to create a second brain map, build or update an Obsidian canvas, map notes, visualize knowledge graphs, or connect vault concepts."
version: 1.0.0
---

# 🧠 Obsigravity: Second Brain & Obsidian Canvas Mindmap Generator

**Obsigravity** is an autonomous Antigravity skill engineered to synthesize complex personal knowledge, career roadmaps, technical notes, and video transcripts into interconnected **Obsidian Second Brain Mindmaps (`.canvas` files)**.

---

## 🎯 When to Trigger This Skill

- **Second Brain Mindmap Generation**:
  - *"Create a second brain map of my notes / career / cybersecurity."*
  - *"Generate an Obsidian canvas showing the connections between my notes."*
  - *"Map out this syllabus into a visual mindmap."*
- **Canvas Synthesis & Graph Refactoring**:
  - Updating existing canvases (`canvas/*.canvas`) with new nodes, cards, or edges.
  - Converting linear markdown notes or JSON curriculums into 2D spatial layouts (Hub-and-Spoke, Timeline Flow, or PARA Matrix).
- **Obsidian Vault Interconnection**:
  - Creating `[[Wikilinks]]` between related cards and embedding markdown note previews into canvas cards.
  - Synchronizing the visual canvas with the live Obsigravity sidebar daemon.

---

## 📐 Obsidian Canvas Specification (.canvas)

Obsidian Canvas files are pure JSON documents with two primary arrays: `nodes` and `edges`.

### 1. Color Palette Standards
Obsidian Canvas natively supports 6 discrete color indices:
- `"1"`: **Red** ➔ Urgent milestones, core vulnerabilities, root exploits.
- `"2"`: **Orange** ➔ In-progress sprints, active investigations, secondary objectives.
- `"3"`: **Yellow** ➔ Core foundations, certifications, networking knowledge.
- `"4"`: **Green** ➔ Completed modules, verified flags, masteries.
- `"5"`: **Cyan** ➔ Reference manuals, cheatsheets, external tools, databases.
- `"6"`: **Purple** ➔ Apex vision, terminal degrees, tenured professorships, high-level strategy.

### 2. Node Schema
```json
{
  "id": "unique-node-id",
  "type": "text",
  "x": 0,
  "y": 0,
  "width": 380,
  "height": 240,
  "color": "3",
  "text": "## 🌐 Node Title\n- Description\n- Wikilink: [[Related_Note]]\n- `nmap -sV`"
}
```
*Note types: `text` (markdown cards), `file` (embeds existing `.md` note), `link` (external URL), `group` (bounding box).*

### 3. Edge Schema
```json
{
  "id": "edge-id-1-to-2",
  "fromNode": "node-1",
  "fromSide": "bottom",
  "toNode": "node-2",
  "toSide": "top",
  "color": "3",
  "label": "Prerequisite"
}
```
*Valid side anchors: `"top"`, `"bottom"`, `"left"`, `"right"`.*

---

## 🛠️ Spatial Layout Architectures

When generating a Second Brain map, select the layout best suited to the objective:

### Layout A: Hub-and-Spoke (Central Vision / Apex Mindmap)
- **Center (`x=0, y=0`)**: The Core Master Vision / Apex Goal.
- **Inner Orbit (`radius=600px-900px`)**: 4 to 8 primary foundational pillars (e.g. Civil Service, Pentesting, Fullstack, Hardware).
- **Outer Satellite Clusters (`radius=1400px+`)**: Specific actionable tasks, tool recipes, and day-by-day sprint cards.

### Layout B: Linear / Phase Progression (Roadmaps & Syllabi)
- **Columns (X-Axis)**: Phases or weeks arranged left-to-right (`x = 0, 450, 900, 1350...`).
- **Rows (Y-Axis)**: Progressive difficulty or daily cards arranged top-to-bottom.
- **Edges**: Directional flow arrows (`fromSide: "bottom"`, `toSide: "top"` or `"right"` to `"left"`).

### Layout C: PARA Knowledge Graph Matrix
- Group 1 (`x: -800, y: -600`): **Projects** (Active goals with deadlines).
- Group 2 (`x: 400, y: -600`): **Areas** (Ongoing standards: Health, Finances, Hardware).
- Group 3 (`x: -800, y: 400`): **Resources** (Cheatsheets, transcripts, tool guides).
- Group 4 (`x: 400, y: 400`): **Archives** (Completed milestones, passed exams).

---

## ⚡ Automated Canvas Generation Recipe (Python)

To generate or update a canvas programmatically:

```python
import json
from pathlib import Path

def create_second_brain_canvas(output_path, title, nodes_data, edges_data):
    canvas_structure = {
        "nodes": nodes_data,
        "edges": edges_data
    }
    
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(canvas_structure, f, indent=2)
    print(f"[+] Second Brain Mindmap written to {output_path}")
```

### Pre-configured Workspace Generators & Semantic Engines
- **331-Node Master Canvas & HTML Sync**: `python scripts/sync_mindmaps.py`
  - Unifies 301 Roadmap.sh nodes + 30 Daily Sprint Challenge nodes + 22 YouTube Masterclass courses.
  - Outputs to: `data/enriched_second_brain.json`, `canvas/301_Curated_Cybersecurity_Nodes.canvas`, `canvas/Second_Brain_Master_Knowledge_Graph.canvas`, and `dashboard/second_brain_graph.html`.
- **Hybrid BM25 + Dense Semantic Vector + GitHub Live Crawler**: `python scripts/semantic_mindmap_updater.py`
  - Query: `python scripts/semantic_mindmap_updater.py --query "<term>"` (blends BM25 token matching with Vector Cosine similarity via Reciprocal Rank Fusion, plus live GitHub repository lookup).
  - Sync: `python scripts/semantic_mindmap_updater.py --sync` (re-syncs all canvases, standalone graphs, and offline HUD bundles).
- **Master Apex Mindmap**: `python scripts/build_apex_canvas.py`
  - Outputs to: `canvas/Master_Career_Civil_Service_Mindmap.canvas`
- **Cybersecurity 30-Day Sprint**: `python scripts/build_obsidian_canvas.py`
  - Outputs to: `canvas/Cybersecurity_Roadmap.canvas`
- **Master Career Canvas**: `python scripts/build_master_career_canvas.py`

---

## ⚡ 100% Offline HUD Execution
The CyberTutor Main HUD (`dashboard/index.html`) is completely offline-first:
- Double-clicking `dashboard/index.html` loads all 30 days, 301 taxonomy nodes, 13 Obsidian notes with full markdown text, and 331-node canvas cards directly via `offline_bundle.js` without requiring an active server.
- Clicking any note in the Vault Explorer opens an in-app reader modal, as well as an `obsidian://` direct link.

---

## 🔗 Live Integration with Obsigravity Plugin
1. Canvases generated in `canvas/*.canvas` can be opened instantly in Obsidian.
2. The **Obsigravity Plugin** (`.obsidian/plugins/obsigravity/`) reads active notes and canvases directly.
3. Sir can highlight any canvas card or active note and press **"Attach Active Note"** in the sidebar to ask J.A.R.V.I.S. to expand, refactor, or generate sub-branch nodes on demand.
