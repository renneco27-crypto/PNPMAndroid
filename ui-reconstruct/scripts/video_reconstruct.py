#!/usr/bin/env python3
"""
video_reconstruct.py — Ground-truth frame extractor, pixel geometry measurer,
and 50% opacity color-coded onion-skin verifier for /ui-reconstruct (Video Mode).

Algorithm = knowledge & verification only (never emits HTML/SVG).
The LLM reads the extracted sheets, measurements JSON, and onion-skin diffs
to author 100% of the deterministic, interactive HTML/CSS/JS recreation.

Subcommands:
  extract   Probe video, dump native-fps frames, build overview sheets + scene cuts
  strip     Generate a zoomed native-fps transition strip for a frame range / ROI
  measure   Measure exact pixel bands, diff bboxes (e.g. cursors), and smooth curves
  onion     Capture HTML via window.renderFrame(f) and build 50% onion-skin sheets
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def run_ffprobe(video_path: str) -> dict:
    cmd = [
        "ffprobe", "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate,nb_frames,duration",
        "-of", "json",
        video_path,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    stream = json.loads(res.stdout)["streams"][0]
    num, den = stream["r_frame_rate"].split("/")
    fps = round(float(num) / float(den), 3)
    duration = float(stream.get("duration") or 0)
    nb_frames = int(stream.get("nb_frames") or round(duration * fps))
    return {
        "width": int(stream["width"]),
        "height": int(stream["height"]),
        "fps": fps,
        "durationSec": round(duration, 3),
        "totalFrames": nb_frames,
    }


def detect_scene_motion(frames_dir: Path, total_frames: int, fps: float) -> dict:
    """Compute lightweight frame-to-frame delta curve & likely scene transitions."""
    step = max(1, int(round(fps / 5.0)))  # ~5 samples/sec
    prev = None
    deltas = []
    for f in range(0, total_frames, step):
        fp = frames_dir / f"f_{f + 1:04d}.png"
        if not fp.exists():
            continue
        arr = np.array(Image.open(fp).convert("L").resize((160, 90)), dtype=np.float32)
        if prev is not None:
            d = float(np.abs(arr - prev).mean())
            deltas.append({"frame": f, "timeSec": round(f / fps, 2), "delta": round(d, 2)})
        prev = arr

    if not deltas:
        return {"motionSpikes": [], "suggestedCuts": []}

    vals = [x["delta"] for x in deltas]
    thresh = max(4.0, float(np.mean(vals) + 1.4 * np.std(vals)))
    spikes = [x for x in deltas if x["delta"] >= thresh]

    # Cluster spikes within 1.0s into scene transition anchors
    cuts = []
    for sp in spikes:
        if not cuts or (sp["frame"] - cuts[-1]["frame"]) > fps * 1.0:
            cuts.append(sp)
        elif sp["delta"] > cuts[-1]["delta"]:
            cuts[-1] = sp
    return {"motionSpikes": spikes, "suggestedCuts": cuts}


def cmd_extract(args):
    video = Path(args.video).resolve()
    out_dir = Path(args.out).resolve()
    native_dir = out_dir / "frames_native"
    sheets_dir = out_dir / "sheets"
    native_dir.mkdir(parents=True, exist_ok=True)
    sheets_dir.mkdir(parents=True, exist_ok=True)

    meta = run_ffprobe(str(video))
    print(f"[extract] Video: {meta['width']}x{meta['height']} @ {meta['fps']}fps, {meta['durationSec']}s ({meta['totalFrames']} frames)")

    # Extract all native-fps frames once
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(video), str(native_dir / "f_%04d.png")],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True,
    )
    actual_files = sorted(native_dir.glob("f_*.png"))
    meta["totalFrames"] = len(actual_files)

    # Build overview contact sheets at overview_fps (default 5fps, 5x6 = 30 tiles/sheet)
    step = max(1, int(round(meta["fps"] / args.overview_fps)))
    sample_indices = list(range(0, meta["totalFrames"], step))
    cols, rows = 5, 6
    tw = args.tile_width
    th = max(60, int(round(tw * meta["height"] / meta["width"])))

    sheet_paths = []
    for s in range(0, len(sample_indices), cols * rows):
        chunk = sample_indices[s : s + cols * rows]
        sheet = Image.new("RGB", (cols * tw, rows * th), (18, 18, 20))
        draw = ImageDraw.Draw(sheet)
        for idx, f_idx in enumerate(chunk):
            im = Image.open(native_dir / f"f_{f_idx + 1:04d}.png").resize((tw, th), Image.LANCZOS)
            r, c = divmod(idx, cols)
            sheet.paste(im, (c * tw, r * th))
            lbl = f"f{f_idx:03d} ({f_idx / meta['fps']:.1f}s)"
            draw.rectangle([c * tw + 2, r * th + 2, c * tw + 112, r * th + 17], fill=(0, 0, 0))
            draw.text((c * tw + 5, r * th + 4), lbl, fill=(255, 225, 0))
        sp = sheets_dir / f"overview_sheet_{s // (cols * rows) + 1}.png"
        sheet.save(sp)
        sheet_paths.append(str(sp))

    motion = detect_scene_motion(native_dir, meta["totalFrames"], meta["fps"])
    manifest = {
        "sourceVideo": str(video),
        "workDir": str(out_dir),
        "meta": meta,
        "overviewSheets": sheet_paths,
        "suggestedSceneTransitions": motion["suggestedCuts"],
    }
    manifest_path = out_dir / "video_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[extract] Extracted {meta['totalFrames']} native frames, {len(sheet_paths)} overview sheets.")
    print(f"[extract] Manifest written: {manifest_path}")
    print(f"[extract] Suggested transition spikes: {[c['frame'] for c in motion['suggestedCuts']]}")


def cmd_strip(args):
    work_dir = Path(args.work_dir).resolve()
    native_dir = work_dir / "frames_native"
    strips_dir = work_dir / "strips"
    strips_dir.mkdir(parents=True, exist_ok=True)
    meta = json.loads((work_dir / "video_manifest.json").read_text(encoding="utf-8"))["meta"]

    crop = None
    if args.crop:
        crop = tuple(int(x) for x in args.crop.split(","))
        cw, ch = crop[2] - crop[0], crop[3] - crop[1]
    else:
        cw, ch = meta["width"], meta["height"]

    frames = list(range(args.start, args.end + 1, args.step))
    cols = args.cols
    rows = (len(frames) + cols - 1) // cols
    tw = args.tile_width
    th = max(32, int(round(tw * ch / cw)))

    sheet = Image.new("RGB", (cols * tw, rows * th), (18, 18, 20))
    draw = ImageDraw.Draw(sheet)
    for idx, f_idx in enumerate(frames):
        fp = native_dir / f"f_{f_idx + 1:04d}.png"
        if not fp.exists():
            continue
        im = Image.open(fp)
        if crop:
            im = im.crop(crop)
        im = im.resize((tw, th), Image.LANCZOS)
        r, c = divmod(idx, cols)
        sheet.paste(im, (c * tw, r * th))
        lbl = f"f{f_idx:03d} ({f_idx / meta['fps']:.2f}s)"
        draw.rectangle([c * tw + 2, r * th + 2, c * tw + 104, r * th + 16], fill=(0, 0, 0))
        draw.text((c * tw + 4, r * th + 3), lbl, fill=(0, 255, 180))

    out_path = strips_dir / f"{args.name}.png"
    sheet.save(out_path)
    print(f"[strip] Saved {len(frames)} frames to {out_path}")


def find_foreground_bands(im_rgb: np.ndarray, bg_mode: str = "white", tol: int = 12):
    if bg_mode == "white":
        mask = (im_rgb[:, :, 0] < 255 - tol) | (im_rgb[:, :, 1] < 255 - tol) | (im_rgb[:, :, 2] < 255 - tol)
    else:
        mask = (im_rgb[:, :, 0] > tol) | (im_rgb[:, :, 1] > tol) | (im_rgb[:, :, 2] > tol)

    row_has = mask.any(axis=1)
    bands = []
    in_b = False
    start = 0
    for y, v in enumerate(row_has):
        if v and not in_b:
            start = y
            in_b = True
        elif not v and in_b:
            end = y - 1
            in_b = False
            if end - start + 1 >= 3:
                xs = np.where(mask[start : end + 1].any(axis=0))[0]
                x0, x1 = int(xs.min()), int(xs.max())
                bands.append({
                    "x0": x0, "y0": start, "x1": x1, "y1": end,
                    "w": x1 - x0 + 1, "h": end - start + 1,
                    "cx": round((x0 + x1) / 2.0, 1), "cy": round((start + end) / 2.0, 1),
                })
    if in_b:
        end = len(row_has) - 1
        xs = np.where(mask[start : end + 1].any(axis=0))[0]
        if len(xs):
            x0, x1 = int(xs.min()), int(xs.max())
            bands.append({
                "x0": x0, "y0": start, "x1": x1, "y1": end,
                "w": x1 - x0 + 1, "h": end - start + 1,
                "cx": round((x0 + x1) / 2.0, 1), "cy": round((start + end) / 2.0, 1),
            })
    return bands


def cmd_measure(args):
    work_dir = Path(args.work_dir).resolve()
    native_dir = work_dir / "frames_native"
    report = {"frameBands": {}, "diffs": {}, "trackedPaths": {}}

    if args.frames:
        for f_str in args.frames.split(","):
            f_idx = int(f_str.strip())
            fp = native_dir / f"f_{f_idx + 1:04d}.png"
            if not fp.exists():
                continue
            arr = np.array(Image.open(fp).convert("RGB"))
            bands = find_foreground_bands(arr, bg_mode=args.bg, tol=args.tol)
            report["frameBands"][f"f{f_idx:03d}"] = bands
            print(f"[measure] f{f_idx:03d}: {len(bands)} bands -> " +
                  " | ".join(f"y=[{b['y0']}..{b['y1']}] cy={b['cy']} w={b['w']} cx={b['cx']}" for b in bands))

    if args.diff:
        for pair in args.diff:
            f1, f0 = (int(x) for x in pair.split(","))
            im1 = np.array(Image.open(native_dir / f"f_{f1 + 1:04d}.png").convert("RGB"), dtype=int)
            im0 = np.array(Image.open(native_dir / f"f_{f0 + 1:04d}.png").convert("RGB"), dtype=int)
            diff = np.abs(im1 - im0).max(axis=2)
            ys, xs = np.where(diff > 38)
            if len(xs):
                box = {
                    "x0": int(xs.min()), "y0": int(ys.min()),
                    "x1": int(xs.max()), "y1": int(ys.max()),
                    "w": int(xs.max() - xs.min() + 1), "h": int(ys.max() - ys.min() + 1),
                    "cx": round(float(xs.mean()), 1), "cy": round(float(ys.mean()), 1),
                }
                report["diffs"][f"f{f1:03d}_minus_f{f0:03d}"] = box
                print(f"[measure] diff f{f1:03d}-f{f0:03d}: w={box['w']} h={box['h']} cx={box['cx']} cy={box['cy']}")

    if args.track_dark:
        # Format: start,end,step,x0,y0,x1,y1
        s, e, st, x0, y0, x1, y1 = (int(v) for v in args.track_dark.split(","))
        pts = []
        for f_idx in range(s, e + 1, st):
            fp = native_dir / f"f_{f_idx + 1:04d}.png"
            if not fp.exists():
                continue
            arr = np.array(Image.open(fp).convert("RGB"))
            sub = arr[y0:y1, x0:x1]
            dark = (sub[:, :, 0] < 40) & (sub[:, :, 1] < 40) & (sub[:, :, 2] < 40)
            ys, xs = np.where(dark)
            if len(xs) > 10:
                pts.append([f_idx, round(float(xs.mean() + x0), 1), round(float(ys.mean() + y0), 1)])
        report["trackedPaths"]["dark_centroid"] = pts
        print(f"[measure] Tracked {len(pts)} curve points from f{s}..f{e} (step {st})")

    out_path = work_dir / "measurements.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"[measure] Saved: {out_path}")


def cmd_onion(args):
    from playwright.sync_api import sync_playwright

    work_dir = Path(args.work_dir).resolve()
    native_dir = work_dir / "frames_native"
    html_path = Path(args.html).resolve()
    verify_dir = work_dir / "onion_verify"
    verify_dir.mkdir(parents=True, exist_ok=True)

    meta = json.loads((work_dir / "video_manifest.json").read_text(encoding="utf-8"))["meta"]
    frames = [int(x.strip()) for x in args.frames.split(",")]

    with sync_playwright() as p:
        browser = None
        for ch in [args.channel, "msedge", "chrome", None]:
            try:
                browser = p.chromium.launch(channel=ch) if ch else p.chromium.launch()
                break
            except Exception:
                continue
        if browser is None:
            raise RuntimeError("Could not launch Chromium, Edge, or Chrome via Playwright.")

        page = browser.new_page(viewport={"width": 1024, "height": 768})
        url = "file:///" + str(html_path).replace("\\", "/") + f"?frame={frames[0]}"
        page.goto(url, wait_until="networkidle")
        page.wait_for_timeout(250)
        loc = page.locator(args.selector)

        for f_idx in frames:
            page.evaluate(f"if (window.renderFrame) window.renderFrame({f_idx});")
            page.wait_for_timeout(30)
            loc.screenshot(path=str(verify_dir / f"html_{f_idx:03d}.png"))
        browser.close()

    # Build 3-column 50% opacity color-coded onion-skin sheets (max 8 rows/sheet)
    tw = args.tile_width
    th = max(60, int(round(tw * meta["height"] / meta["width"])))
    scores = []
    per_sheet = 8

    for sheet_idx in range(0, len(frames), per_sheet):
        chunk = frames[sheet_idx : sheet_idx + per_sheet]
        sheet = Image.new("RGB", (tw * 3 + 16, th * len(chunk)), (22, 22, 26))
        draw = ImageDraw.Draw(sheet)

        for row, f_idx in enumerate(chunk):
            ref = Image.open(native_dir / f"f_{f_idx + 1:04d}.png").convert("RGB").resize((tw, th), Image.LANCZOS)
            htm = Image.open(verify_dir / f"html_{f_idx:03d}.png").convert("RGB").resize((tw, th), Image.LANCZOS)

            r_gray = np.array(ref, dtype=np.float32).mean(axis=2)
            h_gray = np.array(htm, dtype=np.float32).mean(axis=2)
            ref_ink = 255.0 - r_gray
            htm_ink = 255.0 - h_gray

            # Ink IoU score (for ink pixels > 25)
            r_bin = ref_ink > 25
            h_bin = htm_ink > 25
            union = int((r_bin | h_bin).sum())
            inter = int((r_bin & h_bin).sum())
            iou = round(inter / union, 3) if union > 0 else 1.0
            scores.append({"frame": f_idx, "inkIoU": iou})

            # Color-coded 50% onion-skin: Red=Ref only, Cyan=HTML only, Black=Overlap
            onion = np.zeros((th, tw, 3), dtype=np.float32)
            onion[:, :, 0] = np.clip(255.0 - htm_ink * 0.85 - ref_ink * 0.25, 0, 255)
            onion[:, :, 1] = np.clip(255.0 - ref_ink * 0.85 - htm_ink * 0.30, 0, 255)
            onion[:, :, 2] = np.clip(255.0 - ref_ink * 0.55 - htm_ink * 0.55, 0, 255)
            onion_im = Image.fromarray(onion.astype(np.uint8))

            y = row * th
            sheet.paste(ref, (0, y))
            sheet.paste(htm, (tw + 8, y))
            sheet.paste(onion_im, (tw * 2 + 16, y))
            labels = [
                (4, f"REF f{f_idx:03d}", (0, 255, 180)),
                (tw + 12, f"HTML f{f_idx:03d}", (255, 220, 0)),
                (tw * 2 + 20, f"50% ONION f{f_idx:03d} (IoU:{iou:.2f})", (255, 160, 255)),
            ]
            for cx, lbl, col in labels:
                draw.rectangle([cx, y + 3, cx + len(lbl) * 6 + 8, y + 18], fill=(0, 0, 0))
                draw.text((cx + 4, y + 5), lbl, fill=col)

        out_sheet = verify_dir / f"onion_skin_sheet_{sheet_idx // per_sheet + 1}.png"
        sheet.save(out_sheet)
        print(f"[onion] Saved: {out_sheet}")

    (verify_dir / "onion_scores.json").write_text(json.dumps(scores, indent=2), encoding="utf-8")
    avg_iou = round(sum(s["inkIoU"] for s in scores) / max(1, len(scores)), 3)
    print(f"[onion] Mean ink IoU across {len(scores)} frames: {avg_iou}")


def main():
    parser = argparse.ArgumentParser(description="Video-to-HTML ground-truth extraction & onion-skin QA CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ext = sub.add_parser("extract", help="Probe video, extract native frames, build overview sheets & cuts")
    p_ext.add_argument("video", help="Path to source video (.mp4, .mov, .webm)")
    p_ext.add_argument("-o", "--out", required=True, help="Output working directory")
    p_ext.add_argument("--overview-fps", type=float, default=5.0, help="Overview contact sheet FPS (default: 5)")
    p_ext.add_argument("--tile-width", type=int, default=320, help="Tile width in overview sheets (default: 320)")
    p_ext.set_defaults(func=cmd_extract)

    p_str = sub.add_parser("strip", help="Generate zoomed native-fps transition strip")
    p_str.add_argument("work_dir", help="Working directory from extract")
    p_str.add_argument("--start", type=int, required=True)
    p_str.add_argument("--end", type=int, required=True)
    p_str.add_argument("--step", type=int, default=2)
    p_str.add_argument("--name", required=True, help="Output strip filename (without .png)")
    p_str.add_argument("--crop", default=None, help="Optional crop x0,y0,x1,y1")
    p_str.add_argument("--cols", type=int, default=6)
    p_str.add_argument("--tile-width", type=int, default=256)
    p_str.set_defaults(func=cmd_strip)

    p_mea = sub.add_parser("measure", help="Measure exact pixel bounding boxes, diffs, and moving curves")
    p_mea.add_argument("work_dir", help="Working directory from extract")
    p_mea.add_argument("--frames", default="", help="Comma-separated frame indices to measure bands")
    p_mea.add_argument("--bg", choices=["white", "dark"], default="white")
    p_mea.add_argument("--tol", type=int, default=12, help="Background tolerance (default: 12)")
    p_mea.add_argument("--diff", action="append", default=[], help="Pair f_cur,f_clean to isolate added element bbox")
    p_mea.add_argument("--track-dark", default=None, help="Track dark moving centroid: start,end,step,x0,y0,x1,y1")
    p_mea.set_defaults(func=cmd_measure)

    p_oni = sub.add_parser("onion", help="Render HTML via window.renderFrame(f) and build 50% onion-skin sheets")
    p_oni.add_argument("work_dir", help="Working directory from extract")
    p_oni.add_argument("--html", required=True, help="Path to HTML recreation file")
    p_oni.add_argument("--frames", required=True, help="Comma-separated frame indices to verify")
    p_oni.add_argument("--selector", default="#stageFrame", help="CSS selector of stage element to capture")
    p_oni.add_argument("--channel", default="msedge", help="Playwright browser channel (msedge/chrome)")
    p_oni.add_argument("--tile-width", type=int, default=384)
    p_oni.set_defaults(func=cmd_onion)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
