#!/usr/bin/env python3
"""
Awesome CTF Traversal Engine & Decision Router
Parses and queries the apsdehal/awesome-ctf knowledge base for tools, categories, and solver workflows.
"""

import os
import re
import sys
import json
import argparse
from pathlib import Path

# Locate README.md in workspace or default paths
SCRIPT_DIR = Path(__file__).resolve().parent
POSSIBLE_README_PATHS = [
    Path("c:/Users/yuze2/Documents/Capture the 10k/awesome-ctf/README.md"),
    SCRIPT_DIR.parent / "awesome-ctf" / "README.md",
    Path.cwd() / "awesome-ctf" / "README.md"
]

def find_readme():
    for p in POSSIBLE_README_PATHS:
        if p.exists():
            return p
    return None

def parse_readme(readme_path):
    with open(readme_path, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()

    tools = []
    current_section = "General"
    current_category = "General"

    lines = content.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        
        # Section header (# Create, # Solve, # Resources)
        if line.startswith("# ") and not line.startswith("# Awesome"):
            current_section = line.lstrip("# ").strip()
            i += 1
            continue

        # Category header (## Crypto, ## Steganography, etc.)
        if line.startswith("## "):
            current_category = line.lstrip("# ").strip()
            i += 1
            continue

        # Tool line: - [Name](URL) - Description
        m = re.match(r"^\-\s+\[(.*?)\]\((.*?)\)\s*[-–—]?\s*(.*)", line)
        if m:
            name, url, desc = m.groups()
            install_cmd = ""
            
            # Check following lines for install commands (e.g. `apt-get install`, `pip install`)
            j = i + 1
            while j < len(lines) and (lines[j].strip().startswith("`") or lines[j].strip().startswith("```")):
                clean_cmd = lines[j].strip().strip("`")
                if clean_cmd:
                    install_cmd = clean_cmd
                j += 1

            tools.append({
                "name": name.strip(),
                "url": url.strip(),
                "section": current_section,
                "category": current_category,
                "description": desc.strip(),
                "install": install_cmd
            })

        i += 1

    return tools

TRIAGE_GUIDE = {
    "image": [
        "AperiSolve (online multi-layer analysis)",
        "Stegsolve (Java frame & bit-plane browser)",
        "Zsteg (PNG/BMP LSB detection)",
        "Exiftool (metadata & hidden EXIF tags)",
        "Outguess / Steghide (password-embedded payloads)",
        "SmartDeblur (recovering blurred/defocused text)"
    ],
    "audio": [
        "Audacity (spectrogram inspection, morse code visualizer, reversed tracks)",
        "Sonic Visualiser (deep spectral frequency analysis)",
        "CyberChef (morse audio / baudot / audio DTMF tones)"
    ],
    "crypto": [
        "CyberChef (all-in-one Swiss Army knife: XOR, base, rot, ciphers)",
        "QuipQuip (instant automated monoalphabetic substitution solver)",
        "XORTool (multi-byte XOR key length & key recovery)",
        "FeatherDuster (automated modular cryptanalysis)",
        "RSACTFTool (weak RSA key factorizations)"
    ],
    "binary": [
        "Ghidra / IDA Pro (full decompilation & cross-referencing)",
        "radare2 / Pwndbg (interactive dynamic debugging)",
        "strings / BinWalk (finding embedded payloads & file headers)",
        "Z3 (theorem proving & symbolic equation solving)"
    ],
    "pcap": [
        "Wireshark (packet capture stream reassembly)",
        "NetworkMiner (extracting transmitted files & credentials from PCAP)",
        "Zeek (network event monitoring)"
    ],
    "web": [
        "BurpSuite / OWASP ZAP (intercepting & tampering HTTP)",
        "CyberChef (URL / HTML / Unicode / JWT decoding)",
        "SQLMap (automated SQL injection exploitation)"
    ]
}

def main():
    parser = argparse.ArgumentParser(description="Awesome CTF Traversal CLI")
    subparsers = parser.add_subparsers(dest="command")

    # Search
    s_p = subparsers.add_parser("search", help="Search tools by keyword or name")
    s_p.add_argument("query", help="Keyword (e.g. xor, pcap, decompile, steg, rsa)")
    s_p.add_argument("--json", action="store_true", help="Output JSON")

    # List Categories
    subparsers.add_parser("categories", help="List all tool categories")

    # Category
    c_p = subparsers.add_parser("category", help="List all tools in a specific category")
    c_p.add_argument("name", help="Category name (e.g. crypto, steganography, reversing, forensics)")
    c_p.add_argument("--json", action="store_true", help="Output JSON")

    # Triage
    t_p = subparsers.add_parser("triage", help="Show recommended attack workflows for a challenge type")
    t_p.add_argument("type", choices=list(TRIAGE_GUIDE.keys()), help="Challenge artifact type")

    args = parser.parse_args()

    readme_path = find_readme()
    if not readme_path:
        print("â Œ Error: awesome-ctf/README.md not found.")
        sys.exit(1)

    tools = parse_readme(readme_path)

    if args.command == "search":
        q = args.query.lower()
        matches = [t for t in tools if q in t["name"].lower() or q in t["description"].lower() or q in t["category"].lower()]
        if args.json:
            print(json.dumps(matches, indent=2))
        else:
            print(f"\nðŸ”  Found {len(matches)} tool(s) matching '{args.query}':\n")
            for t in matches:
                print(f"â€¢ \033[1m{t['name']}\033[0m [{t['category']}]")
                print(f"  URL: {t['url']}")
                if t['description']:
                    print(f"  Info: {t['description']}")
                if t['install']:
                    print(f"  Install: {t['install']}")
                print()

    elif args.command == "categories":
        cats = sorted(list(set(f"{t['section']} -> {t['category']}" for t in tools)))
        print(f"\nðŸ“š Available Categories ({len(cats)}):\n")
        for c in cats:
            count = len([t for t in tools if f"{t['section']} -> {t['category']}" == c])
            print(f"- {c} ({count} tools)")

    elif args.command == "category":
        target = args.name.lower()
        matches = [t for t in tools if target in t["category"].lower() or target in t["section"].lower()]
        if args.json:
            print(json.dumps(matches, indent=2))
        else:
            print(f"\nðŸ“‚ Category '{args.name}' ({len(matches)} tools):\n")
            for t in matches:
                print(f"â€¢ {t['name']}: {t['description']}")
                print(f"  Link: {t['url']}\n")

    elif args.command == "triage":
        recs = TRIAGE_GUIDE.get(args.type, [])
        print(f"\nâš¡ Triage Workflow for '{args.type}':\n")
        for idx, step in enumerate(recs, 1):
            print(f"{idx}. {step}")
        print()
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
