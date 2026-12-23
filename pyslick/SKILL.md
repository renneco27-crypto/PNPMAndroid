---
name: pyslick
description: Consult Gemini 4 Argon for high-reasoning tasks (3D WebGL, complex UI math, architectural decisions, performance) via PySlick CLI, and navigate codebase AST call-graphs with zero file scanning.
---

# PySlick & Gemini 4 Argon Consultation Suite

Use `pyslick` to delegate complex reasoning, 3D graphics math, and architecture to **Gemini 4 Argon**, and perform instant AST call-graph navigation.

---

## 1. Consultation Workflow (`/argon` & `/pyslick`)
For complex debugging, 3D shaders, or heavy architectural decisions:
1. **Extract Evidence First:** Use `pyslick graphify`, `pyslick grep`, or local file tools to locate relevant files and code blocks.
2. **Consult Argon:** Hand the gathered evidence and task directive to Argon:
   ```bash
   # Autonomous agent consultation (packs AST context and grants local tool execution)
   pyslick consult "<summary of findings, target file paths, important code snippets, and directive>"

   # Consult with visual screenshot or 3D render
   pyslick consult "<directive>" --image "path/to/screenshot.png"
   ```
3. **Direct Questioning:**
   ```bash
   pyslick ask "<question with file context and code snippets>"
   ```
4. **Integrate Solution:** Integrate Argon's generated patch or solution into the workspace and verify with tests.

---

## 2. Instant Code Intelligence (AST & Graphify)
Zero-scanning repository queries powered by AST index:

```bash
# Search functions, classes, or symbols across repo
pyslick graphify "<query>"

# Explain a symbol and its caller/callee relationships
pyslick graphify explain <symbolName>

# Trace the exact call chain between two functions
pyslick graphify flow <funcA> <funcB>

# Search syntax tree patterns
pyslick ast '<pattern>' [file]

# Hybrid semantic + AST scope search
pyslick grep "<natural language query>"
```

---

## 3. Tool Registration
Register PySlick and slash commands across all agent environments:
```bash
pyslick integrate
```
