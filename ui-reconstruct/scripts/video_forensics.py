#!/usr/bin/env python3
"""
video_forensics.py — Senior-Dev Video-to-HTML Reverse-Engineering Toolkit
Combines:
  1. PySceneDetect (Breakthrough/PySceneDetect) automatic scene/cut discovery
  2. 1-second 5-frame strip cutter + micro-motion transcript scaffold (cut-second)
  3. Duration & second-by-second coverage parity gate (coverage)
  4. Automated pop/snap detector ported from gokayfem/video-to-css (jumps)
  5. Edge-only Small-Pink Onion Skin + 3x auto-zoom callout cropper (onion-micro)
"""
import argparse, json, os, subprocess, sys
from glob import glob
import cv2
import numpy as np


def probe_video(video_path):
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {video_path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    return {"fps": round(fps, 3), "frames": frames, "duration_s": round(frames / fps, 3), "width": w, "height": h}


def cmd_scenes(args):
    from scenedetect import open_video, SceneManager
    from scenedetect.detectors import ContentDetector, AdaptiveDetector

    info = probe_video(args.video)
    video = open_video(args.video)
    sm = SceneManager()
    if args.detector == "adaptive":
        sm.add_detector(AdaptiveDetector(adaptive_threshold=args.threshold))
    else:
        sm.add_detector(ContentDetector(threshold=args.threshold))
    sm.detect_scenes(video, show_progress=False)
    scene_list = sm.get_scene_list()

    os.makedirs(args.out_dir, exist_ok=True)
    records = []
    for idx, (start, end) in enumerate(scene_list, 1):
        records.append({
            "scene": idx,
            "start_s": round(start.seconds, 3),
            "end_s": round(end.seconds, 3),
            "duration_s": round(end.seconds - start.seconds, 3),
            "start_frame": start.frame_num,
            "end_frame": end.frame_num,
        })
    out_json = os.path.join(args.out_dir, "scenes.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump({"video": info, "scene_count": len(records), "scenes": records}, f, indent=2)
    print(f"[scenes] {info['duration_s']}s ({info['frames']}f @ {info['fps']}fps) -> {len(records)} scenes saved to {out_json}")
    for r in records:
        print(f"  S{r['scene']:02d}: {r['start_s']:6.2f}s - {r['end_s']:6.2f}s ({r['duration_s']:4.2f}s) | f{r['start_frame']:04d}..f{r['end_frame']:04d}")


def cmd_cut_second(args):
    cap = cv2.VideoCapture(args.video)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {args.video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_f = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    sec = int(args.second)
    offsets = [0.0, 0.2, 0.4, 0.6, 0.8]
    tiles = []
    f_nums = []
    tw, th = args.tile_w, int(round(args.tile_w * 9 / 16))
    for off in offsets:
        t = sec + off
        fn = min(total_f - 1, max(0, int(round(t * fps))))
        cap.set(cv2.CAP_PROP_POS_FRAMES, fn)
        ok, frame = cap.read()
        if not ok:
            frame = np.zeros((th, tw, 3), dtype=np.uint8)
        else:
            frame = cv2.resize(frame, (tw, th))
        cv2.rectangle(frame, (2, 2), (138, 22), (0, 0, 0), -1)
        cv2.putText(frame, f"t={t:.1f}s f{fn:04d}", (6, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (140, 255, 140), 1, cv2.LINE_AA)
        tiles.append(frame)
        f_nums.append(fn)
    cap.release()

    os.makedirs(args.out_dir, exist_ok=True)
    out_png = os.path.join(args.out_dir, f"sec_{sec:02d}.png")
    cv2.imwrite(out_png, np.hstack(tiles))

    tx_path = os.path.join(args.out_dir, f"sec_{sec:02d}.json")
    if not os.path.exists(tx_path) or args.force:
        skeleton = {
            "second": sec,
            "ref_frames": f_nums,
            "camera": "FILL_ME (static | zoom-in | pan | 3d-corridor)",
            "micro_fx": ["FILL_ME (e.g. pulsing circle wave, chord highlight, brand slide-out)"],
            "easing": "cubic-bezier(0.16, 1, 0.3, 1)",
            "handoff_out": "FILL_ME (hero element continuing to next second, or explicit cut)"
        }
        with open(tx_path, "w", encoding="utf-8") as f:
            json.dump(skeleton, f, indent=2)
    print(f"[cut-second] Saved 1-row 5fps strip: {out_png} | transcript: {tx_path}")


def cmd_coverage(args):
    info = probe_video(args.video)
    total_secs = int(np.ceil(info["duration_s"]))
    covered = set()
    bland = []
    for p in sorted(glob(os.path.join(args.transcript_dir, "sec_*.json"))):
        try:
            d = json.load(open(p, "r", encoding="utf-8"))
            s = int(d["second"])
            covered.add(s)
            cam = str(d.get("camera", "")).lower()
            fx = d.get("micro_fx", [])
            ho = str(d.get("handoff_out", "")).lower()
            if "fill_me" in cam or "fill_me" in ho or (cam == "static" and not fx and ho in ("", "none")):
                bland.append(s)
        except Exception:
            pass
    missing = [s for s in range(total_secs) if s not in covered]
    print(f"[coverage] Video: {info['duration_s']}s ({total_secs}s buckets) | Covered: {len(covered)}/{total_secs}")
    if args.html_duration is not None:
        delta = abs(args.html_duration - info["duration_s"])
        status = "OK" if delta <= 0.5 else "FAIL (duration mismatch!)"
        print(f"  HTML duration: {args.html_duration:.2f}s vs Video: {info['duration_s']:.2f}s -> {status}")
    if missing:
        print(f"  Missing seconds ({len(missing)}): {missing[:25]}{' ...' if len(missing) > 25 else ''}")
        print(f"  Next gap to cut: python video_forensics.py cut-second \"{args.video}\" {missing[0]} \"{args.transcript_dir}\"")
    if bland:
        print(f"  Unfilled / bland seconds: {bland[:20]}")


def cmd_onion_micro(args):
    ref = cv2.imread(args.ref)
    htm = cv2.imread(args.html)
    if ref is None or htm is None:
        raise RuntimeError("Could not read ref or html PNG")
    H, W = 360, 640
    ref = cv2.resize(ref, (W, H))
    htm = cv2.resize(htm, (W, H))

    rg = cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY)
    hg = cv2.cvtColor(htm, cv2.COLOR_BGR2GRAY)
    bg_luma_err = float(abs(rg.mean() - hg.mean()))

    # Structural edge-only Sobel/Canny diff (immune to flat red/colored backgrounds!)
    re = cv2.Canny(rg, 45, 130)
    he = cv2.Canny(hg, 45, 130)
    kernel = np.ones((3, 3), np.uint8)
    re_dil = cv2.dilate(re, kernel, iterations=1)
    he_dil = cv2.dilate(he, kernel, iterations=1)
    pink_edge = (re > 0) & (he_dil == 0)   # REF edge missing in HTML
    cyan_edge = (he > 0) & (re_dil == 0)   # HTML edge missing in REF
    edge_union = max(1, int(((re > 0) | (he > 0)).sum()))
    edge_pink_pct = 100.0 * float(pink_edge.sum()) / edge_union
    edge_cyan_pct = 100.0 * float(cyan_edge.sum()) / edge_union

    # Build edge-highlighted onion skin
    base = cv2.addWeighted(ref, 0.35, htm, 0.35, 0)
    onion = base.copy()
    onion[pink_edge] = (180, 40, 255)   # bright neon pink for missing REF micro-edges
    onion[cyan_edge] = (255, 240, 40)   # bright cyan for extra HTML edges

    # Connected components on dilated pink edges to find the best SMALL-PINK micro-animation cluster (0.15%..12% area)
    cc_mask = cv2.dilate(pink_edge.astype(np.uint8) * 255, np.ones((7, 7), np.uint8), iterations=2)
    n_lbl, _, stats, _ = cv2.connectedComponentsWithStats(cc_mask)
    best_box = None
    best_score = -1
    for i in range(1, n_lbl):
        x, y, bw, bh, area = stats[i]
        area_pct = 100.0 * (bw * bh) / (W * H)
        if 0.15 <= area_pct <= 18.0 and area > 20:
            # Prefer dense micro-animation clusters
            density = float(pink_edge[y:y+bh, x:x+bw].sum()) / max(1, bw * bh)
            sc = density * np.sqrt(area)
            if sc > best_score:
                best_score = sc
                best_box = (x, y, bw, bh)

    if best_box is None:
        best_box = (W // 4, H // 4, W // 2, H // 2)
    bx, by, bw, bh = best_box
    pad = 18
    x0, y0 = max(0, bx - pad), max(0, by - pad)
    x1, y1 = min(W, bx + bw + pad), min(H, by + bh + pad)
    cv2.rectangle(onion, (x0, y0), (x1, y1), (0, 255, 255), 2)

    # 3x zoomed side-by-side crop panel (REF | HTML | EDGE-ONION)
    cw, ch = 213, 180
    c_ref = cv2.resize(ref[y0:y1, x0:x1], (cw, ch), interpolation=cv2.INTER_NEAREST)
    c_htm = cv2.resize(htm[y0:y1, x0:x1], (cw, ch), interpolation=cv2.INTER_NEAREST)
    c_oni = cv2.resize(onion[y0:y1, x0:x1], (W - 2 * cw, ch), interpolation=cv2.INTER_NEAREST)
    for tile, lbl in [(c_ref, "3x REF"), (c_htm, "3x HTML"), (c_oni, "3x SMALL-PINK EDGE")]:
        cv2.rectangle(tile, (0, 0), (140, 18), (0, 0, 0), -1)
        cv2.putText(tile, lbl, (4, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 255, 255), 1, cv2.LINE_AA)
    crop_row = np.hstack([c_ref, c_htm, c_oni])

    cv2.rectangle(onion, (2, 2), (430, 24), (0, 0, 0), -1)
    cv2.putText(onion, f"bg_luma_err={bg_luma_err:.1f} | edge_pink={edge_pink_pct:.1f}% | edge_cyan={edge_cyan_pct:.1f}%",
                (6, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 200, 255), 1, cv2.LINE_AA)
    out = np.vstack([onion, crop_row])
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    cv2.imwrite(args.out, out)
    print(f"[onion-micro] saved {args.out} | bg_luma_err={bg_luma_err:.1f} edge_pink={edge_pink_pct:.1f}% edge_cyan={edge_cyan_pct:.1f}% crop=({x0},{y0},{x1-x0}x{y1-y0})")


def cmd_jumps(args):
    """Ported from gokayfem/video-to-css diagnose.mjs: detects frame-to-frame pops/snaps in HTML."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge", headless=True)
        page = b.new_page(viewport={"width": 1280, "height": 900})
        page.goto("file:///" + os.path.abspath(args.html).replace("\\", "/") + f"?frame={args.start}")
        page.wait_for_timeout(300)
        el = page.locator("#stage")
        prev = None
        steps = []
        for fn in range(args.start, args.end + 1, args.step):
            page.evaluate(f"window.renderFrame({fn})")
            page.wait_for_timeout(12)
            im = cv2.imdecode(np.frombuffer(el.screenshot(), np.uint8), cv2.IMREAD_GRAYSCALE)
            im = cv2.resize(im, (320, 180)).astype(np.float32)
            if prev is not None:
                delta = float(np.abs(im - prev).mean())
                steps.append((fn, delta))
            prev = im
        b.close()
    med = float(np.median([d for _, d in steps])) if steps else 0.0
    thr = max(3.5 * med, 8.0)
    flagged = [(fn, d) for fn, d in steps if d > thr]
    print(f"[jumps] scanned f{args.start}..f{args.end} (step={args.step}) | median_delta={med:.2f} | pop_threshold={thr:.2f}")
    print(f"  Flagged snaps/pops ({len(flagged)}):")
    for fn, d in sorted(flagged, key=lambda x: -x[1])[:15]:
        print(f"    f{fn:04d}: delta_luma={d:.2f}")

    # Static-hold detector (>2.0s / 60 frames motionless)
    holds, run_start = [], None
    for fn, d in steps:
        if d < 0.35:
            if run_start is None:
                run_start = fn - args.step
        else:
            if run_start is not None and (fn - run_start) >= 60:
                holds.append((run_start, fn - args.step, (fn - args.step - run_start) / 30.0))
            run_start = None
    if run_start is not None and (args.end - run_start) >= 60:
        holds.append((run_start, args.end, (args.end - run_start) / 30.0))
    print(f"  Static holds (>2.0s motionless): {len(holds)}")
    for a, b, dur in holds:
        print(f"    f{a:04d}..f{b:04d} ({dur:.2f}s static!)")


def main():
    ap = argparse.ArgumentParser(description="Video-to-HTML Forensics Toolkit")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("scenes", help="Detect all scene/cut boundaries via PySceneDetect")
    p1.add_argument("video"); p1.add_argument("out_dir")
    p1.add_argument("--detector", choices=["content", "adaptive"], default="content")
    p1.add_argument("--threshold", type=float, default=27.0)
    p1.set_defaults(func=cmd_scenes)

    p2 = sub.add_parser("cut-second", help="Cut 1 second = 5 frames into a single 1-row PNG + transcript skeleton")
    p2.add_argument("video"); p2.add_argument("second", type=int); p2.add_argument("out_dir")
    p2.add_argument("--tile-w", type=int, default=320); p2.add_argument("--force", action="store_true")
    p2.set_defaults(func=cmd_cut_second)

    p3 = sub.add_parser("coverage", help="Check duration parity and missing seconds")
    p3.add_argument("video"); p3.add_argument("transcript_dir")
    p3.add_argument("--html-duration", type=float, default=None)
    p3.set_defaults(func=cmd_coverage)

    p4 = sub.add_parser("onion-micro", help="Edge-only Small-Pink Onion Skin + 3x auto-zoom crop")
    p4.add_argument("ref"); p4.add_argument("html"); p4.add_argument("out")
    p4.set_defaults(func=cmd_onion_micro)

    p5 = sub.add_parser("jumps", help="Detect frame-to-frame pops/snaps in rendered HTML")
    p5.add_argument("html"); p5.add_argument("--start", type=int, default=0)
    p5.add_argument("--end", type=int, default=200); p5.add_argument("--step", type=int, default=2)
    p5.set_defaults(func=cmd_jumps)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
