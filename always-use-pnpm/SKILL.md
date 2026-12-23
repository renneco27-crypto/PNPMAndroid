---
name: always-use-pnpm
description: Always use pnpm instead of npm or yarn for installing dependencies, running scripts, and launching frontend dev servers to avoid node_modules disk bloat.
---

# Always Use `pnpm` (Zero `node_modules` Bloat)

Whenever installing packages, scaffolding frontend apps, running build scripts, or booting local dev servers in JavaScript/TypeScript workspaces:

1. **Default to `pnpm` for every command**:
   - Install dependencies: `pnpm install` (never `npm install` or `yarn`)
   - Add packages: `pnpm add <pkg>` / `pnpm add -D <pkg>`
   - Run scripts / dev servers: `pnpm dev`, `pnpm build`, `pnpm --dir <path> run <script>`
   - One-off CLI tools: `pnpm dlx <tool>` (instead of `npx`)
2. **Why**: `pnpm` stores every package once in the global content-addressable store (`%LOCALAPPDATA%\pnpm`) and hard-links into projects, preventing multi-gigabyte `npm-cache` and duplicate `node_modules` bloat on `C:`.
3. **Exception**: Only fall back to `npm` if a third-party build script explicitly hardcodes `npm` or breaks under `pnpm`'s strict `node_modules` hoisting (in which case prefer adding `shamefully-hoist=true` to `.npmrc` with `pnpm` first).
4. **Maintenance**: Never delete `%LOCALAPPDATA%\pnpm` blindly; use `pnpm store prune` only to clear unreferenced packages, and keep browser tooling (`puppeteer`, `playwright`, `chrome-devtools-mcp`) intact for frontend work.
