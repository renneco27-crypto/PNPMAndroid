---
name: client-audit
description: Scrapes the full Antigravity conversation transcript (transcript.jsonl), the past 100 Git commits/diffs (git log -n 100), and/or Graphify knowledge graphs to extract every feature, UX pivot, logic change, business rule, and edge case, then delegates focused single-responsibility subagents (so no detail is skipped) to generate a client-ready Word (.docx) technical audit/workflow document, a conversational Live Presentation Script (.docx), and a formula-driven Scenario Simulation Excel Workbook (.xlsx, plus native .xls import workbook when applicable), followed by an independent coverage audit gate.
---

# Client Audit & Technical Workflow Generator

Use this skill whenever the user asks to:
- Scrape or audit the conversation history (`transcript.jsonl`) and past 100 Git commits
- Document every feature, UX change, bug fix, and verification check for a client
- Explain the custom tech stack, frontend/backend API architecture, and SQL DDL/database schema with real code snippets in a `.docx` deliverable
- Generate a formula-driven **Scenario Simulation Excel Workbook (`.xlsx`)** that simulates every scenario, workflow, math rule, and edge case in the project.

## Workflow

1. **Scrape the Conversation Transcript, Past 100 Git Commits & Graphify Map**
   Run the bundled scraper on the active conversation's `transcript.jsonl`:
   ```bash
   python ~/.gemini/config/skills/client-audit/scripts/scrape_transcript.py \
     "<appDataDir>/brain/<conversation-id>/.system_generated/logs/transcript.jsonl" \
     --out "<scratch>/audit_summary.json"
   ```
   AND inspect up to the **past 100 Git commits** and diffs (and optionally run **Graphify** if available to map the codebase architecture & call graph) so no commit-level change or edge case is missed:
   ```bash
   git log -n 100 --oneline > "<scratch>/git_last_100_commits.txt"
   git log -n 100 --reverse --stat --format="===COMMIT===%n%H|%ad|%s" --date=iso > "<scratch>/git_commits_stat.txt"
   git log --reverse -n 40 --patch --stat -- "*.js" "*.py" "*.html" "*.css" "*.sql" "requirements.txt" > "<scratch>/git_recent_diffs.txt"
   ```
   This extracts:
   - Chronological `user_requests` (every prompt and UX feedback)
   - `files_modified` (every `edit_file` / `write_file` target)
   - Past 100 `git log` commit titles, stats, changed files, and actual code diffs (plus Graphify structural map when used)
   - `debug_checks` (every `run_command` test/lint/HTTP check and its exit status / output)

2. **Delegate Focused, Single-Responsibility Subagents (Anti-Skipping Rule)**
   Subagents skip important details when given too many tasks in a single prompt. Always split the deliverable generation into **separate, focused subagent invocations** rather than bundling everything into one agent:
   - **Subagent A (`research` — Code, Past-100-Commits & Transcript Analyst)**: Reads `<scratch>/audit_summary.json`, `<scratch>/git_last_100_commits.txt`, `<scratch>/git_commits_stat.txt`, Graphify outputs (if generated), core architecture files, and SQL schemas, and returns a complete, numbered inventory of (1) every commit & diff summary, (2) every feature & file, (3) every "Because of What → What Changed" UX/logic pivot, (4) every math formula & boolean rule, and (5) every testable user/system scenario & edge case.
   - **Subagent B (`self` — Technical Audit `.docx` + Diagram Builder)**: Uses the verified inventory from Subagent A to render the high-DPI architecture diagram PNG and build `<Project>_Technical_Audit.docx` with zero skipped commits or features.
   - **Subagent C (`self` — Live Presentation Script `.docx` Builder)**: Uses the verified inventory from Subagent A to build `<Project>_Presentation_Script.docx` in a natural conversational presenter tone covering every feature, commit diff, UX pivot, math formula, and boolean rule.
   - **Subagent D (`self` — Scenario Simulation Excel Workbook Builder)**: Uses the verified inventory from Subagent A to build `<Project>_Scenario_Simulator.xlsx` (using `openpyxl` with live Excel formulas, interactive policy/control inputs, domain tabs, and a `Scenario_Matrix` traceability tab covering every scenario from the past 100 commits), plus a companion natively importable `.xls` workbook if the project includes a custom SpreadsheetML importer.
   - **Subagent E (`research` — Independent Coverage Cross-Check Gate)**: Cross-checks the generated `.docx` files AND the `.xlsx`/`.xls` scenario workbook(s) against `audit_summary.json` and `git_last_100_commits.txt` to verify 100% coverage before delivery.

2. **Inspect Core Project Artifacts**
   Read only the key architectural files needed to ground every code snippet in verified file contents:
   - Entry HTML & layout shell
   - State store & domain logic
   - Backend server, environment config, DB adapter, and API service
   - SQL DDL schema (`schema.sql`) and automated test suite

3. **Generate Visual Workflow Diagram**
   Use `matplotlib` / `PIL` to render a clean, high-DPI architecture & build-workflow PNG showing:
   - Client Request -> UX Audit -> Modular Implementation -> Automated Verification (`node --check` / `node --test` / HTTP) -> Client Deliverable
   - Runtime data flow: UI Panels -> Reactive Store -> Dual-Mode Persistence (`localStorage` / REST API / SQL) + Excel/Document Engines.

4. **Build the Client-Ready Word Document (`.docx`)**
   Use `python-docx` to generate a structured `.docx` in the workspace root containing:
   - **Title & Executive Summary**
   - **Custom Tech Stack & Rationale** (why each layer was chosen for the client's constraints)
   - **End-to-End Architecture & Workflow Diagram** (embedded PNG)
   - **Frontend Architecture & Code Walkthrough** (real code snippets from store, motion, panels)
   - **Backend API, Clean-URL Server & Environment Layer** (real code snippets)
   - **Database Schema (SQL DDL) & Excel Round-Trip Mapping** (real `CREATE TABLE` DDL)
   - **Complete Feature Inventory ("Every Feature Added & Why")** (exhaustive list of every feature built across the session and the registrar/client problem it solves)
   - **Complete UX & Logic Change Log ("Because of What → What Changed")** (exhaustive chronological mapping from `audit_summary.json` showing the exact trigger/problem and the resulting code/UX change)
   - **Automated Debug & Verification Log** (every `node --check`, `node --test`, and HTTP verification run)

5. **Build a Separate Live Presentation Script (`.docx`)**
   Generate a companion `<Project>_Presentation_Script.docx` written in a **natural, conversational read-aloud presenter tone** with `[Presenter Cue: ...]` stage directions so the user can present it live in front of clients or panelists:
   - Explain the custom tech stack and why it was chosen
   - Walk through **every feature added and why**
   - Explain **what happened during UX testing** ("because of what → what was changed")
   - Break down the **exact math formulas, aggregations, state transitions, and boolean logic** (e.g., KPI sums/filters, clearance hold booleans, grading bounds/remarks, dirty-state save button comparison, deduplication keys, auth/hash checks) in plain spoken language.
   - If the target `.docx` is locked by Word (`PermissionError`), write to a clean fallback filename (e.g., `*_Full.docx`) instead of failing.

6. **Build the Comprehensive Scenario Simulation Excel Workbook (`.xlsx`)**
   Using `openpyxl` (and grounded in the past 100 commits / Graphify map / domain services), generate `<Project>_Scenario_Simulator.xlsx` in the workspace root so the client or QA reviewer can interactively simulate every scenario in the system:
   - **`Control_Dashboard` tab**: Editable policy/parameter cells (highlighted in input blue) + live formula-driven KPIs (`SUM`, `SUMIF`, `COUNTIF`, `COUNTIFS`) and category/department rollups.
   - **Domain Data & Simulation tabs**: One tab per core entity/workflow (e.g., Catalog, Members, Loans, Reservations, Scanner/State Machine, Clearance/Settlement, Calendar) populated with synthetic test rows covering every happy path, boundary condition, guard/rejection, and math formula using **live Excel formulas** (never hardcoded derived values).
   - **`Scenario_Matrix` tab**: Complete traceability matrix mapping every scenario across the past 100 commits (`Scenario ID`, `Module / Panel`, `Commit Ref(s)`, `Scenario Name`, `Preconditions / Input`, `Formula / Business Rule`, `Expected System Behavior`, `Simulated In Tab`, `Status`).
   - **Companion Native Import Workbook (when applicable)**: If the app includes a custom SpreadsheetML (`.xls`) or CSV importer, also generate a companion natively importable workbook (e.g., `<Project>_Full_Scenario_Import.xls`) and verify it directly against the project's parser.

7. **Mandatory Subagent Auto-Audit Gate (Before Delivering)**
   Never hand a client audit `.docx`, presentation script, or scenario Excel workbook to the user without first running an independent `research` subagent cross-check:
   - Invoke `research` with the generated `audit_summary.json`, `git_last_100_commits.txt`, the generator script(s), and the workspace file list.
   - Have the subagent verify **100% coverage** of:
     1. Every file in `files_touched` and every module/panel in the codebase
     2. Every user request / UX pivot in `user_requests` ("Because of What → What Changed")
     3. Every math formula, sorting rule, validation bound, and boolean check in the presentation script and Excel formulas
     4. Every feature and edge case across the past 100 commits, migrations, and deploy/config files (e.g., `package.json`, `supabase_migration.sql`, custom seed workbooks).
   - Patch any gaps the subagent finds and regenerate the `.docx` and `.xlsx`/`.xls` deliverables before responding to the user.
