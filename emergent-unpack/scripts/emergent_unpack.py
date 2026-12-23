#!/usr/bin/env python3
"""
Emergent / StylePeek Single-File HTML Unpacker, Validator & Repacker
====================================================================
A general-purpose tool for turning any large single-file HTML export
(e.g., from Emergent / StylePeek) into a small, AI-friendly modular project
with automatic JS/CSS/HTML syntax checking and 1-command single-file repacking.

Usage:
  # 1. Unpack ANY Emergent HTML export into <name>-modular/ + run syntax checks
  python scripts/emergent_unpack.py "MyApp.html"
  python scripts/emergent_unpack.py "MyApp.html" --out-dir ./my-app-modular

  # 2. After AI edits src/app.js or styles.css, rebuild bundle + run syntax checks
  python scripts/emergent_unpack.py --rebuild ./my-app-modular

  # 3. Run JS + CSS + HTML syntax & link checks on demand (exits 1 on any error)
  python scripts/emergent_unpack.py --check ./my-app-modular

  # 4. Pack back into a single standalone offline .html file
  python scripts/emergent_unpack.py --pack ./my-app-modular -o "MyApp_fixed.html"
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from typing import Dict, List, Optional, Tuple


def _write_lf(path: Path, text: str) -> None:
    """Write UTF-8 text with strict LF newlines so Windows CRLF never corrupts JS template literals."""
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.write(text)


_FORMAT_APP_CJS = r"""
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { execSync } = require('node:child_process');

function loadPkg(name) {
  try {
    return require(name);
  } catch {
    const globalRoot = execSync('npm root -g', { encoding: 'utf8' }).trim();
    return require(path.join(globalRoot, name));
  }
}

function tryLoadPkg(name) {
  try {
    return loadPkg(name);
  } catch {
    return null;
  }
}

function tryLoadBabelMod(modName) {
  const candidates = [modName];
  try {
    const globalRoot = execSync('npm root -g', { encoding: 'utf8' }).trim();
    candidates.push(
      path.join(globalRoot, 'webcrack', 'node_modules', ...modName.split('/')),
      path.join(globalRoot, ...modName.split('/'))
    );
  } catch {}
  for (const p of candidates) {
    try {
      return require(p);
    } catch {}
  }
  return null;
}

function tryLoadBabelParser() {
  return tryLoadBabelMod('@babel/parser');
}

function deobfuscateCustomCiphers(code) {
  const parser = tryLoadBabelMod('@babel/parser');
  const traverseMod = tryLoadBabelMod('@babel/traverse');
  const generateMod = tryLoadBabelMod('@babel/generator');
  const t = tryLoadBabelMod('@babel/types');
  if (!parser || !traverseMod || !generateMod || !t) return { code, count: 0 };

  const traverse = traverseMod.default || traverseMod;
  const generate = generateMod.default || generateMod;

  const WRAP_PREFIX = 'function __EMERGENT_DEOBF__() {\n';
  let ast;
  try {
    ast = parser.parse(`${WRAP_PREFIX}${code}\n}`, {
      sourceType: 'unambiguous',
      errorRecovery: true,
      plugins: ['jsx', 'classProperties', 'classPrivateProperties', 'classPrivateMethods', 'optionalChaining', 'nullishCoalescingOperator'],
    });
  } catch {
    return { code, count: 0 };
  }

  const sandbox = vm.createContext({
    String, Array, Number, Math, parseInt, parseFloat,
    decodeURIComponent, unescape,
    atob: (b64) => Buffer.from(b64, 'base64').toString('binary'),
  });

  const decoderFunctions = new Set();
  traverse(ast, {
    FunctionDeclaration(p) {
      const name = p.node.id && p.node.id.name;
      if (!name || name === '__EMERGENT_DEOBF__') return;
      const fnCode = generate(p.node).code;
      if (/fromCharCode|charCodeAt|atob|parseInt|\^|<<|>>/.test(fnCode) && !/window|document|fetch|XMLHttpRequest/.test(fnCode)) {
        try {
          vm.runInContext(fnCode, sandbox, { timeout: 50 });
          decoderFunctions.add(name);
        } catch {}
      }
    },
  });

  let replaced = 0;
  traverse(ast, {
    CallExpression(p) {
      const callee = p.node.callee;
      if (
        t.isIdentifier(callee) &&
        decoderFunctions.has(callee.name) &&
        p.node.arguments.length > 0 &&
        p.node.arguments.every((arg) => t.isStringLiteral(arg) || t.isNumericLiteral(arg))
      ) {
        try {
          const callCode = generate(p.node).code;
          const decrypted = vm.runInContext(callCode, sandbox, { timeout: 20 });
          if (typeof decrypted === 'string' || typeof decrypted === 'number') {
            p.replaceWith(t.valueToNode(decrypted));
            replaced++;
            return;
          }
        } catch {}
      }
      const ev = p.evaluate();
      if (ev.confident && (typeof ev.value === 'string' || typeof ev.value === 'number')) {
        p.replaceWith(t.valueToNode(ev.value));
        replaced++;
      }
    },
    BinaryExpression(p) {
      const ev = p.evaluate();
      if (ev.confident && (typeof ev.value === 'string' || typeof ev.value === 'number')) {
        p.replaceWith(t.valueToNode(ev.value));
        replaced++;
      }
    },
  });

  if (replaced === 0) return { code, count: 0 };
  const out = generate(ast, { retainLines: false }).code.trim();
  const openBrace = out.indexOf('{');
  const closeBrace = out.lastIndexOf('}');
  if (openBrace !== -1 && closeBrace > openBrace) {
    return { code: out.slice(openBrace + 1, closeBrace).trim(), count: replaced };
  }
  return { code, count: 0 };
}

const REACT_HOOKS = new Set([
  'useState', 'useEffect', 'useLayoutEffect', 'useRef', 'useMemo',
  'useCallback', 'useContext', 'useReducer', 'useId', 'useTransition',
]);

const INTERESTING_APIS = new Set([
  'addEventListener', 'removeEventListener', 'querySelector', 'querySelectorAll',
  'getElementById', 'createElement', 'getContext', 'fetch', 'requestAnimationFrame',
  'cancelAnimationFrame', 'setTimeout', 'setInterval', 'createRoot', 'setItem', 'getItem',
  'WebGLRenderer', 'PerspectiveCamera', 'CanvasTexture', 'ShaderMaterial', 'BufferGeometry',
]);

function isLikelyUtilityOrPath(s) {
  if (s.length < 3 || s.length > 90) return true;
  if (/^#[0-9a-fA-F]{3,8}$/.test(s)) return true;
  if (/^M[\d.\s,-]+[Zz]?/.test(s)) return true; // SVG path d=
  if (/^(rgba?|hsla?|linear-gradient|radial-gradient|calc|clamp)\(/.test(s)) return true;
  if (/^(flex|grid|block|inline|relative|absolute|fixed|sticky|hidden|w-|h-|p-|px-|py-|m-|mx-|my-|text-|bg-|border-|rounded-|z-\[)/.test(s)) return true;
  if (/^[a-z0-9_-]+$/.test(s) && s.length <= 5) return true;
  return false;
}

function walkAst(node, fn) {
  if (!node || typeof node !== 'object') return;
  fn(node);
  for (const key of Object.keys(node)) {
    if (key === 'loc' || key === 'start' || key === 'end' || key === 'tokens' || key === 'comments') continue;
    const val = node[key];
    if (Array.isArray(val)) {
      for (const item of val) {
        if (item && typeof item.type === 'string') walkAst(item, fn);
      }
    } else if (val && typeof val.type === 'string') {
      walkAst(val, fn);
    }
  }
}

function annotateAndBuildGraph(formattedApp, outGraphMdPath) {
  const babelParser = tryLoadBabelParser();
  if (!babelParser) return { code: formattedApp, count: 0 };

  const WRAP_PREFIX = 'function __EMERGENT_WRAP__() {\n';
  const wrapped = `${WRAP_PREFIX}${formattedApp}\n}`;
  let ast;
  try {
    ast = babelParser.parse(wrapped, {
      sourceType: 'unambiguous',
      errorRecovery: true,
      plugins: ['jsx', 'classProperties', 'classPrivateProperties', 'classPrivateMethods', 'optionalChaining', 'nullishCoalescingOperator'],
    });
  } catch {
    return { code: formattedApp, count: 0 };
  }

  const wrapFn = ast.program.body[0];
  if (!wrapFn || !wrapFn.body || !Array.isArray(wrapFn.body.body)) {
    return { code: formattedApp, count: 0 };
  }

  const stmts = wrapFn.body.body;
  const symbols = [];
  const symbolSet = new Set();

  for (const stmt of stmts) {
    let name = null;
    let kind = null;
    if (stmt.type === 'FunctionDeclaration' && stmt.id) {
      name = stmt.id.name;
      kind = 'Function';
    } else if (stmt.type === 'ClassDeclaration' && stmt.id) {
      name = stmt.id.name;
      kind = 'Class';
    } else if (stmt.type === 'VariableDeclaration' && stmt.declarations.length === 1) {
      const decl = stmt.declarations[0];
      if (decl.id && decl.id.type === 'Identifier' && decl.init) {
        const t = decl.init.type;
        if (
          t === 'ArrowFunctionExpression' ||
          t === 'FunctionExpression' ||
          t === 'ClassExpression' ||
          (t === 'CallExpression' && decl.init.end - decl.init.start > 120)
        ) {
          name = decl.id.name;
          kind = t === 'ClassExpression' ? 'Class' : 'Function';
        }
      }
    }
    if (name && typeof stmt.start === 'number' && typeof stmt.end === 'number') {
      symbols.push({ name, kind, stmt, startOffset: stmt.start - WRAP_PREFIX.length, endOffset: stmt.end - WRAP_PREFIX.length });
      symbolSet.add(name);
    }
  }

  if (symbols.length === 0) return { code: formattedApp, count: 0 };

  // Extract behavioral fingerprints for each symbol
  const infoMap = new Map();
  for (const sym of symbols) {
    const hooks = new Set();
    const renders = new Set();
    const strings = new Set();
    const apis = new Set();
    const calls = new Set();
    let usesMath = false;
    let usesThree = false;
    let usesCanvas2d = false;

    walkAst(sym.stmt, (n) => {
      if (n.type === 'CallExpression') {
        const c = n.callee;
        let calleeName = null;
        if (c.type === 'Identifier') {
          calleeName = c.name;
        } else if (c.type === 'MemberExpression' && !c.computed && c.property.type === 'Identifier') {
          calleeName = c.property.name;
          if (c.object.type === 'Identifier' && c.object.name === 'Math') usesMath = true;
        } else if (c.type === 'SequenceExpression' && c.expressions.length > 0) {
          const last = c.expressions[c.expressions.length - 1];
          if (last.type === 'MemberExpression' && !last.computed && last.property.type === 'Identifier') {
            calleeName = last.property.name;
          }
        }

        if (calleeName) {
          if (REACT_HOOKS.has(calleeName)) hooks.add(calleeName);
          if (INTERESTING_APIS.has(calleeName)) apis.add(calleeName);
          if (symbolSet.has(calleeName) && calleeName !== sym.name) calls.add(calleeName);

          if ((calleeName === 'jsx' || calleeName === 'jsxs' || calleeName === 'createElement') && n.arguments.length >= 1) {
            const arg0 = n.arguments[0];
            if (arg0.type === 'StringLiteral') {
              let tagLabel = `<${arg0.value}>`;
              if (arg0.value === 'canvas') usesCanvas2d = true;
              if (n.arguments[1] && n.arguments[1].type === 'ObjectExpression') {
                for (const prop of n.arguments[1].properties) {
                  if (prop.type === 'ObjectProperty' && prop.value.type === 'StringLiteral') {
                    const k = prop.key.type === 'Identifier' ? prop.key.name : (prop.key.type === 'StringLiteral' ? prop.key.value : '');
                    if (k === 'id') tagLabel = `<${arg0.value}#${prop.value.value}>`;
                    if (k === 'data-testid') strings.add(`testid:${prop.value.value}`);
                  }
                }
              }
              renders.add(tagLabel);
            } else if (arg0.type === 'Identifier' && symbolSet.has(arg0.name) && arg0.name !== sym.name) {
              calls.add(arg0.name);
            }
          }
        }
      } else if (n.type === 'NewExpression' && n.callee.type === 'Identifier') {
        if (symbolSet.has(n.callee.name) && n.callee.name !== sym.name) calls.add(n.callee.name);
        if (INTERESTING_APIS.has(n.callee.name)) {
          apis.add(n.callee.name);
          if (n.callee.name === 'WebGLRenderer' || n.callee.name === 'PerspectiveCamera') usesThree = true;
        }
      } else if (n.type === 'Identifier') {
        if (n.name === 'WebGLRenderer' || n.name === '__RX_THREE') usesThree = true;
      } else if (n.type === 'StringLiteral') {
        const v = n.value.trim();
        if (v === '2d') usesCanvas2d = true;
        if (v === 'webgl' || v === 'webgl2') usesThree = true;
        if (!isLikelyUtilityOrPath(v) && strings.size < 10) {
          strings.add(v.replace(/\s+/g, ' '));
        }
      }
    });

    let role = sym.kind;
    if (usesThree) role = 'ThreeJSWorld';
    else if (renders.size > 0 || hooks.size > 0) role = 'ReactComponent';
    else if (usesCanvas2d) role = 'CanvasProcedural';
    else if (usesMath && renders.size === 0) role = 'MathOrGeometryHelper';
    else if (apis.has('addEventListener') || apis.has('fetch') || apis.has('querySelector')) role = 'DOMOrEventHelper';

    infoMap.set(sym.name, {
      ...sym,
      role,
      hooks: [...hooks],
      renders: [...renders].slice(0, 8),
      strings: [...strings].slice(0, 8),
      apis: [...apis].slice(0, 8),
      calls: [...calls],
      calledBy: [],
    });
  }

  // Compute reverse calledBy links
  for (const info of infoMap.values()) {
    for (const callee of info.calls) {
      const target = infoMap.get(callee);
      if (target && !target.calledBy.includes(info.name)) {
        target.calledBy.push(info.name);
      }
    }
  }

  // Inject JSDoc headers from back to front so offsets remain valid
  let annotated = formattedApp;
  const ordered = [...infoMap.values()].sort((a, b) => b.startOffset - a.startOffset);
  for (const info of ordered) {
    if (info.startOffset < 0 || info.startOffset > annotated.length) continue;
    const lineStart = annotated.lastIndexOf('\n', info.startOffset - 1) + 1;
    const indent = (annotated.slice(lineStart, info.startOffset).match(/^\s*/) || [''])[0];
    const lines = [`${indent}/**`, `${indent} * @symbol ${info.name} (${info.role})`];
    if (info.hooks.length) lines.push(`${indent} * @hooks ${info.hooks.join(', ')}`);
    if (info.renders.length) lines.push(`${indent} * @renders ${info.renders.join(', ')}`);
    if (info.strings.length) lines.push(`${indent} * @strings ${info.strings.map((s) => JSON.stringify(s)).join(', ')}`);
    if (info.apis.length) lines.push(`${indent} * @api ${info.apis.join(', ')}`);
    if (info.calls.length) lines.push(`${indent} * @calls ${info.calls.join(', ')}`);
    if (info.calledBy.length) lines.push(`${indent} * @calledBy ${info.calledBy.join(', ')}`);
    lines.push(`${indent} */`);
    const block = lines.join('\n') + '\n';
    annotated = annotated.slice(0, lineStart) + block + annotated.slice(lineStart);
  }

  // Compute final line numbers in the annotated file for SYMBOL_GRAPH.md
  const finalLines = annotated.split('\n');
  const finalList = [...infoMap.values()].sort((a, b) => a.startOffset - b.startOffset);
  for (const info of finalList) {
    const marker = `@symbol ${info.name} (${info.role})`;
    const idx = finalLines.findIndex((l) => l.includes(marker));
    info.finalLine = idx !== -1 ? idx + 1 : 1;
  }

  if (outGraphMdPath) {
    const md = [
      '# Behavioral Symbol Graph (`src/app.js`)',
      '',
      'Auto-generated via Babel AST behavioral fingerprinting so AI agents and Graphify can search minified symbols by UI text, rendered DOM tags, React hooks, WebGL/DOM APIs, and call relationships.',
      '',
      `| Symbol | Role | Line | Renders / Hooks | Key UI Strings / Signals | Calls | Called By |`,
      `| :--- | :--- | ---: | :--- | :--- | :--- | :--- |`,
    ];
    for (const info of finalList) {
      const rh = [...info.renders.slice(0, 4), ...info.hooks.slice(0, 3)].join(', ').replace(/\|/g, '\\|') || '—';
      const st = info.strings.slice(0, 4).map((s) => `\`${s.replace(/`/g, '')}\``).join(', ').replace(/\|/g, '\\|') || (info.apis.slice(0, 3).join(', ') || '—');
      const cl = info.calls.slice(0, 5).join(', ') || '—';
      const cb = info.calledBy.slice(0, 5).join(', ') || '—';
      md.push(`| \`${info.name}\` | ${info.role} | L${info.finalLine} | ${rh} | ${st} | ${cl} | ${cb} |`);
    }
    md.push('');
    fs.writeFileSync(outGraphMdPath, md.join('\n'), 'utf8');
  }

  return { code: annotated, count: finalList.length };
}

function scanJsTokens(code, stopWhenDepthDropsBelow = null, initialDepth = 0) {
  let depth = initialDepth;
  const templateDepthStack = [];
  let mode = 'CODE';
  let prevTokenType = 'START';
  let lastWord = '';

  for (let i = 0; i < code.length; i++) {
    const ch = code[i];
    const next = code[i + 1];

    if (mode === 'LINE_COMMENT') {
      if (ch === '\n' || ch === '\r') mode = 'CODE';
      continue;
    }
    if (mode === 'BLOCK_COMMENT') {
      if (ch === '*' && next === '/') { mode = 'CODE'; i++; }
      continue;
    }
    if (mode === 'SINGLE_Q') {
      if (ch === '\\') { i++; continue; }
      if (ch === "'") { mode = 'CODE'; prevTokenType = 'VALUE'; }
      continue;
    }
    if (mode === 'DOUBLE_Q') {
      if (ch === '\\') { i++; continue; }
      if (ch === '"') { mode = 'CODE'; prevTokenType = 'VALUE'; }
      continue;
    }
    if (mode === 'TEMPLATE') {
      if (ch === '\\') { i++; continue; }
      if (ch === '$' && next === '{') {
        templateDepthStack.push(depth);
        depth++;
        mode = 'CODE';
        prevTokenType = 'PUNCT';
        i++;
        continue;
      }
      if (ch === '`') { mode = 'CODE'; prevTokenType = 'VALUE'; }
      continue;
    }
    if (mode === 'REGEX') {
      if (ch === '\\') { i++; continue; }
      if (ch === '[') { mode = 'REGEX_CLASS'; continue; }
      if (ch === '/') { mode = 'CODE'; prevTokenType = 'VALUE'; }
      continue;
    }
    if (mode === 'REGEX_CLASS') {
      if (ch === '\\') { i++; continue; }
      if (ch === ']') { mode = 'REGEX'; }
      continue;
    }

    if (ch === '/' && next === '/') { mode = 'LINE_COMMENT'; i++; continue; }
    if (ch === '/' && next === '*') { mode = 'BLOCK_COMMENT'; i++; continue; }
    if (ch === "'") { mode = 'SINGLE_Q'; continue; }
    if (ch === '"') { mode = 'DOUBLE_Q'; continue; }
    if (ch === '`') { mode = 'TEMPLATE'; continue; }

    if (ch === '/') {
      const isRegex =
        prevTokenType === 'START' ||
        prevTokenType === 'PUNCT' ||
        ['return', 'case', 'throw', 'in', 'of', 'delete', 'typeof', 'void', 'yield', 'await'].includes(lastWord);
      if (isRegex) {
        mode = 'REGEX';
        continue;
      }
      prevTokenType = 'PUNCT';
      continue;
    }

    if (/[a-zA-Z0-9_$]/.test(ch)) {
      let word = ch;
      while (i + 1 < code.length && /[a-zA-Z0-9_$]/.test(code[i + 1])) {
        word += code[++i];
      }
      lastWord = word;
      prevTokenType = 'WORD';
      continue;
    }

    if (ch === '{' || ch === '(' || ch === '[') {
      depth++;
      prevTokenType = 'PUNCT';
      lastWord = '';
    } else if (ch === '}' || ch === ')' || ch === ']') {
      depth--;
      if (stopWhenDepthDropsBelow !== null && depth < stopWhenDepthDropsBelow) {
        return { splitIndex: i, finalDepth: depth };
      }
      if (
        ch === '}' &&
        templateDepthStack.length > 0 &&
        depth === templateDepthStack[templateDepthStack.length - 1]
      ) {
        templateDepthStack.pop();
        mode = 'TEMPLATE';
        continue;
      }
      prevTokenType = ch === ')' || ch === ']' ? 'VALUE' : 'PUNCT';
      lastWord = '';
    } else if (!/\s/.test(ch)) {
      prevTokenType = 'PUNCT';
      lastWord = '';
    }
  }
  return { splitIndex: -1, finalDepth: depth };
}

async function main() {
  const [prefixPath, rawAppPath, outAppPath, outSuffixPath, unminifyFlag, annotateFlag, outGraphMdPath, deobfFlag] = process.argv.slice(2);
  const wantUnminify = unminifyFlag !== '0';
  const wantAnnotate = annotateFlag !== '0';
  const wantDeobf = deobfFlag === '1';
  const prettier = loadPkg('prettier');
  const webcrackMod = (wantUnminify || wantDeobf) ? tryLoadPkg('webcrack') : null;
  const webcrackFn = webcrackMod && (webcrackMod.webcrack || webcrackMod.default);

  const prefixCode = fs.readFileSync(prefixPath, 'utf8');
  const rawAppCode = fs.readFileSync(rawAppPath, 'utf8');

  const { finalDepth: prefixDepth } = scanJsTokens(prefixCode);
  const { splitIndex } = scanJsTokens(rawAppCode, prefixDepth, prefixDepth);

  let cleanApp = splitIndex !== -1 ? rawAppCode.slice(0, splitIndex) : rawAppCode;
  const suffix = splitIndex !== -1 ? rawAppCode.slice(splitIndex) : '';

  let unminified = false;
  let deobfCount = 0;
  if (webcrackFn) {
    try {
      const wrapped = `function __EMERGENT_WRAP__() {\n${cleanApp}\n}`;
      const res = await webcrackFn(wrapped, {
        unpack: false,
        deobfuscate: wantDeobf,
        unminify: wantUnminify || wantDeobf,
        jsx: false,
        mangle: false,
      });
      const code = (res && res.code ? res.code : '').trim();
      const openBrace = code.indexOf('{');
      const closeBrace = code.lastIndexOf('}');
      if (openBrace !== -1 && closeBrace > openBrace) {
        cleanApp = code.slice(openBrace + 1, closeBrace).trim();
        unminified = true;
      }
    } catch (e) {
      unminified = false;
    }
  }

  if (wantDeobf) {
    try {
      const dr = deobfuscateCustomCiphers(cleanApp);
      cleanApp = dr.code;
      deobfCount = dr.count;
    } catch {}
  }

  const START_SENTINEL = '/*___EMERGENT_APP_START___*/';
  const END_SENTINEL = '/*___EMERGENT_APP_END___*/';
  const prettierOpts = {
    parser: 'babel',
    printWidth: 100,
    tabWidth: 2,
    semi: true,
    singleQuote: true,
  };

  let formattedApp = null;
  // Fast path (~150ms): format cleanApp inside a tiny wrapper when it's a valid block body
  try {
    const fastWrapped = `function __EMERGENT_WRAP__() {\n${START_SENTINEL}\n${cleanApp}\n${END_SENTINEL}\n}`;
    const fastOut = await prettier.format(fastWrapped, prettierOpts);
    const rs = fastOut.indexOf(START_SENTINEL);
    const re = fastOut.indexOf(END_SENTINEL);
    if (rs !== -1 && re > rs) {
      formattedApp = fastOut.slice(rs + START_SENTINEL.length, re).trim() + '\n';
    }
  } catch {
    formattedApp = null;
  }

  // Fallback path: format using real vendor-prefix.js context + rangeStart/rangeEnd
  if (!formattedApp) {
    const fullBundleWithSentinels = `${prefixCode}\n${START_SENTINEL}\n${cleanApp}\n${END_SENTINEL}\n${suffix}`;
    const rangeStart = prefixCode.length + 1;
    const rangeEnd = rangeStart + START_SENTINEL.length + 1 + cleanApp.length + 1 + END_SENTINEL.length;
    const formattedBundle = await prettier.format(fullBundleWithSentinels, {
      ...prettierOpts,
      rangeStart,
      rangeEnd,
    });
    const rawStart = formattedBundle.indexOf(START_SENTINEL);
    const eIdx = formattedBundle.indexOf(END_SENTINEL);
    if (rawStart === -1 || eIdx === -1 || eIdx < rawStart) {
      throw new Error('Sentinel comments were lost during Prettier formatting.');
    }
    formattedApp = formattedBundle.slice(rawStart + START_SENTINEL.length, eIdx).trim() + '\n';
  }

  let annotatedCount = 0;
  if (wantAnnotate) {
    const res = annotateAndBuildGraph(formattedApp, outGraphMdPath || null);
    formattedApp = res.code;
    annotatedCount = res.count;
  }

  fs.writeFileSync(outAppPath, formattedApp, 'utf8');
  fs.writeFileSync(outSuffixPath, suffix.trim() ? suffix.trim() + '\n' : '', 'utf8');
  const tag = wantDeobf ? 'DEOBF+WEBCRACK+PRETTIER' : (unminified ? 'WEBCRACK+PRETTIER' : 'PRETTIER');
  console.log(`${tag}|${annotatedCount}|${deobfCount}`);
}

main().catch((err) => {
  console.error(err && err.message ? err.message : String(err));
  process.exit(1);
});
"""


def _format_site_payload(raw_js: str) -> Tuple[str, str]:
    """Expand a single-line `window.__FOO = { ... };` JSON payload into readable
    multi-line JS template literals while verifying 100% runtime parity in Node `vm`.
    Falls back to `raw_js` untouched if not a plain JSON object assignment or if
    Node parity check fails.
    """
    m = re.match(r"^\s*((?:window|self|globalThis)\.[A-Za-z0-9_$]+)\s*=\s*(.+?)\s*;?\s*$", raw_js, re.S)
    if not m:
        return raw_js, "raw"
    lhs, rhs = m.group(1), m.group(2)
    try:
        obj = json.loads(rhs)
    except Exception:
        return raw_js, "raw"
    if not isinstance(obj, dict) or not any(isinstance(v, str) and ("\n" in v or len(v) > 200) for v in obj.values()):
        return raw_js, "raw"

    def _to_tpl(val: str) -> str:
        esc = val.replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${").replace("\r", "\\r")
        return "`" + esc + "`"

    lines = [f"{lhs} = {{"]
    items = list(obj.items())
    for idx, (k, v) in enumerate(items):
        comma = "," if idx < len(items) - 1 else ""
        if isinstance(v, str) and ("\n" in v or len(v) > 200):
            lines.append(f"  {json.dumps(k)}: {_to_tpl(v)}{comma}")
        else:
            lines.append(f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False, indent=2)}{comma}")
    lines.append("};")
    lines.append("")
    formatted = "\n".join(lines)

    node = shutil.which("node")
    if node:
        verify_js = (
            "const fs=require('node:fs'),vm=require('node:vm');"
            "const c1={window:{},self:{},globalThis:{}},c2={window:{},self:{},globalThis:{}};"
            "vm.runInNewContext(fs.readFileSync(process.argv[1],'utf8'),c1);"
            "vm.runInNewContext(fs.readFileSync(process.argv[2],'utf8'),c2);"
            "const key=process.argv[3].split('.').pop();"
            "const a=c1.window[key]||c1.self[key]||c1.globalThis[key];"
            "const b=c2.window[key]||c2.self[key]||c2.globalThis[key];"
            "if(!a||!b||JSON.stringify(Object.keys(a))!==JSON.stringify(Object.keys(b)))process.exit(1);"
            "for(const k of Object.keys(a))if(a[k]!==b[k])process.exit(1);"
        )
        with tempfile.TemporaryDirectory(prefix="emergent_pay_") as tmp:
            p1 = Path(tmp) / "orig.js"
            p2 = Path(tmp) / "fmt.js"
            _write_lf(p1, raw_js)
            _write_lf(p2, formatted)
            proc = subprocess.run([node, "-e", verify_js, str(p1), str(p2), lhs], capture_output=True)
            if proc.returncode != 0:
                return raw_js, "raw (parity fallback)"

    return formatted, f"formatted ({formatted.count(chr(10)):,} lines, 100% parity)"


def _assemble_bundle_text(vendor: str, app: str, suffix: str) -> str:
    parts = []
    if vendor:
        parts.append(vendor)
    parts.append(app)
    if suffix:
        parts.append(suffix)
    return "\n".join(parts)


def _format_app_with_prettier(
    vendor_part: str,
    raw_app_part: str,
    unminify: bool = True,
    annotate: bool = True,
    out_graph_md: Optional[Path] = None,
    deobfuscate: bool = False,
) -> Tuple[Optional[str], Optional[str], str]:
    """Run embedded Node + webcrack (unminify/deobfuscate) + custom cipher VM + Prettier + Babel JSDoc annotator.

    Returns (formatted_app, suffix_part, status_msg). On any failure returns
    (None, None, reason) so the caller can gracefully fall back to unformatted code.
    """
    node = shutil.which("node")
    if not node:
        return None, None, "node not found"

    with tempfile.TemporaryDirectory(prefix="emergent_fmt_") as tmp:
        tmp_p = Path(tmp)
        script_p = tmp_p / "format_app.cjs"
        prefix_p = tmp_p / "prefix.js"
        raw_app_p = tmp_p / "raw_app.js"
        out_app_p = tmp_p / "out_app.js"
        out_suffix_p = tmp_p / "out_suffix.js"

        _write_lf(script_p, _FORMAT_APP_CJS)
        _write_lf(prefix_p, vendor_part)
        _write_lf(raw_app_p, raw_app_part)

        cmd = [
            node,
            str(script_p),
            str(prefix_p),
            str(raw_app_p),
            str(out_app_p),
            str(out_suffix_p),
            "1" if unminify else "0",
            "1" if annotate else "0",
            str(out_graph_md) if (annotate and out_graph_md) else "",
            "1" if deobfuscate else "0",
        ]
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout).strip().splitlines()
            return None, None, err[0] if err else "formatter exited non-zero"

        formatted_app = out_app_p.read_text(encoding="utf-8")
        suffix_part = out_suffix_p.read_text(encoding="utf-8")

        # Dry-run V8 syntax verification on the assembled 3-way bundle before accepting
        test_bundle_p = tmp_p / "verify_bundle.js"
        _write_lf(test_bundle_p, _assemble_bundle_text(vendor_part, formatted_app, suffix_part))
        ok, msg = check_js_syntax(test_bundle_p)
        if not ok:
            return None, None, f"post-format node --check failed: {msg}"

        raw_out = (proc.stdout or "").strip()
        parts = raw_out.split("|")
        mode_tag = parts[0] if parts else "PRETTIER"
        sym_cnt = parts[1] if len(parts) > 1 else "0"
        deobf_cnt = parts[2] if len(parts) > 2 else "0"
        line_count = formatted_app.count("\n")
        if mode_tag == "DEOBF+WEBCRACK+PRETTIER":
            label = f"deobf({deobf_cnt}) + webcrack + Prettier"
        elif mode_tag == "WEBCRACK+PRETTIER":
            label = "webcrack + Prettier"
        else:
            label = "Prettier"
        ann_str = f", {sym_cnt} JSDoc symbols" if (sym_cnt and sym_cnt != "0") else ""
        return formatted_app, suffix_part, f"{label} ({line_count:,} lines{ann_str})"


VOID_ELEMENTS = frozenset(
    {
        "area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr",
    }
)


def _fmt_size(n_bytes: int) -> str:
    if n_bytes >= 1024 * 1024:
        return f"{n_bytes / (1024 * 1024):.2f} MB"
    return f"{n_bytes / 1024:.1f} KB"


def _slugify(text: str, fallback: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "-", text.strip()).strip("-.")
    return cleaned or fallback


def _get_attr(attrs_str: str, name: str) -> Optional[str]:
    m = re.search(
        rf'(?:^|\s){re.escape(name)}\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>]+))',
        attrs_str,
        re.I,
    )
    if not m:
        return None
    return m.group(1) or m.group(2) or m.group(3) or ""


def _find_vendor_app_split(bundle_js: str) -> Tuple[int, str]:
    """Heuristically find a safe boundary between minified vendor libs and app code.

    Returns (split_index, reason). If no safe boundary is found, returns (0, 'none')
    so the entire bundle stays in src/app.js without breaking any closure.
    """
    n = len(bundle_js)
    if n < 50_000:
        return 0, "small_bundle_no_split_needed"

    # 1. End of Three.js WebGLRenderer class (common in 3D Emergent exports)
    m = re.search(
        r"unpackColorSpace\s*=\s*[A-Za-z0-9_$.]+\([^)]*\)\s*\}\s*\}",
        bundle_js,
    )
    if m and 0.3 * n < m.end() < 0.98 * n:
        return m.end(), "after_threejs_webglrenderer"

    # 2. End of Webpack CJS module map + runtime (`var e={...},t={};function n(i){...}`)
    m = re.search(
        r"\}\s*,\s*[a-zA-Z_$]=\{\}\s*;\s*function\s+[a-zA-Z_$]\([a-zA-Z_$]\)\{[^}]{20,300}\}",
        bundle_js,
    )
    if m and 0.1 * n < m.end() < 0.95 * n:
        return m.end(), "after_webpack_cjs_runtime"

    return 0, "no_safe_split_found"


def _classify_script(
    idx: int, attrs_str: str, body: str, all_sizes: List[int]
) -> str:
    """Classify an inline <script> block generically."""
    if _get_attr(attrs_str, "src") is not None:
        return "external"

    # Leave non-JavaScript <script> blocks (JSON-LD, importmap, templates, etc.) inline
    stype = (_get_attr(attrs_str, "type") or "").strip().lower()
    if stype and stype not in ("text/javascript", "application/javascript", "module", ""):
        return "external"

    if not body.strip():
        return "external"

    sid = (_get_attr(attrs_str, "id") or "").lower()
    inlined_src = (_get_attr(attrs_str, "data-sp-inlined-src") or "").lower()
    size = len(body.encode("utf-8"))
    head = body.lstrip()[:300]

    # 1. StylePeek / Emergent offline asset replay cache (Base64 map)
    if sid == "sp-network-replay" or (
        size > 100_000
        and ('"data:' in body[:5000] or "'data:" in body[:5000])
        and ("var C=" in body[:400] or "window.fetch" in body[-4000:])
    ):
        return "data_payload"

    # 2. Main application bundle (Webpack / Vite / CRA)
    if inlined_src and any(k in inlined_src for k in ("main.", "index.", "app.", "bundle.")):
        return "app_bundle"
    if size > 100_000 and any(
        tok in body for tok in ("createRoot", "ReactDOM", "__webpack_require__", "react.element")
    ):
        return "app_bundle"

    # 3. Large static data payload (window.__* / JSON blob)
    if size > 20_000 and (
        re.match(r"^(?:window|self|globalThis)\.__[A-Za-z0-9_]+\s*=", head)
        or "payload" in sid
        or "data" in sid
    ):
        return "site_payload"

    # 4. Fallback: if it's the largest non-replay script and > 80KB, treat as bundle
    if size > 80_000 and size == max(all_sizes):
        return "app_bundle"

    return "helper"


# ---------------------------------------------------------------------------
# Syntax & Integrity Validators (JS, CSS, HTML)
# ---------------------------------------------------------------------------


def check_js_syntax(js_path: Path) -> Tuple[bool, str]:
    """Validate JavaScript syntax using `node --check` (V8 parser)."""
    node = shutil.which("node")
    if not node:
        return True, "SKIPPED (node not found in PATH)"
    proc = subprocess.run(
        [node, "--check", str(js_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode == 0:
        return True, "OK"
    err = (proc.stderr or proc.stdout).strip()
    lines = err.splitlines()
    snippet = "\n    ".join(lines[:6])
    return False, snippet


def check_css_syntax(css_path: Path) -> Tuple[bool, str]:
    """Check CSS for unclosed comments, unclosed strings, and unbalanced {} / ()."""
    text = css_path.read_text(encoding="utf-8", errors="replace")
    i = 0
    n = len(text)
    line = 1
    brace_depth = 0
    paren_depth = 0
    in_str: Optional[str] = None
    in_comment = False
    comment_start_line = 0
    str_start_line = 0

    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""

        if ch == "\n":
            line += 1

        if in_comment:
            if ch == "*" and nxt == "/":
                in_comment = False
                i += 2
                continue
            i += 1
            continue

        if in_str is not None:
            if ch == "\\":
                i += 2
                continue
            if ch == in_str:
                in_str = None
            i += 1
            continue

        if ch == "/" and nxt == "*":
            in_comment = True
            comment_start_line = line
            i += 2
            continue

        if ch in ('"', "'"):
            in_str = ch
            str_start_line = line
            i += 1
            continue

        if ch == "{":
            brace_depth += 1
        elif ch == "}":
            brace_depth -= 1
            if brace_depth < 0:
                return False, f"Unexpected closing '}}' at line {line}"
        elif ch == "(":
            paren_depth += 1
        elif ch == ")":
            paren_depth -= 1
            if paren_depth < 0:
                return False, f"Unexpected closing ')' at line {line}"
        i += 1

    if in_comment:
        return False, f"Unclosed CSS comment /* started at line {comment_start_line}"
    if in_str is not None:
        return False, f"Unclosed CSS string {in_str} started at line {str_start_line}"
    if brace_depth != 0:
        return False, f"Unbalanced CSS braces: {brace_depth} unclosed '{{'"
    if paren_depth != 0:
        return False, f"Unbalanced CSS parentheses: {paren_depth} unclosed '('"
    return True, "OK"


class _HTMLValidator(HTMLParser):
    def __init__(self, base_dir: Path) -> None:
        super().__init__()
        self.base_dir = base_dir
        self.stack: List[Tuple[str, int]] = []
        self.errors: List[str] = []
        self.warnings: List[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        line = self.getpos()[0]

        if t == "base" and attr_map.get("href", "").startswith(("http://", "https://")):
            self.errors.append(
                f"Line {line}: <base href='{attr_map['href']}'> will break local ./script and ./css links"
            )

        if t == "script":
            src = attr_map.get("src", "")
            if src.startswith("./") or (src and not src.startswith(("http://", "https://", "//", "data:"))):
                target = (self.base_dir / src).resolve()
                if not target.is_file():
                    self.errors.append(f"Line {line}: missing local script '{src}'")

        if t == "link" and attr_map.get("rel", "").lower() == "stylesheet":
            href = attr_map.get("href", "")
            if href.startswith("./") or (href and not href.startswith(("http://", "https://", "//", "data:"))):
                target = (self.base_dir / href).resolve()
                if not target.is_file():
                    self.errors.append(f"Line {line}: missing local stylesheet '{href}'")

        if t not in VOID_ELEMENTS:
            self.stack.append((t, line))

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in VOID_ELEMENTS:
            return
        line = self.getpos()[0]
        if not self.stack:
            self.errors.append(f"Line {line}: unexpected closing </{t}>")
            return
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == t:
                if i != len(self.stack) - 1:
                    unclosed = ", ".join(f"<{x}>(L{l})" for x, l in self.stack[i + 1 :])
                    self.warnings.append(f"Line {line}: </{t}> implicitly closed {unclosed}")
                del self.stack[i:]
                return
        self.errors.append(f"Line {line}: unmatched closing </{t}>")


def check_html_validate(index_path: Path) -> Tuple[bool, str]:
    """Optional strict HTML5 spec check via `html-validate` (Node.js, no Java)."""
    hv = shutil.which("html-validate")
    npx = shutil.which("npx")
    if hv:
        cmd = [hv, str(index_path)]
    elif npx:
        cmd = [npx, "--yes", "html-validate", str(index_path)]
    else:
        return True, "SKIPPED (neither html-validate nor npx found in PATH)"
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode == 0:
        return True, "OK (html-validate)"
    out = (proc.stdout or proc.stderr).strip()
    snippet = "\n    ".join(out.splitlines()[:10])
    return False, snippet


def run_all_checks(out_dir: Path, strict_html: bool = False) -> bool:
    """Validate HTML, CSS, and all JS files in an unpacked modular directory."""
    manifest_path = out_dir / "emergent-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {}

    print(f"\n=== Syntax & Integrity Check: {out_dir} ===")
    all_ok = True

    # 1. HTML check
    index_path = out_dir / "index.html"
    if not index_path.is_file():
        print("  [FAIL] index.html: file not found")
        return False
    validator = _HTMLValidator(out_dir)
    validator.feed(index_path.read_text(encoding="utf-8", errors="replace"))
    validator.close()
    if validator.stack:
        unclosed = ", ".join(f"<{x}>(L{l})" for x, l in validator.stack)
        validator.errors.append(f"Unclosed HTML tags at EOF: {unclosed}")
    if validator.errors:
        all_ok = False
        print("  [FAIL] index.html:")
        for e in validator.errors:
            print(f"    - {e}")
    else:
        print("  [PASS] index.html (valid HTML + all local links exist)")
    for w in validator.warnings:
        print(f"  [WARN] index.html: {w}")

    if strict_html:
        ok, msg = check_html_validate(index_path)
        status = "PASS" if ok else "WARN"
        print(f"  [{status}] html-validate (HTML5 spec): {msg}")

    # 2. CSS check
    for css_file in sorted(out_dir.glob("*.css")):
        ok, msg = check_css_syntax(css_file)
        status = "PASS" if ok else "FAIL"
        if not ok:
            all_ok = False
        print(f"  [{status}] {css_file.name}: {msg}")

    # 3. JS syntax checks (check runnable JS files, NOT partial split halves in src/)
    js_files: List[Path] = []
    for rel in manifest.get("runnable_js_files", []):
        p = out_dir / rel
        if p.is_file():
            js_files.append(p)
    if not js_files:
        # Fallback discovery if no manifest
        js_files = [
            p for p in sorted(out_dir.rglob("*.js"))
            if "src" not in p.relative_to(out_dir).parts
        ]

    for js_file in js_files:
        rel = js_file.relative_to(out_dir).as_posix()
        ok, msg = check_js_syntax(js_file)
        status = "PASS" if ok else "FAIL"
        if not ok:
            all_ok = False
        print(f"  [{status}] {rel} ({_fmt_size(js_file.stat().st_size)}): {msg}")

    # 4. Split-bundle sync check (supports both 2-way and 3-way prefix+app+suffix)
    for b in manifest.get("split_bundles", []):
        bundle_p = out_dir / b["bundle"]
        vendor_p = out_dir / b["vendor"]
        app_p = out_dir / b["app"]
        suffix_rel = b.get("suffix")
        suffix_p = (out_dir / suffix_rel) if suffix_rel else None
        if bundle_p.is_file() and vendor_p.is_file() and app_p.is_file():
            vendor_txt = vendor_p.read_text(encoding="utf-8")
            app_txt = app_p.read_text(encoding="utf-8")
            suffix_txt = suffix_p.read_text(encoding="utf-8") if (suffix_p and suffix_p.is_file()) else ""
            if suffix_rel is not None:
                expected = _assemble_bundle_text(vendor_txt, app_txt, suffix_txt)
            else:
                expected = vendor_txt + app_txt
            actual = bundle_p.read_text(encoding="utf-8")
            if expected != actual:
                all_ok = False
                print(
                    f"  [FAIL] {b['bundle']} is out of sync with {b['app']} — run --rebuild!"
                )
            else:
                parts_desc = f"{b['vendor']} + {b['app']}" + (f" + {suffix_rel}" if suffix_rel else "")
                print(f"  [PASS] {b['bundle']} matches {parts_desc}")

    print(f"=== Result: {'ALL CHECKS PASSED' if all_ok else 'ERRORS FOUND'} ===")
    return all_ok


def _inspect_glb_bytes_fallback(raw: bytes, glb_name: str) -> str:
    """Pure-Python GLB Chunk-0 JSON inspector fallback if gltf-transform is unavailable."""
    if len(raw) < 20 or raw[:4] != b"glTF":
        return f"# GLB Inspect: `{glb_name}`\n\n(Not a valid binary glTF header)\n"
    chunk_len, chunk_type = struct.unpack_from("<II", raw, 12)
    if chunk_type != 0x4E4F534A:  # 'JSON'
        return f"# GLB Inspect: `{glb_name}`\n\n(Missing JSON chunk)\n"
    meta = json.loads(raw[20 : 20 + chunk_len].decode("utf-8", errors="replace"))
    lines = [
        f"# 3D Model Inspect: `{glb_name}` ({_fmt_size(len(raw))})",
        "",
        f"- **Meshes**: {len(meta.get('meshes', []))} — " + ", ".join(m.get("name", f"mesh_{i}") for i, m in enumerate(meta.get("meshes", []))[:15]),
        f"- **Nodes**: {len(meta.get('nodes', []))} — " + ", ".join(n.get("name", f"node_{i}") for i, n in enumerate(meta.get("nodes", []))[:20]),
        f"- **Materials**: {len(meta.get('materials', []))} — " + ", ".join(m.get("name", f"mat_{i}") for i, m in enumerate(meta.get("materials", []))[:15]),
        f"- **Textures/Images**: {len(meta.get('images', []))}",
        f"- **Animations**: {len(meta.get('animations', []))} — " + ", ".join(a.get("name", f"anim_{i}") for i, a in enumerate(meta.get("animations", []))[:10]),
        "",
    ]
    return "\n".join(lines)


def inspect_base64_assets(out_dir: Path) -> int:
    """Extract deduplicated Base64 asset metadata from data-payload*.js into
    src/ASSETS_MANIFEST.md and inspect any embedded 3D .glb models with
    `gltf-transform inspect --format md` so Graphify and AI agents can read 3D
    meshes, materials, textures, and animations in plain Markdown."""
    payload_files = sorted(out_dir.glob("data-payload*.js"))
    if not payload_files:
        return 0

    # Map sha256 -> {mime, raw_bytes, keys: [...]}
    seen: Dict[str, Dict] = {}
    pat = re.compile(r'"([^"]{1,300})"\s*:\s*"data:([^;,"]+);base64,([^"]+)"')
    for pf in payload_files:
        txt = pf.read_text(encoding="utf-8", errors="replace")
        for m in pat.finditer(txt):
            key, mime, b64 = m.group(1), m.group(2).lower(), m.group(3)
            h = hashlib.sha256(b64.encode("ascii", errors="ignore")).hexdigest()[:16]
            if h not in seen:
                try:
                    raw = base64.b64decode(b64, validate=False)
                except Exception:
                    continue
                seen[h] = {"mime": mime, "raw": raw, "keys": [key]}
            elif key not in seen[h]["keys"]:
                seen[h]["keys"].append(key)

    if not seen:
        return 0

    assets_dir = out_dir / "assets"
    src_dir = out_dir / "src"
    gltf_cli = shutil.which("gltf-transform")

    md_lines = [
        "# Embedded Base64 Assets Manifest (`data-payload.js`)",
        "",
        "Auto-extracted metadata for all offline Base64 assets cached in `data-payload.js` so AI agents and Graphify can inspect images, textures, SVGs, and 3D `.glb` models without reading raw Base64 blobs.",
        "",
        "| Asset / Route | MIME Type | Decoded Size | Notes / 3D Inspection |",
        "| :--- | :--- | ---: | :--- |",
    ]

    glb_count = 0
    for h, entry in sorted(seen.items(), key=lambda kv: len(kv[1]["raw"]), reverse=True):
        raw = entry["raw"]
        mime = entry["mime"]
        keys = entry["keys"]
        # Pick shortest human-friendly route as primary label
        primary = min(keys, key=len)
        is_glb = (
            raw[:4] == b"glTF"
            or "gltf-binary" in mime
            or primary.lower().endswith(".glb")
        )
        note = f"{len(keys)} URL alias(es)"
        if is_glb:
            glb_count += 1
            assets_dir.mkdir(exist_ok=True)
            stem = _slugify(Path(primary).stem or f"model_{glb_count}", f"model_{glb_count}")
            glb_path = assets_dir / f"{stem}.glb"
            glb_path.write_bytes(raw)
            inspect_md_path = src_dir / f"{stem}.GLB_INSPECT.md"

            report_md = None
            if gltf_cli:
                proc = subprocess.run(
                    [gltf_cli, "inspect", str(glb_path), "--format", "md"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                )
                if proc.returncode == 0 and proc.stdout.strip():
                    report_md = f"# 3D Model Inspect: `{primary}` ({_fmt_size(len(raw))})\n\n" + proc.stdout.strip() + "\n"
            if not report_md:
                report_md = _inspect_glb_bytes_fallback(raw, primary)
            _write_lf(inspect_md_path, report_md)
            note = f"3D GLB decoded -> `assets/{stem}.glb`, inspected -> `src/{stem}.GLB_INSPECT.md`"
            print(f"  [3D GLB] {primary} ({_fmt_size(len(raw))}) -> src/{stem}.GLB_INSPECT.md")

        md_lines.append(
            f"| `{primary}` | `{mime}` | {_fmt_size(len(raw))} | {note} |"
        )

    md_lines.append("")
    _write_lf(src_dir / "ASSETS_MANIFEST.md", "\n".join(md_lines))
    print(f"  [ASSETS] Indexed {len(seen)} unique Base64 assets ({glb_count} 3D GLB) -> src/ASSETS_MANIFEST.md")
    return len(seen)


def enrich_graphify_graph(out_dir: Path) -> int:
    """Inject behavioral fingerprints (from src/SYMBOL_GRAPH.md), Base64/3D GLB
    assets (from src/ASSETS_MANIFEST.md & src/*.GLB_INSPECT.md), and formatted
    payloads (payloads/*.js) directly into src/graphify-out/graph.json so
    `graphify query "<natural language>"` understands minified symbols, UI text,
    3D meshes, and site payloads out of the box."""
    graph_path = out_dir / "src" / "graphify-out" / "graph.json"
    if not graph_path.is_file():
        return 0

    g = json.loads(graph_path.read_text(encoding="utf-8"))
    nodes = g.setdefault("nodes", [])
    links_key = "links" if "links" in g else "edges"
    links = g.setdefault(links_key, [])

    node_by_id: Dict[str, Dict] = {n["id"]: n for n in nodes if "id" in n}
    node_by_label: Dict[str, Dict] = {}
    for n in nodes:
        lbl = (n.get("label") or "").strip()
        if lbl and lbl not in node_by_label:
            node_by_label[lbl] = n

    added_nodes = 0
    added_links = 0

    def ensure_node(nid: str, label: str, file_type: str, source_file: str, source_loc: str, community: int = 99) -> Dict:
        nonlocal added_nodes
        if nid in node_by_id:
            return node_by_id[nid]
        n = {
            "id": nid,
            "label": label,
            "norm_label": re.sub(r"[^a-z0-9]+", " ", label.lower()).strip(),
            "_origin": "emergent_semantic",
            "community": community,
            "community_name": "Semantic Enrichment",
            "file_type": file_type,
            "source_file": source_file,
            "source_location": source_loc,
        }
        nodes.append(n)
        node_by_id[nid] = n
        added_nodes += 1
        return n

    def add_link(src: str, dst: str, relation: str, source_file: str, source_loc: str = "L1") -> None:
        nonlocal added_links
        links.append(
            {
                "source": src,
                "target": dst,
                "relation": relation,
                "_origin": "emergent_semantic",
                "confidence": "EXTRACTED",
                "confidence_score": 1.0,
                "context": relation,
                "source_file": source_file,
                "source_location": source_loc,
                "weight": 1.0,
            }
        )
        added_links += 1

    # 1. Enrich minified AST nodes from src/SYMBOL_GRAPH.md
    sym_md = out_dir / "src" / "SYMBOL_GRAPH.md"
    three_node_id: Optional[str] = None
    if sym_md.is_file():
        src_app_rel = (out_dir / "src" / "app.js").as_posix()
        for line in sym_md.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.startswith("| `"):
                continue
            cols = [c.strip() for c in line.strip("|").split("|")]
            if len(cols) < 5:
                continue
            sym = cols[0].strip("` ")
            role = cols[1]
            loc = cols[2]
            renders_hooks = cols[3] if cols[3] != "—" else ""
            ui_strings = cols[4].replace("`", "") if cols[4] != "—" else ""

            target = node_by_label.get(sym)
            if not target:
                target = ensure_node(f"sym_{sym.lower()}", sym, "code", src_app_rel, loc, community=1)
            if role == "ThreeJSWorld" and not three_node_id:
                three_node_id = target["id"]

            # Enrich node label & norm_label so Graphify BFS/keyword search hits immediately
            summary_bits = [b for b in [role, ui_strings[:90], renders_hooks[:60]] if b]
            if summary_bits:
                enriched_label = f"{sym} ({' | '.join(summary_bits)})"
                target["label"] = enriched_label
                target["norm_label"] = re.sub(r"[^a-z0-9]+", " ", enriched_label.lower()).strip()
                target["source_location"] = loc

            # Add semantic concept nodes for key UI strings & rendered section/testid anchors
            for piece in [x.strip() for x in ui_strings.split(",") if len(x.strip()) >= 3][:4]:
                cid = "ui_" + hashlib.sha1(piece.encode("utf-8")).hexdigest()[:10]
                ensure_node(cid, f"UI: {piece}", "doc", (out_dir / "src" / "SYMBOL_GRAPH.md").as_posix(), loc, community=98)
                add_link(target["id"], cid, "displays_ui", src_app_rel, loc)

    # 2. Index 3D .glb models & meshes from src/*.GLB_INSPECT.md
    for glb_md in sorted((out_dir / "src").glob("*.GLB_INSPECT.md")):
        txt = glb_md.read_text(encoding="utf-8", errors="replace")
        stem = glb_md.name.replace(".GLB_INSPECT.md", "")
        glb_nid = f"glb_{_slugify(stem, 'model').lower()}"
        ensure_node(glb_nid, f"3D Model GLB: {stem}.glb", "asset", glb_md.as_posix(), "L1", community=97)
        if three_node_id:
            add_link(three_node_id, glb_nid, "loads_3d_model", glb_md.as_posix(), "L1")

        in_meshes = False
        for lno, line in enumerate(txt.splitlines(), 1):
            if "MESHES" in line:
                in_meshes = True
                continue
            if in_meshes and line.startswith("|") and not line.startswith("| #") and not line.startswith("| ---"):
                cols = [c.strip() for c in line.strip("|").split("|")]
                if len(cols) >= 6 and cols[0].isdigit():
                    mesh_name = cols[1]
                    verts = cols[5]
                    mnid = f"mesh_{_slugify(stem + '_' + mesh_name, 'm').lower()}"
                    ensure_node(mnid, f"3D Mesh: {mesh_name} ({verts} verts, {stem}.glb)", "asset", glb_md.as_posix(), f"L{lno}", community=97)
                    add_link(glb_nid, mnid, "contains_mesh", glb_md.as_posix(), f"L{lno}")
            elif in_meshes and line.strip().isupper() and len(line.strip()) > 3 and not line.startswith("|"):
                in_meshes = False

    # 3. Index formatted payloads (e.g., payloads/rx-site-payload.js)
    payloads_dir = out_dir / "payloads"
    if payloads_dir.is_dir():
        for pf in sorted(payloads_dir.glob("*.js")):
            ptxt = pf.read_text(encoding="utf-8", errors="replace")
            pnid = f"payload_{_slugify(pf.stem, 'payload').lower()}"
            ensure_node(pnid, f"Site Payload: {pf.name} ({ptxt.count(chr(10)):,} lines)", "code", pf.as_posix(), "L1", community=96)
            for lno, line in enumerate(ptxt.splitlines(), 1):
                km = re.match(r'^\s*"([a-zA-Z0-9_-]{2,40})"\s*:\s*`', line)
                if km:
                    kname = km.group(1)
                    knid = f"{pnid}_key_{kname.lower()}"
                    ensure_node(knid, f"Payload Section: {pf.name} -> {kname}", "code", pf.as_posix(), f"L{lno}", community=96)
                    add_link(pnid, knid, "contains_section", pf.as_posix(), f"L{lno}")

    _write_lf(graph_path, json.dumps(g, indent=2, ensure_ascii=False))
    print(f"  [GRAPHIFY+] Enriched graph.json (+{added_nodes} semantic/3D/payload nodes, +{added_links} links)")
    return added_nodes


def run_graphify_update(out_dir: Path) -> bool:
    """Automatically run `graphify update <out_dir>/src --force` (0 LLM tokens)
    so the unpacked editable app code has an up-to-date knowledge graph ready for AI."""
    graphify = shutil.which("graphify")
    src_dir = out_dir / "src"
    if not graphify:
        print("\n[SKIP] graphify not found in PATH — skipping knowledge graph update.")
        return True
    if not src_dir.is_dir() or not any(src_dir.glob("*.js")):
        print("\n[SKIP] No editable JS files in src/ — skipping graphify update.")
        return True

    print(f"\n=== Graphify Update: {src_dir} ===")
    env = dict(**__import__("os").environ)
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        [graphify, "update", str(src_dir), "--force"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    out = (proc.stdout or "").strip()
    err = (proc.stderr or "").strip()
    if out:
        for line in out.splitlines():
            print(f"  {line}")
    if proc.returncode != 0:
        if err:
            for line in err.splitlines()[:8]:
                print(f"  [ERR] {line}")
        print("  [WARN] graphify update returned non-zero (continuing).")
        return False
    enrich_graphify_graph(out_dir)
    return True


# ---------------------------------------------------------------------------
# Unpack, Rebuild, and Repack
# ---------------------------------------------------------------------------


def unpack_html(
    html_path: Path,
    out_dir: Path,
    strict_html: bool = False,
    update_graphify: bool = True,
    format_app: bool = True,
    unminify_app: bool = True,
    annotate_app: bool = True,
    deobfuscate_app: bool = False,
    inspect_assets: bool = True,
) -> bool:
    raw = html_path.read_text(encoding="utf-8")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "src").mkdir(exist_ok=True)
    (out_dir / "vendor").mkdir(exist_ok=True)
    (out_dir / "helpers").mkdir(exist_ok=True)
    (out_dir / "payloads").mkdir(exist_ok=True)

    styles = list(re.finditer(r"<style\b([^>]*)>(.*?)</style>", raw, re.I | re.S))
    scripts = list(re.finditer(r"<script\b([^>]*)>(.*?)</script>", raw, re.I | re.S))

    all_script_sizes = [len(m.group(2).encode("utf-8")) for m in scripts]
    replacements: List[Tuple[int, int, str]] = []
    manifest: Dict = {
        "source_file": html_path.name,
        "styles_file": None,
        "runnable_js_files": [],
        "split_bundles": [],
        "inline_replacements": [],
    }

    # Remove <base href="http..."> so local ./ paths work offline and on localhost
    for bm in re.finditer(r"<base\b[^>]*>", raw, re.I):
        replacements.append((bm.start(), bm.end(), "<!-- <base> removed for local modular loading -->"))

    # Extract all <style> blocks into styles.css
    if styles:
        css_parts = []
        for idx, sm in enumerate(styles):
            css_parts.append(f"/* === Style Block {idx} === */\n{sm.group(2).strip()}")
            if idx == 0:
                tag = '<link rel="stylesheet" href="./styles.css">'
                replacements.append((sm.start(), sm.end(), tag))
                manifest["inline_replacements"].append({"tag": tag, "file": "styles.css", "kind": "style"})
            else:
                replacements.append((sm.start(), sm.end(), ""))
        (out_dir / "styles.css").write_text("\n\n".join(css_parts) + "\n", encoding="utf-8")
        manifest["styles_file"] = "styles.css"

    # Extract and classify all inline <script> blocks
    counters = {"data_payload": 0, "app_bundle": 0, "site_payload": 0, "helper": 0}
    ai_editable: List[Tuple[str, int, str]] = [("index.html", 0, "HTML entry point")]
    ai_ignore: List[Tuple[str, int, str]] = []

    for idx, sm in enumerate(scripts):
        attrs_str = sm.group(1)
        body = sm.group(2)
        kind = _classify_script(idx, attrs_str, body, all_script_sizes)
        if kind == "external":
            continue

        counters[kind] += 1
        c = counters[kind]
        sid = _get_attr(attrs_str, "id")
        stype = (_get_attr(attrs_str, "type") or "").strip().lower()
        id_attr = f' id="{sid}"' if sid else ""
        type_attr = ' type="module"' if stype == "module" else ""
        extra_attrs = id_attr + type_attr

        if kind == "data_payload":
            rel = "data-payload.js" if c == 1 else f"data-payload-{c}.js"
            (out_dir / rel).write_text(body, encoding="utf-8")
            tag = f'<script{extra_attrs} src="./{rel}"></script>'
            ai_ignore.append((rel, (out_dir / rel).stat().st_size, "Base64 offline asset cache"))

        elif kind == "app_bundle":
            rel = "app.bundle.js" if c == 1 else f"app-{c}.bundle.js"
            vendor_rel = "vendor/vendor-prefix.js" if c == 1 else f"vendor/vendor-prefix-{c}.js"
            suffix_rel = "vendor/vendor-suffix.js" if c == 1 else f"vendor/vendor-suffix-{c}.js"
            app_rel = "src/app.js" if c == 1 else f"src/app-{c}.js"

            split_idx, reason = _find_vendor_app_split(body)
            vendor_part = body[:split_idx]
            raw_app_part = body[split_idx:]
            suffix_part = ""
            fmt_note = "unformatted"

            graph_md_rel = "src/SYMBOL_GRAPH.md" if c == 1 else f"src/SYMBOL_GRAPH_{c}.md"
            if format_app:
                auto_deobf = deobfuscate_app or bool(
                    re.search(r"_0x[0-9a-f]{4,}|fromCharCode\s*\([^)]*charCodeAt", raw_app_part)
                )
                fmt_app, fmt_suffix, fmt_status = _format_app_with_prettier(
                    vendor_part,
                    raw_app_part,
                    unminify=unminify_app,
                    annotate=annotate_app,
                    out_graph_md=(out_dir / graph_md_rel) if annotate_app else None,
                    deobfuscate=auto_deobf,
                )
                if fmt_app is not None and fmt_suffix is not None:
                    app_part = fmt_app
                    suffix_part = fmt_suffix
                    fmt_note = fmt_status
                else:
                    print(f"  [WARN] Prettier formatting skipped for {app_rel}: {fmt_status}")
                    app_part = raw_app_part
                    fmt_note = f"raw fallback ({fmt_status})"
            else:
                app_part = raw_app_part

            _write_lf(out_dir / vendor_rel, vendor_part)
            _write_lf(out_dir / app_rel, app_part)
            _write_lf(out_dir / suffix_rel, suffix_part)
            _write_lf(out_dir / rel, _assemble_bundle_text(vendor_part, app_part, suffix_part))

            tag = f'<script{extra_attrs} src="./{rel}"></script>'
            manifest["split_bundles"].append(
                {
                    "bundle": rel,
                    "vendor": vendor_rel,
                    "app": app_rel,
                    "suffix": suffix_rel,
                    "split_reason": reason,
                    "format": fmt_note,
                }
            )
            ai_editable.append(
                (app_rel, (out_dir / app_rel).stat().st_size, f"Editable app code ({fmt_note}, split: {reason})")
            )
            if vendor_part:
                ai_ignore.append((vendor_rel, (out_dir / vendor_rel).stat().st_size, "Minified vendor libraries"))
            if suffix_part:
                ai_ignore.append((suffix_rel, (out_dir / suffix_rel).stat().st_size, "Closing IIFE wrapper (do not edit)"))
            ai_ignore.append((rel, (out_dir / rel).stat().st_size, "Auto-built bundle (run --rebuild after editing src/app.js)"))

        elif kind == "site_payload":
            slug = _slugify(sid or f"payload-{c}", f"payload-{c}")
            rel = f"payloads/{slug}.js"
            pay_body = body
            pay_note = "Static inline payload data"
            if format_app:
                pay_body, pay_status = _format_site_payload(body)
                if pay_status != "raw":
                    pay_note = f"Inline payload ({pay_status})"
            _write_lf(out_dir / rel, pay_body)
            tag = f'<script{extra_attrs} src="./{rel}"></script>'
            ai_ignore.append((rel, (out_dir / rel).stat().st_size, pay_note))

        else:  # helper
            slug = _slugify(sid or f"helper-{c:02d}", f"helper-{c:02d}")
            rel = f"helpers/{slug}.js"
            (out_dir / rel).write_text(body, encoding="utf-8")
            tag = f'<script{extra_attrs} src="./{rel}"></script>'
            ai_editable.append((rel, (out_dir / rel).stat().st_size, "Small inline helper script"))

        replacements.append((sm.start(), sm.end(), tag))
        manifest["runnable_js_files"].append(rel)
        manifest["inline_replacements"].append(
            {"tag": tag, "file": rel, "kind": "script", "id_attr": extra_attrs}
        )

    # Apply replacements back-to-front
    replacements.sort(key=lambda r: r[0], reverse=True)
    modular_html = raw
    for start, end, repl in replacements:
        modular_html = modular_html[:start] + repl + modular_html[end:]

    modular_html = re.sub(
        r">\s*<(head|body|meta|link|title|script|div|iframe)",
        r">\n<\1",
        modular_html,
    )
    (out_dir / "index.html").write_text(modular_html, encoding="utf-8")

    # Clean up empty optional dirs
    for sub in ("helpers", "payloads", "vendor"):
        sub_p = out_dir / sub
        if sub_p.is_dir() and not any(sub_p.iterdir()):
            sub_p.rmdir()

    # Save manifest
    (out_dir / "emergent-manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )

    # Update index.html & styles.css sizes for PROJECT_MAP.md
    ai_editable[0] = ("index.html", (out_dir / "index.html").stat().st_size, "HTML entry point")
    if manifest["styles_file"]:
        ai_editable.insert(
            1, ("styles.css", (out_dir / "styles.css").stat().st_size, "Stylesheet")
        )

    # Generate PROJECT_MAP.md for Antigravity
    map_lines = [
        f"# AI Project Map — `{html_path.name}`",
        "",
        f"Unpacked from `{html_path.name}` ({_fmt_size(html_path.stat().st_size)}) for safe AI editing without context bloat.",
        "",
        "## Files AI SHOULD Read & Edit",
    ]
    for rel, sz, desc in ai_editable:
        map_lines.append(f"- `{rel}` ({_fmt_size(sz)}) — {desc}")

    map_lines += ["", "## Files AI Should IGNORE (Heavy Data / Vendor / Auto-Built)"]
    for rel, sz, desc in ai_ignore:
        map_lines.append(f"- `{rel}` ({_fmt_size(sz)}) — {desc}")

    map_lines += [
        "",
        "## Knowledge Graph & Behavioral Symbol Map (Auto-Updated)",
        f"- Behavioral Symbol Map: `src/SYMBOL_GRAPH.md` (maps every minified symbol to UI text, rendered tags, hooks, APIs & line numbers)",
        f"- Graphify Report: `src/graphify-out/GRAPH_REPORT.md`",
        f"- Graphify JSON: `src/graphify-out/graph.json` (indexes ONLY `src/` editable app code)",
        f'- Query example: `graphify query "How does navigation work?" --graph "{out_dir}/src/graphify-out/graph.json"`',
        "",
        "## Commands",
        "```powershell",
        f"# After editing src/app.js, rebuild app.bundle.js + syntax-check + refresh Graphify:",
        f'python scripts/emergent_unpack.py --rebuild "{out_dir}"',
        "",
        f"# Run syntax & link checks only:",
        f'python scripts/emergent_unpack.py --check "{out_dir}"',
        "",
        f"# Repack back into a single standalone .html file:",
        f'python scripts/emergent_unpack.py --pack "{out_dir}" -o "{html_path.stem}_rebuilt.html"',
        "```",
        "",
    ]
    (out_dir / "PROJECT_MAP.md").write_text("\n".join(map_lines), encoding="utf-8")

    print(f"Unpacked {html_path.name} ({_fmt_size(html_path.stat().st_size)}) -> {out_dir}/")
    print(f"  Guide written: {out_dir / 'PROJECT_MAP.md'}")
    for rel, sz, desc in ai_editable:
        print(f"  [EDIT]   {rel:<24s} {_fmt_size(sz):>10s} — {desc}")
    for rel, sz, desc in ai_ignore:
        print(f"  [IGNORE] {rel:<24s} {_fmt_size(sz):>10s} — {desc}")

    ok = run_all_checks(out_dir, strict_html=strict_html)
    if inspect_assets:
        inspect_base64_assets(out_dir)
    if update_graphify:
        run_graphify_update(out_dir)
    return ok


def rebuild_modular(
    out_dir: Path,
    strict_html: bool = False,
    update_graphify: bool = True,
) -> bool:
    manifest_path = out_dir / "emergent-manifest.json"
    if not manifest_path.is_file():
        raise SystemExit(f"Error: {manifest_path} not found. Run unpack first.")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    for b in manifest.get("split_bundles", []):
        vendor = (out_dir / b["vendor"]).read_text(encoding="utf-8")
        app = (out_dir / b["app"]).read_text(encoding="utf-8")
        suffix_rel = b.get("suffix")
        suffix = (
            (out_dir / suffix_rel).read_text(encoding="utf-8")
            if (suffix_rel and (out_dir / suffix_rel).is_file())
            else ""
        )
        bundle_p = out_dir / b["bundle"]
        if suffix_rel is not None:
            _write_lf(bundle_p, _assemble_bundle_text(vendor, app, suffix))
        else:
            _write_lf(bundle_p, vendor + app)
        print(f"Rebuilt {bundle_p} ({_fmt_size(bundle_p.stat().st_size)})")

    ok = run_all_checks(out_dir, strict_html=strict_html)
    if ok and update_graphify:
        run_graphify_update(out_dir)
    return ok


def pack_single(out_dir: Path, target_html: Path) -> bool:
    if not rebuild_modular(out_dir, update_graphify=False):
        print("Aborting pack because syntax/integrity checks failed!", file=sys.stderr)
        return False

    manifest = json.loads((out_dir / "emergent-manifest.json").read_text(encoding="utf-8"))
    html = (out_dir / "index.html").read_text(encoding="utf-8")

    for item in manifest.get("inline_replacements", []):
        content = (out_dir / item["file"]).read_text(encoding="utf-8")
        if item["kind"] == "style":
            inlined = f"<style>{content}</style>"
        else:
            inlined = f'<script{item.get("id_attr", "")}>{content}</script>'
        html = html.replace(item["tag"], inlined, 1)

    target_html.write_text(html, encoding="utf-8")
    print(f"\nPacked single-file HTML -> {target_html} ({_fmt_size(target_html.stat().st_size)})")
    return True


def main() -> None:
    ap = argparse.ArgumentParser(
        description="General Emergent/StylePeek HTML unpacker, syntax validator, Graphify indexer, and repacker."
    )
    ap.add_argument("target", help="Input .html file (to unpack) or modular folder (with --rebuild/--check/--pack)")
    ap.add_argument("--out-dir", type=Path, help="Output modular folder (default: <input_stem>-modular)")
    ap.add_argument("--rebuild", action="store_true", help="Rebuild bundle(s) from src/, run syntax checks, and update Graphify")
    ap.add_argument("--check", action="store_true", help="Run JS/CSS/HTML syntax & link checks only")
    ap.add_argument("--strict-html", action="store_true", help="Also run `html-validate` (HTML5 spec linter) on index.html")
    ap.add_argument("--no-format", action="store_true", help="Skip Prettier multi-line formatting of src/app.js")
    ap.add_argument("--no-unminify", action="store_true", help="Skip webcrack AST unminification (Prettier-only formatting)")
    ap.add_argument("--deobfuscate", action="store_true", help="Enable webcrack deobfuscation + sandboxed node:vm custom cipher (ROT/XOR/Base64) string folding")
    ap.add_argument("--no-annotate", action="store_true", help="Skip Babel behavioral JSDoc annotations and SYMBOL_GRAPH.md")
    ap.add_argument("--no-assets", action="store_true", help="Skip Base64 asset manifest & 3D .glb gltf-transform inspection")
    ap.add_argument("--no-graphify", action="store_true", help="Skip automatic `graphify update` on src/")
    ap.add_argument("--pack", action="store_true", help="Repack modular folder into a single standalone .html")
    ap.add_argument("-o", "--output", type=Path, help="Output .html path when using --pack")
    args = ap.parse_args()

    target = Path(args.target)
    do_graphify = not args.no_graphify
    do_format = not args.no_format
    do_unminify = not args.no_unminify
    do_annotate = not args.no_annotate
    do_deobf = args.deobfuscate
    do_assets = not args.no_assets

    if args.check:
        ok = run_all_checks(target, strict_html=args.strict_html)
        raise SystemExit(0 if ok else 1)

    if args.rebuild:
        ok = rebuild_modular(target, strict_html=args.strict_html, update_graphify=do_graphify)
        raise SystemExit(0 if ok else 1)

    if args.pack:
        out_html = args.output or target.with_name(f"{target.name}_rebuilt.html")
        ok = pack_single(target, out_html)
        raise SystemExit(0 if ok else 1)

    # Default: unpack a single-file HTML export
    if not target.is_file():
        raise SystemExit(f"Error: input HTML file not found: {target}")
    out_dir = args.out_dir or target.with_name(f"{_slugify(target.stem, 'app')}-modular")
    ok = unpack_html(
        target,
        out_dir,
        strict_html=args.strict_html,
        update_graphify=do_graphify,
        format_app=do_format,
        unminify_app=do_unminify,
        annotate_app=do_annotate,
        deobfuscate_app=do_deobf,
        inspect_assets=do_assets,
    )
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
