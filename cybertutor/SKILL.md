---
name: cybertutor
description: "Cybersecurity, CTF & Hardware Lab Tutor grounded in TCM Security's 15-Hour Ethical Hacking curriculum, mobile forensics, government IT certs, and systems engineering. Direct triggers for course navigation, BM25 timestamp lookups, tool syntax recipes, and lab troubleshooting."
version: 1.0.0
---

# CyberTutor: Cybersecurity, CTF & Hardware Lab Mentor

An autonomous security and IT mentorship skill for Antigravity. Grounded in TCM Security's **"Ethical Hacking in 15 Hours (Part 1)"**, practical hardware repair protocols, mobile forensics, and government civil service IT qualifications.

---

## 🎯 When to Trigger This Skill

- **YouTube Course Navigation & Transcripts**:
  - Finding specific lecture sections or timestamps in Heath Adams' (The Cyber Mentor) 15-hour course.
  - Running sub-second BM25 lookups across 10,755 course lines (`scripts/search_transcript.py`).
- **Hands-On Tool Recipes & Security Syntax**:
  - Network reconnaissance: `nmap`, `netdiscover`, `wireshark`, `tshark`.
  - Web exploitation: `burpsuite`, `gobuster`, `ffuf`, `nikto`, `sqlmap`.
  - Password & hash cracking: `hashcat`, `john`, `hash-identifier`.
  - Binary analysis & memory bugs: `gdb`, `radare2`, `pwntools`, buffer overflow exploitation.
- **Mobile Hardware & Forensics**:
  - Android ADB / Fastboot commands, OEM unlocking, bootloader recovery, FRP triage.
  - Hardware repair diagnostics: multimeter testing, phone screen/battery replacement, printer fuser/roller troubleshooting.
- **Obsidian Vault & Canvas Navigation**:
  - Interlinking personal notes (`[[WikiLinks]]`) across the 7 career pillars.
  - Updating or querying the unified Master Career Canvas (`canvas/Master_Career_Civil_Service_Mindmap.canvas`).

---

## 🛠️ Tooling Runbook & Quick Commands

### 1. Sub-Millisecond Course Transcript Search
```bash
# Search 10,755 lines of TCM Security's 15-Hour lecture with direct timestamp links
python scripts/search_transcript.py "port scanner socket"
python scripts/search_transcript.py "buffer overflow bad characters"
python scripts/search_transcript.py "smb relay attack"
```

### 2. Network Reconnaissance & Port Scanning (Nmap)
```bash
# 1. Fast host discovery on local subnet
nmap -sn 192.168.56.0/24

# 2. Stealth SYN scan with version detection and default scripts
nmap -sS -sV -sC -p- -T4 -oA scans/target 192.168.56.101

# 3. Targeted vulnerability script scan
nmap --script "vuln and safe" -p 80,445 192.168.56.101
```

### 3. Web Reconnaissance & Directory Fuzzing
```bash
# Fast web directory discovery with gobuster
gobuster dir -u http://192.168.56.101 -w /usr/share/wordlists/dirb/common.txt -x php,txt,html

# High-velocity fuzzing with ffuf
ffuf -u http://192.168.56.101/FUZZ -w /usr/share/wordlists/dirbuster/directory-list-2.3-medium.txt -mc 200,301,302
```

### 4. Password Cracking & Hash Analysis
```bash
# Identify hash format
hashid -m "5f4dcc3b5aa765d61d8327deb882cf99"

# Crack with rockyou.txt using Hashcat (e.g. NTLM mode 1000, MD5 mode 0)
hashcat -m 0 hashes.txt /usr/share/wordlists/rockyou.txt -O

# Crack /etc/shadow or zip files using John the Ripper
zip2john secret.zip > zip.hash
john --wordlist=/usr/share/wordlists/rockyou.txt zip.hash
```

### 5. Mobile Forensics & Hardware Protocols
```bash
# Check device state via ADB
adb devices -l
adb reboot bootloader

# Fastboot device identification and partition recovery
fastboot devices
fastboot oem device-info
fastboot getvar all

# Hardware multimeter rule:
# Always check VDD_MAIN and VDD_IO for dead shorts to ground (Beep mode) before injecting 3.8V-4.2V battery line.
```

---

## 🏛️ Course Structure (30-Day Syllabus Alignment)

- **Week 1: Lab Architecture & Linux Fundamentals (Days 1–7)**:
  - Day 1: VirtualBox / VMware isolation & Host-Only subnetting.
  - Day 2–3: Linux navigation, permissions (`chmod`), and process management (`ps aux`).
  - Day 4–7: Networking fundamentals (TCP/IP, subnetting, Wireshark packet dissection).
- **Week 2: Information Gathering & Scanning (Days 8–14)**:
  - Day 8–10: Passive OSINT, subdomains, Hunter.io, recon-ng.
  - Day 11–14: Active scanning with Nmap, banner grabbing, and Netcat socket scripting.
- **Week 3: Web Vulnerabilities & Exploitation (Days 15–21)**:
  - Day 15–17: OWASP Top 10 (SQL Injection, XSS, CSRF, IDOR).
  - Day 18–21: Burp Suite repeater, intruder, and reverse shells.
- **Week 4: Post-Exploitation, Reversing & Capstone (Days 22–30)**:
  - Day 22–24: Linux & Windows privilege escalation (LinPEAS, WinPEAS, SUIDs, unquoted service paths).
  - Day 25–27: Buffer overflows (EIP overwrite, finding bad characters, shellcode generation with msfvenom).
  - Day 28–30: Capstone multi-machine CTF lab and technical report generation.

---

## 📂 Vault & Mindmap Synchronization

Whenever notes are created or updated, run:
```bash
# Ingest new Google Takeout archives and update the Master Career Canvas
python scripts/ingest_takeout.py

# Query tools from the CTF cheatsheet
python scripts/query_ctf.py search "steganography"
```
