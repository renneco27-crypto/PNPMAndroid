#!/usr/bin/env python3
"""
Scrape an Antigravity conversation transcript.jsonl into a structured client-audit JSON.
Extracts user requests, edited/written files, and command/test verification runs.
"""
import argparse
import json
from pathlib import Path


def scrape_transcript(jsonl_path: Path) -> dict:
    user_requests = []
    files_touched = {}
    debug_checks = []
    step_count = 0

    with jsonl_path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            step_count += 1
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue

            step_idx = obj.get("step_index", step_count)
            step_type = obj.get("type", "")
            created_at = obj.get("created_at", "")
            content = obj.get("content", "")

            if step_type == "USER_INPUT" and content:
                user_requests.append({
                    "step": step_idx,
                    "timestamp": created_at,
                    "text": content[:1500]
                })

            for tc in obj.get("tool_calls") or []:
                name = tc.get("name", "")
                args = tc.get("args") or tc.get("arguments") or {}
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except json.JSONDecodeError:
                        args = {}
                def clean_val(v):
                    s = str(v or "")
                    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
                        try:
                            return json.loads(s)
                        except json.JSONDecodeError:
                            return s[1:-1]
                    return s
                if name in ("edit_file", "write_file"):
                    p = clean_val(args.get("Path") or args.get("path"))
                    if p:
                        files_touched[p] = files_touched.get(p, 0) + 1
                elif name == "run_command":
                    cmd = clean_val(args.get("CommandLine"))
                    summary = clean_val(args.get("toolSummary"))
                    if cmd:
                        debug_checks.append({
                            "step": step_idx,
                            "summary": summary,
                            "command": cmd[:400]
                        })

    return {
        "total_steps": step_count,
        "user_requests": user_requests,
        "files_touched": [
            {"path": k, "edits": v}
            for k, v in sorted(files_touched.items(), key=lambda x: -x[1])
        ],
        "debug_checks": debug_checks
    }


def main():
    parser = argparse.ArgumentParser(description="Scrape Antigravity transcript.jsonl for client audit.")
    parser.add_argument("transcript", type=Path, help="Path to transcript.jsonl")
    parser.add_argument("--out", type=Path, default=Path("audit_summary.json"), help="Output JSON path")
    args = parser.parse_args()

    result = scrape_transcript(args.transcript)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"Scraped {result['total_steps']} steps: "
        f"{len(result['user_requests'])} user requests, "
        f"{len(result['files_touched'])} files touched, "
        f"{len(result['debug_checks'])} command checks -> {args.out}"
    )


if __name__ == "__main__":
    main()
