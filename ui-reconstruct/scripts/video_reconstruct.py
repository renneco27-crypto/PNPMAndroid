#!/usr/bin/env python3
"""
video_reconstruct.py — Ground-truth frame extractor, pixel geometry measurer,
and 50% opacity color-coded onion-skin verifier for /ui-reconstruct (Video Mode).

Algorithm = knowledge & verification only (never emits HTML/SVG).
The LLM reads the extracted sheets, measurements JSON, and onion-skin diffs
to author 100% of the deterministic, interactive HTML/CSS/JS recreation.

Subcommands:
  extract      Probe video, dump native-fps frames, build overview sheets + scene cuts
  strip        Generate a zoomed native-fps transition strip for a frame range / ROI
  measure      Measure exact pixel bands, diff bboxes (e.g. cursors), and smooth curves
  track-table  Emit ready-to-paste [frame, cx, cy, w, h] JS lookup table across a window
  plot-coords  Draw visual 50/100px coordinate-grid overlay PNGs with bboxes & motion paths
  onion        Capture HTML via window.renderFrame(f), build 50% onion-skin sheets + Pink-Ghost % table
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


def border_bg_color(arr_rgb: np.ndarray) -> np.ndarray:
    """Estimate a frame's dominant background RGB from its outer 6px border median."""
    h, w, _ = arr_rgb.shape
    p = min(6, max(1, h // 20), max(1, w // 20))
    border = np.concatenate([
        arr_rgb[:p, :, :].reshape(-1, 3),
        arr_rgb[-p:, :, :].reshape(-1, 3),
        arr_rgb[:, :p, :].reshape(-1, 3),
        arr_rgb[:, -p:, :].reshape(-1, 3),
    ], axis=0)
    return np.median(border, axis=0)


def foreground_mask(arr_rgb: np.ndarray, mode: str = "auto", thresh: float = 34.0) -> np.ndarray:
    """Return boolean mask of foreground pixels using border-median bg or fixed mode."""
    im = arr_rgb.astype(np.float32)
    if mode == "dark":
        return im.mean(axis=2) < 48.0
    if mode == "light":
        return im.mean(axis=2) > 190.0
    if mode == "green":
        return (im[:, :, 1] - im[:, :, 0] > 38.0) & (im[:, :, 1] > 90.0)
    bg = border_bg_color(im)
    dist = np.linalg.norm(im - bg[None, None, :], axis=2)
    return dist > thresh


def draw_coord_grid(im: Image.Image, step_minor: int = 50, step_major: int = 100) -> Image.Image:
    """Overlay crisp 50px minor / 100px major ruler grid with pixel coordinate ticks."""
    out = im.convert("RGBA")
    ov = Image.new("RGBA", out.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    w, h = out.size
    for x in range(0, w, step_minor):
        major = (x % step_major == 0)
        col = (0, 255, 210, 120 if major else 55)
        d.line([(x, 0), (x, h)], fill=col, width=1)
        if major:
            d.rectangle([x + 1, 1, x + 28, 13], fill=(0, 0, 0, 180))
            d.text((x + 3, 2), str(x), fill=(0, 255, 210, 255))
    for y in range(0, h, step_minor):
        major = (y % step_major == 0)
        col = (0, 255, 210, 120 if major else 55)
        d.line([(0, y), (w, y)], fill=col, width=1)
        if major and y > 0:
            d.rectangle([1, y + 1, 28, y + 13], fill=(0, 0, 0, 180))
            d.text((3, y + 2), str(y), fill=(0, 255, 210, 255))
    return Image.alpha_composite(out, ov).convert("RGB")


def cmd_track_table(args):
    work_dir = Path(args.work_dir).resolve()
    native_dir = work_dir / "frames_native"
    roi = tuple(int(v) for v in args.roi.split(",")) if args.roi else None
    rows = []
    for f_idx in range(args.start, args.end + 1, args.step):
        fp = native_dir / f"f_{f_idx + 1:04d}.png"
        if not fp.exists():
            continue
        arr = np.array(Image.open(fp).convert("RGB"))
        ox, oy = 0, 0
        if roi:
            x0, y0, x1, y1 = roi
            arr = arr[y0:y1, x0:x1]
            ox, oy = x0, y0
        m = foreground_mask(arr, mode=args.mode, thresh=args.thresh)
        ys, xs = np.where(m)
        if len(xs) >= args.min_pixels:
            bx0, bx1 = int(xs.min()) + ox, int(xs.max()) + ox
            by0, by1 = int(ys.min()) + oy, int(ys.max()) + oy
            cx = round((bx0 + bx1) / 2.0, 1)
            cy = round((by0 + by1) / 2.0, 1)
            rows.append([f_idx, cx, cy, bx1 - bx0 + 1, by1 - by0 + 1])

    out_path = work_dir / f"track_table_{args.name}.json"
    out_path.write_text(json.dumps({"mode": args.mode, "roi": roi, "table": rows}, indent=2), encoding="utf-8")
    print(f"[track-table] {args.name}: {len(rows)} frames tracked -> {out_path}")
    print("JS sampleTbl array:")
    print(json.dumps(rows))


def cmd_plot_coords(args):
    work_dir = Path(args.work_dir).resolve()
    native_dir = work_dir / "frames_native"
    plots_dir = work_dir / "plots"
    plots_dir.mkdir(parents=True, exist_ok=True)
    frames = [int(x.strip()) for x in args.frames.split(",")]
    roi = tuple(int(v) for v in args.roi.split(",")) if args.roi else None

    trajectory = []
    cols = min(len(frames), args.cols)
    rows_n = (len(frames) + cols - 1) // cols
    meta = json.loads((work_dir / "video_manifest.json").read_text(encoding="utf-8"))["meta"]
    fw, fh = meta["width"], meta["height"]
    sheet = Image.new("RGB", (cols * fw, rows_n * fh), (16, 16, 20))
    plot_data = []

    for idx, f_idx in enumerate(frames):
        fp = native_dir / f"f_{f_idx + 1:04d}.png"
        if not fp.exists():
            continue
        raw = Image.open(fp).convert("RGB")
        arr = np.array(raw)
        ox, oy = 0, 0
        sub = arr
        if roi:
            x0, y0, x1, y1 = roi
            sub = arr[y0:y1, x0:x1]
            ox, oy = x0, y0

        m = foreground_mask(sub, mode=args.mode, thresh=args.thresh)
        plotted = draw_coord_grid(raw, step_minor=50, step_major=100)
        d = ImageDraw.Draw(plotted)
        ys, xs = np.where(m)
        if roi:
            d.rectangle([roi[0], roi[1], roi[2], roi[3]], outline=(255, 220, 0), width=1)
        if len(xs) >= args.min_pixels:
            bx0, bx1 = int(xs.min()) + ox, int(xs.max()) + ox
            by0, by1 = int(ys.min()) + oy, int(ys.max()) + oy
            cx, cy = (bx0 + bx1) / 2.0, (by0 + by1) / 2.0
            bw, bh = bx1 - bx0 + 1, by1 - by0 + 1
            trajectory.append((cx, cy, f_idx))
            plot_data.append({"frame": f_idx, "cx": round(cx, 1), "cy": round(cy, 1), "w": bw, "h": bh, "bbox": [bx0, by0, bx1, by1]})
            d.rectangle([bx0, by0, bx1, by1], outline=(255, 70, 160), width=2)
            # Draw crosshair at exact centroid
            d.line([(cx - 10, cy), (cx + 10, cy)], fill=(255, 230, 0), width=2)
            d.line([(cx, cy - 10), (cx, cy + 10)], fill=(255, 230, 0), width=2)
            lbl = f"f{f_idx:03d} ({cx:.0f},{cy:.0f}) {bw}x{bh}"
            ly = max(16, by0 - 16)
            d.rectangle([bx0, ly, bx0 + len(lbl) * 6 + 6, ly + 14], fill=(0, 0, 0))
            d.text((bx0 + 3, ly + 2), lbl, fill=(255, 230, 0))

        # Draw accumulated motion trajectory polyline
        if len(trajectory) >= 2:
            pts = [(p[0], p[1]) for p in trajectory]
            d.line(pts, fill=(0, 255, 180), width=2)
            for px, py, pf in trajectory:
                d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(0, 255, 180))

        r, c = divmod(idx, cols)
        sheet.paste(plotted, (c * fw, r * fh))

    out_png = plots_dir / f"{args.name}.png"
    out_json = plots_dir / f"{args.name}.json"
    sheet.save(out_png)
    out_json.write_text(json.dumps(plot_data, indent=2), encoding="utf-8")
    print(f"[plot-coords] Saved visual plot PNG: {out_png}")
    print(f"[plot-coords] Saved coordinate JSON: {out_json}")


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

            r_arr = np.array(ref, dtype=np.float32)
            h_arr = np.array(htm, dtype=np.float32)
            r_gray = r_arr.mean(axis=2)
            h_gray = h_arr.mean(axis=2)
            ref_ink = 255.0 - r_gray
            htm_ink = 255.0 - h_gray

            # Foreground-only Pink/Cyan Ghost Error % (ignores flat dark/lime/white backgrounds!)
            r_fg = foreground_mask(r_arr, mode="auto", thresh=34.0)
            h_fg = foreground_mask(h_arr, mode="auto", thresh=34.0)
            fg_union = int((r_fg | h_fg).sum())
            fg_inter = int((r_fg & h_fg).sum())
            pink_only = int((r_fg & ~h_fg).sum())
            cyan_only = int((h_fg & ~r_fg).sum())
            fg_iou = round(fg_inter / fg_union, 3) if fg_union > 0 else 1.0
            pink_pct = round(100.0 * pink_only / fg_union, 1) if fg_union > 0 else 0.0
            cyan_pct = round(100.0 * cyan_only / fg_union, 1) if fg_union > 0 else 0.0
            fg_err = round(100.0 * (pink_only + cyan_only) / fg_union, 1) if fg_union > 0 else 0.0
            scores.append({
                "frame": f_idx,
                "fgIoU": fg_iou,
                "pinkGhostPct": pink_pct,
                "cyanGhostPct": cyan_pct,
                "fgErrorPct": fg_err,
            })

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
                (tw * 2 + 20, f"ONION f{f_idx:03d} FG:{fg_iou:.2f} P:{pink_pct:.0f}% C:{cyan_pct:.0f}%", (255, 160, 255)),
            ]
            for cx, lbl, col in labels:
                draw.rectangle([cx, y + 3, cx + len(lbl) * 6 + 8, y + 18], fill=(0, 0, 0))
                draw.text((cx + 4, y + 5), lbl, fill=col)

        out_sheet = verify_dir / f"onion_skin_sheet_{sheet_idx // per_sheet + 1}.png"
        sheet.save(out_sheet)
        print(f"[onion] Saved: {out_sheet}")

    (verify_dir / "onion_scores.json").write_text(json.dumps(scores, indent=2), encoding="utf-8")
    avg_iou = round(sum(s["fgIoU"] for s in scores) / max(1, len(scores)), 3)
    avg_err = round(sum(s["fgErrorPct"] for s in scores) / max(1, len(scores)), 1)
    print(f"[onion] Foreground-only Mean IoU: {avg_iou} | Mean Pink+Cyan Ghost Error: {avg_err}% across {len(scores)} frames")
    worst = sorted(scores, key=lambda s: s["fgErrorPct"], reverse=True)[:10]
    print("[onion] Worst frames (fix these rows first):")
    for s in worst:
        print(f"   f{s['frame']:03d} | FG IoU={s['fgIoU']:.3f} | Pink={s['pinkGhostPct']:5.1f}% | Cyan={s['cyanGhostPct']:5.1f}% | TotalErr={s['fgErrorPct']:5.1f}%")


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

    p_trk = sub.add_parser("track-table", help="Emit ready-to-paste [frame, cx, cy, w, h] JS table for a motion window")
    p_trk.add_argument("work_dir", help="Working directory from extract")
    p_trk.add_argument("--start", type=int, required=True)
    p_trk.add_argument("--end", type=int, required=True)
    p_trk.add_argument("--step", type=int, default=1)
    p_trk.add_argument("--name", default="elem")
    p_trk.add_argument("--mode", choices=["auto", "dark", "light", "green"], default="auto")
    p_trk.add_argument("--roi", default=None, help="Optional crop x0,y0,x1,y1")
    p_trk.add_argument("--thresh", type=float, default=34.0)
    p_trk.add_argument("--min-pixels", type=int, default=40)
    p_trk.set_defaults(func=cmd_track_table)

    p_plt = sub.add_parser("plot-coords", help="Draw visual 50/100px coordinate-grid overlay PNG with bboxes & motion paths")
    p_plt.add_argument("work_dir", help="Working directory from extract")
    p_plt.add_argument("--frames", required=True, help="Comma-separated frame indices to plot")
    p_plt.add_argument("--name", default="coords_plot")
    p_plt.add_argument("--mode", choices=["auto", "dark", "light", "green"], default="auto")
    p_plt.add_argument("--roi", default=None, help="Optional crop x0,y0,x1,y1")
    p_plt.add_argument("--thresh", type=float, default=34.0)
    p_plt.add_argument("--min-pixels", type=int, default=40)
    p_plt.add_argument("--cols", type=int, default=2)
    p_plt.set_defaults(func=cmd_plot_coords)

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
