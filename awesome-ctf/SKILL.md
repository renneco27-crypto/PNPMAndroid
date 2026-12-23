---
name: awesome-ctf
description: "Comprehensive Capture The Flag (CTF) toolkit & cheatsheet navigator based on apsdehal/awesome-ctf. Traverses cryptographic solvers, steganography, forensics, reversing, binary exploitation, web attacks, network sniffers, and wargame writeups."
version: 1.0.0
---

# Awesome CTF Knowledge & Tool Navigator (`/awesome-ctf`)

A unified operational skill for navigating, searching, and applying the curated security, cryptanalysis, steganography, and reverse-engineering tools from the `apsdehal/awesome-ctf` repository.

---

## ⚡ The Rapid Triage Decision Matrix

When faced with an unknown puzzle, clue, artifact, or flag challenge, consult this direct lookup table before searching or guessing:

| If You Encounter: | Primary Tool | Secondary / Fallback | Exact Operational Workflow |
| :--- | :--- | :--- | :--- |
| **Image with hidden data / LSB** | **AperiSolve** / **Zsteg** | `Stegsolve` / `Steghide` | Run bit-plane analysis $\rightarrow$ check LSB on RGB channels $\rightarrow$ check EOF hidden ZIPs. |
| **Blurred / out-of-focus text** | **SmartDeblur** | OpenCV PSF deconvolution | Recover defocused text from low-res video frame screenshots. |
| **Image metadata / GPS / author** | **Exiftool** | `exiv2` / `strings` | Read EXIF, IPTC, XMP tags: `exiftool -all= target.jpg`. |
| **Audio track, morse, frequency** | **Audacity** | `Sonic Visualiser` / CyberChef | Switch track view to Spectrogram (look for visual text drawn in frequencies). |
| **Unknown cipher / encoded string** | **CyberChef** | `QuipQuip` / `FeatherDuster` | Auto-detect `Magic`, test Base58/Base64/ROT13/XOR, then frequency analysis. |
| **Multi-byte XOR ciphertext** | **XORTool** | Custom Python script | Analyze key length via byte frequency distribution: `xortool -c 20 cipher.bin`. |
| **Unknown hash / password** | **Hashcat** | `John The Ripper` | Identify format with `hashid`, run against rockyou.txt / rules. |
| **Executable / ELF / PE / Mach-O** | **Ghidra** / **IDA Pro** | `radare2` / `strings` | Static decompilation into C pseudo-code; find hardcoded flag strings. |
| **Stripped Python bytecode (`.pyc`)** | **uncompyle6** / **decompyle++** | Python AST disassembler | Decompile bytecode back to original Python source code. |
| **Android APK / Mobile package** | **Jadx** / **ApkTool** | `Androguard` | Decompile Dex/Java classes and unpack manifest / assets. |
| **Network packet capture (`.pcap`)** | **Wireshark** | `NetworkMiner` | Follow TCP streams, filter HTTP/DNS payloads, extract exported objects. |
| **Web API / Request tampering** | **BurpSuite** | `OWASP ZAP` / `Request Bin` | Intercept traffic, decode URL/JWT params, test parameter fuzzing. |

---

## 🛠️ Instant CLI Traversal Command

This skill includes an automated Python traversal engine located in [`scripts/query_ctf.py`](file:///c:/Users/yuze2/Documents/Capture%20the%2010k/scripts/query_ctf.py).

### 1. Keyword Search Across All 150+ Tools
Find tools by capability, cipher name, file extension, or protocol:
```powershell
python scripts/query_ctf.py search "steg"
python scripts/query_ctf.py search "xor"
python scripts/query_ctf.py search "pcap"
python scripts/query_ctf.py search "decompile"
```

### 2. Category Traversal
List all tools registered under a domain:
```powershell
# Available: crypto, steganography, forensics, reversing, bruteforcers, exploits, networking, web, wargames, writeups
python scripts/query_ctf.py category crypto
python scripts/query_ctf.py category steganography
python scripts/query_ctf.py category reversing
```

### 3. Workflow Triage by Artifact Type
Get the exact battle-tested steps for an artifact:
```powershell
# Options: image, audio, crypto, binary, pcap, web
python scripts/query_ctf.py triage image
python scripts/query_ctf.py triage crypto
```

---

## 📚 Categorized Tool Directory

### 1. Cryptography (`Solve -> Crypto`)
* [CyberChef](https://gchq.github.io/CyberChef) – The web app for analysing and decoding data (XOR, Base64, Vigenère, AES, hashing).
* [QuipQuip](https://quipqiup.com) – Automated solver for monoalphabetic substitution ciphers and cryptograms without knowing the key.
* [XORTool](https://github.com/hellman/xortool) – Analyzes multi-byte XOR ciphers to determine key length and recover the plaintext.
* [FeatherDuster](https://github.com/nccgroup/featherduster) – Automated modular cryptanalysis tool.
* [RSACTFTool](https://github.com/Ganapati/RsaCtfTool) – Recovers RSA private keys using Wiener's attack, Fermat factorization, small $e$, or shared primes.
* [Hash Extender](https://github.com/iagox86/hash_extender) – Performs hash length extension attacks on MD5, SHA-1, and SHA-256.

### 2. Steganography (`Solve -> Steganography`)
* [AperiSolve](https://aperisolve.fr/) – Automated web platform performing layer, bit-plane, and extraction analysis on uploaded images.
* [Stegsolve](http://www.caesum.com/handbook/Stegsolve.jar) – Java GUI for browsing color planes (Red/Green/Blue/Alpha bit planes) and stereo inversion.
* [Zsteg](https://github.com/zed-0xff/zsteg/) – Detects hidden LSB data in PNG and BMP images.
* [Exiftool](https://linux.die.net/man/1/exiftool) – Reads, writes, and scrubs metadata from images, videos, and PDFs.
* [Steghide](http://steghide.sourceforge.net/) – Embeds or extracts password-protected data in JPEG, BMP, WAV, and AU files.
* [SmartDeblur](https://github.com/Y-Vladimir/SmartDeblur) – Recovers blurred, defocused, or motion-smeared text in video frames.
* [Snow](https://sbmlabs.com/notes/snow_whitespace_steganography_tool) – Conceals messages using whitespace characters at the end of lines.

### 3. Forensics & Media (`Solve -> Forensics`)
* [Audacity](http://sourceforge.net/projects/audacity/) – Audio analysis for hidden Morse code, backward speech, and frequency spectrogram drawings.
* [Foremost](http://foremost.sourceforge.net/) – Data carving tool that recovers lost or concatenated files based on headers and footers.
* [Pngcheck](http://www.libpng.org/pub/png/apps/pngcheck.html) – Verifies PNG chunk CRC integrity and finds corrupted or concatenated data chunks.
* [Volatility](https://github.com/volatilityfoundation/volatility) – Memory dump forensics framework (processes, network sockets, passwords).
* [Wireshark](https://www.wireshark.org) – Network packet analyzer for PCAP/PCAPNG streams.
* [ResourcesExtract](http://www.nirsoft.net/utils/resources_extract.html) – Extracts icons, bitmaps, cursors, and embedded payloads from EXE/DLL files.

### 4. Reverse Engineering (`Solve -> Reversing`)
* [Ghidra](https://ghidra-sre.org/) – NSA open-source decompiler suite supporting x86, x64, ARM, MIPS, and PowerPC.
* [radare2](https://github.com/radare/radare2) – Fast command-line reverse engineering and disassembly framework.
* [Jadx](https://github.com/skylot/jadx) – Decompiles Android DEX and APK files to readable Java code.
* [ApkTool](http://ibotpeaches.github.io/Apktool/) – Unpacks and rebuilds Android APK resources.
* [Uncompyle](https://github.com/gstarnberger/uncompyle) – Decompiles Python bytecode (`.pyc`) back to source code.
* [BinWalk](https://github.com/devttys0/binwalk) – Scans binary files for embedded file signatures and extracts compressed archives.
* [Z3](https://github.com/Z3Prover/z3) – Microsoft SMT solver and theorem prover for cracking math constraints and keygens.

### 5. Web & Exploits (`Solve -> Web` & `Solve -> Exploits`)
* [Pwntools](https://github.com/Gallopsled/pwntools) – Python CTF framework for crafting binary exploits, tube connections, and shellcraft.
* [BurpSuite](https://portswigger.net/burp) – Leading HTTP intercepting proxy, repeater, and scanner.
* [SQLMap](https://github.com/sqlmapproject/sqlmap) – Automated SQL injection and database extraction tool.
* [Commix](https://github.com/commixproject/commix) – Automated OS command injection and exploitation tool.

---

## 🔗 Live Writeup Archives & Past Solutions
When solving cryptic puzzles, consult community writeup repositories to see how similar ciphers were cracked:
* [CTF write-ups (community)](https://github.com/ctfs/) – Master archive of CTF challenges and write-ups across major competitions.
* [Shell Storm](http://shell-storm.org/repo/CTF/) – Historic challenge archive maintained by Jonathan Salwan.
* [Awesome CTF Cheatsheet](https://github.com/uppusaikiran/awesome-ctf-cheatsheet) – Condensed solver commands and cheatsheets.
