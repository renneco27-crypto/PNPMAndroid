#!/usr/bin/env python3
"""
promo_studio.py — Reusable Full HD (1920x1080) Cinema-Framed Launch Film Exporter
with Microsoft Edge / Bing Neural TTS Male Narrator + Real Royalty-Free Music + Tactile Foley.

Part of the `kinetic-promo-director` skill. Any AI can pass an HTML promo (exposing
`window.renderFrame(f)`) + a JSON script config to automatically produce a theater-framed
1080p H.264 MP4 with neural voiceover, ducked music, and synced foley SFX.

Usage:
  python promo_studio.py --html promo/index.html --script promo/voiceover_script.json --out promo/stylepeek_launch_film.mp4
"""

import argparse
import asyncio
import base64
import json
import subprocess
import tempfile
from pathlib import Path

import edge_tts
from playwright.sync_api import sync_playwright


async def synthesize_voiceover(cues: list, voice: str, rate: str, out_dir: Path) -> list:
    """Generate MP3 clips via Microsoft Edge / Bing Neural TTS for each cue."""
    results = []
    for idx, cue in enumerate(cues):
        out_mp3 = out_dir / f"vo_{idx:02d}.mp3"
        comm = edge_tts.Communicate(cue["text"], voice=voice, rate=rate)
        await comm.save(str(out_mp3))
        results.append({
            "frame": int(cue["frame"]),
            "path": out_mp3,
            "volume": float(cue.get("volume", 1.15)),
        })
        print(f"[promo_studio] Neural TTS ({voice}) f{cue['frame']:03d}: {cue['text']}", flush=True)
    return results


def build_final_mix(video_in: Path, audio_dir: Path, vo_clips: list, sfx_cues: list, bgm_file: str, bgm_vol: float, fps: int, total_frames: int, video_out: Path):
    duration_sec = total_frames / float(fps)
    inputs = ["-i", str(video_in)]
    filters = []
    mix_labels = []
    in_idx = 1

    # 1. Background music bed (ducked cleanly under neural voiceover)
    bgm_path = audio_dir / bgm_file
    if bgm_path.exists():
        inputs += ["-i", str(bgm_path)]
        fade_out_start = max(1.0, duration_sec - 1.8)
        filters.append(
            f"[{in_idx}:a]atrim=0:{duration_sec:.2f},volume={bgm_vol:.2f},"
            f"afade=t=in:st=0:d=0.8,afade=t=out:st={fade_out_start:.2f}:d=1.8[bgm]"
        )
        mix_labels.append("[bgm]")
        in_idx += 1

    # 2. Tactile foley SFX cues
    for cue in sfx_cues:
        fp = audio_dir / cue["file"]
        if not fp.exists():
            continue
        inputs += ["-i", str(fp)]
        ms = int(round((int(cue["frame"]) / float(fps)) * 1000))
        vol = float(cue.get("volume", 0.45))
        trim_d = cue.get("trimSec")
        trim_part = f"atrim=0:{float(trim_d):.2f}," if trim_d else ""
        filters.append(f"[{in_idx}:a]{trim_part}volume={vol:.2f},adelay={ms}|{ms}[s{in_idx}]")
        mix_labels.append(f"[s{in_idx}]")
        in_idx += 1

    # 3. Microsoft Edge Neural Voiceover clips
    for vo in vo_clips:
        inputs += ["-i", str(vo["path"])]
        ms = int(round((vo["frame"] / float(fps)) * 1000))
        filters.append(f"[{in_idx}:a]volume={vo['volume']:.2f},adelay={ms}|{ms}[v{in_idx}]")
        mix_labels.append(f"[v{in_idx}]")
        in_idx += 1

    if not mix_labels:
        video_in.replace(video_out)
        return

    filters.append(
        f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0,"
        f"alimiter=limit=0.95[aout]"
    )

    cmd = [
        "ffmpeg", "-y",
        *inputs,
        "-filter_complex", ";".join(filters),
        "-map", "0:v:0",
        "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        "-shortest",
        str(video_out),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    video_in.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="1080p Cinema-Framed Promo Studio with Bing/Edge Neural TTS")
    parser.add_argument("--html", required=True, help="Path to deterministic promo index.html")
    parser.add_argument("--script", required=True, help="Path to JSON voiceover + SFX script")
    parser.add_argument("--out", required=True, help="Output Full HD MP4 path")
    parser.add_argument("--channel", default="msedge", help="Playwright browser channel (msedge or chrome)")
    args = parser.parse_args()

    html_path = Path(args.html).resolve()
    script_cfg = json.loads(Path(args.script).read_text(encoding="utf-8"))
    out_path = Path(args.out).resolve()
    silent_path = out_path.with_name(out_path.stem + "_silent.mp4")
    audio_dir = html_path.parent / "assets" / "audio"

    fps = int(script_cfg.get("fps", 30))
    total_frames = int(script_cfg.get("totalFrames", 960))
    voice = script_cfg.get("voice", "en-US-AndrewNeural")
    rate = script_cfg.get("rate", "+4%")
    bgm_file = script_cfg.get("bgm", "bgm_tech.mp3")
    bgm_vol = float(script_cfg.get("bgmVolume", 0.16))
    cinema_pad_color = script_cfg.get("cinemaPadColor", "0x0A0A0C")
    inner_w = int(script_cfg.get("cinemaInnerWidth", 1600))
    inner_h = int(script_cfg.get("cinemaInnerHeight", 900))

    # Full HD 1920x1080 with sleek movie-theater dark matte padding on all 4 sides!
    vf_cinema = (
        f"scale={inner_w}:{inner_h}:flags=lanczos,"
        f"pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color={cinema_pad_color}"
    )

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        print(f"[promo_studio] Synthesizing {len(script_cfg.get('voiceover', []))} neural voiceover lines...", flush=True)
        vo_clips = asyncio.run(synthesize_voiceover(script_cfg.get("voiceover", []), voice, rate, tmp_dir))

        ff_cmd = [
            "ffmpeg", "-y",
            "-f", "image2pipe",
            "-vcodec", "mjpeg",
            "-r", str(fps),
            "-i", "-",
            "-vf", vf_cinema,
            "-c:v", "libx264",
            "-profile:v", "high",
            "-pix_fmt", "yuv420p",
            "-crf", "16",
            "-movflags", "+faststart",
            str(silent_path),
        ]

        # IMPORTANT: stderr=DEVNULL prevents pipe buffer deadlock on long renders!
        proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(channel=args.channel)
                page = browser.new_page(viewport={"width": 1200, "height": 860})
                page.goto("file:///" + str(html_path).replace("\\", "/") + "?frame=0", wait_until="networkidle")
                page.wait_for_timeout(250)
                box = page.locator("#stageFrame").bounding_box()
                cdp = page.context.new_cdp_session(page)
                clip = {"x": box["x"], "y": box["y"], "width": box["width"], "height": box["height"], "scale": 1}

                for f in range(total_frames):
                    page.evaluate(f"window.renderFrame({f})")
                    res = cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 95, "clip": clip})
                    proc.stdin.write(base64.b64decode(res["data"]))
                    if f % 120 == 0 or f == total_frames - 1:
                        print(f"[promo_studio] Rendered {f + 1}/{total_frames}", flush=True)
                browser.close()
        finally:
            if proc.stdin:
                proc.stdin.close()
            ret = proc.wait()
            if ret != 0:
                raise RuntimeError(f"ffmpeg video encode failed with exit code {ret}")

        print("[promo_studio] Mixing 1080p cinema video + Neural TTS + Mixkit BGM + tactile foley...", flush=True)
        build_final_mix(
            silent_path, audio_dir, vo_clips,
            script_cfg.get("sfx", []), bgm_file, bgm_vol,
            fps, total_frames, out_path,
        )

    print(f"[promo_studio] COMPLETE -> {out_path}", flush=True)


if __name__ == "__main__":
    main()
