#!/usr/bin/env python3
"""
fit_3d_pose.py — Reusable Three.js 3D Silhouette & Rotation Angle Matcher
for /ui-reconstruct (Video Mode & Image Mode).

Sweeps (rotX, rotY, rotZ, scale, tubeRadius) in a coarse-to-fine headless WebGL
search against the extracted foreground mask of a native reference frame so 3D
objects (e.g. TorusKnot pretzel, Torus, Sphere, Box) match mathematically instead
of by eyeballing rotation angles.

Usage:
  python fit_3d_pose.py --ref frames_native/f_0020.png --roi 350,55,620,320 `
    --geom torusKnot --mode green --out fit_s1_knot
"""

import argparse
import base64
import io
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright


HARNESS_HTML = r"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
  html,body{margin:0;padding:0;background:#000;overflow:hidden;}
  canvas{display:block;}
</style>
<script src="https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.min.js"></script>
</head><body>
<canvas id="c" width="__W__" height="__H__"></canvas>
<script>
const W = __W__, H = __H__;
const renderer = new THREE.WebGLRenderer({canvas: document.getElementById('c'), alpha: true, antialias: false, preserveDrawingBuffer: true});
renderer.setSize(W, H, false);
const scene = new THREE.Scene();
const cam = new THREE.PerspectiveCamera(34, W / H, 0.1, 100);
cam.position.set(0, 0, 7.5);
const mat = new THREE.MeshBasicMaterial({color: 0xffffff});
let mesh = null, curKey = '';

function setGeom(geom, tube, p, q) {
  const key = `${geom}|${tube.toFixed(3)}|${p}|${q}`;
  if (key === curKey && mesh) return;
  curKey = key;
  if (mesh) { scene.remove(mesh); mesh.geometry.dispose(); }
  let g;
  if (geom === 'torusKnot') g = new THREE.TorusKnotGeometry(1.0, tube, 96, 16, p, q);
  else if (geom === 'torus') g = new THREE.TorusGeometry(1.0, tube, 16, 48);
  else if (geom === 'sphere') g = new THREE.SphereGeometry(1.0, 24, 18);
  else g = new THREE.BoxGeometry(1.4, 1.4, 1.4);
  mesh = new THREE.Mesh(g, mat);
  scene.add(mesh);
}

window.renderPose = function(geom, tube, p, q, rx, ry, rz, s) {
  setGeom(geom, tube, p, q);
  mesh.rotation.set(rx, ry, rz);
  mesh.scale.set(s, s, s);
  renderer.clear();
  renderer.render(scene, cam);
  return renderer.domElement.toDataURL('image/png');
};
</script></body></html>"""


def extract_mask(img: Image.Image, mode: str, thresh: float) -> np.ndarray:
    im = np.array(img.convert("RGB"), dtype=np.float32)
    if mode == "green":
        return (im[:, :, 1] - im[:, :, 0] > 38.0) & (im[:, :, 1] > 90.0)
    if mode == "dark":
        return im.mean(axis=2) < 55.0
    if mode == "light":
        return im.mean(axis=2) > 190.0
    # auto: border-median background distance
    h, w, _ = im.shape
    p = min(5, max(1, h // 16), max(1, w // 16))
    border = np.concatenate([
        im[:p, :, :].reshape(-1, 3),
        im[-p:, :, :].reshape(-1, 3),
        im[:, :p, :].reshape(-1, 3),
        im[:, -p:, :].reshape(-1, 3),
    ], axis=0)
    bg = np.median(border, axis=0)
    return np.linalg.norm(im - bg[None, None, :], axis=2) > thresh


def data_url_to_mask(data_url: str, size: tuple) -> np.ndarray:
    raw = base64.b64decode(data_url.split(",", 1)[1])
    im = Image.open(io.BytesIO(raw)).convert("RGBA").resize(size, Image.NEAREST)
    return np.array(im)[:, :, 3] > 120


def mask_iou(a: np.ndarray, b: np.ndarray) -> float:
    inter = int((a & b).sum())
    union = int((a | b).sum())
    return (inter / union) if union > 0 else 0.0


def main():
    ap = argparse.ArgumentParser(description="Coarse-to-fine Three.js 3D pose & silhouette matcher")
    ap.add_argument("--ref", required=True, help="Path to native reference frame PNG")
    ap.add_argument("--roi", default=None, help="Optional crop x0,y0,x1,y1 around the 3D object")
    ap.add_argument("--geom", choices=["torusKnot", "torus", "sphere", "box"], default="torusKnot")
    ap.add_argument("--p", type=int, default=2, help="TorusKnot p parameter (default: 2)")
    ap.add_argument("--q", type=int, default=3, help="TorusKnot q parameter (default: 3)")
    ap.add_argument("--mode", choices=["green", "auto", "dark", "light"], default="green")
    ap.add_argument("--thresh", type=float, default=36.0)
    ap.add_argument("--out", required=True, help="Output directory for fit_3d_result.json and fit_3d_verify.png")
    ap.add_argument("--channel", default="msedge")
    args = ap.parse_args()

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    raw = Image.open(args.ref).convert("RGB")
    if args.roi:
        x0, y0, x1, y1 = (int(v) for v in args.roi.split(","))
        crop = raw.crop((x0, y0, x1, y1))
    else:
        crop = raw

    # Work at compact 160x160 aspect-preserving resolution for fast WebGL sweep
    cw, ch = crop.size
    sw = 140
    sh = max(48, int(round(sw * ch / cw)))
    ref_small = crop.resize((sw, sh), Image.LANCZOS)
    ref_mask = extract_mask(ref_small, args.mode, args.thresh)

    # Center the reference mask slightly if needed? We sweep rotations + scale + tube
    html = HARNESS_HTML.replace("__W__", str(sw)).replace("__H__", str(sh))
    harness_path = out_dir / "_fit_harness.html"
    harness_path.write_text(html, encoding="utf-8")

    best = {"iou": -1.0, "rx": 0.0, "ry": 0.0, "rz": 0.0, "scale": 1.0, "tube": 0.25}
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=args.channel)
        page = browser.new_page(viewport={"width": sw, "height": sh})
        page.goto(harness_path.as_uri(), wait_until="networkidle")
        page.wait_for_timeout(150)

        def eval_pose(rx, ry, rz, s, tube):
            url = page.evaluate(f"window.renderPose('{args.geom}', {tube:.4f}, {args.p}, {args.q}, {rx:.4f}, {ry:.4f}, {rz:.4f}, {s:.4f})")
            m = data_url_to_mask(url, (sw, sh))
            return mask_iou(ref_mask, m)

        # Stage 1: Coarse sweep over (rx, ry, rz, scale, tube)
        print("[fit_3d_pose] Stage 1: Coarse pose sweep...", flush=True)
        for tube in ([0.20, 0.26, 0.34] if args.geom in ("torusKnot", "torus") else [0.25]):
            for s in [0.85, 1.05, 1.25]:
                for rx in [-0.6, 0.0, 0.6]:
                    for ry in [-0.8, 0.0, 0.8]:
                        for rz in [0.0, 1.05, 2.1, 3.14, 4.19, 5.24]:
                            score = eval_pose(rx, ry, rz, s, tube)
                            if score > best["iou"]:
                                best = {"iou": score, "rx": rx, "ry": ry, "rz": rz, "scale": s, "tube": tube}

        print(f"[fit_3d_pose] Coarse best IoU={best['iou']:.3f} -> {best}", flush=True)

        # Stage 2: Fine coordinate refinement around best pose
        for step_rot, step_s, step_t in [(0.28, 0.12, 0.04), (0.10, 0.05, 0.02)]:
            for _ in range(2):
                for rx in [best["rx"] - step_rot, best["rx"], best["rx"] + step_rot]:
                    for ry in [best["ry"] - step_rot, best["ry"], best["ry"] + step_rot]:
                        for rz in [best["rz"] - step_rot, best["rz"], best["rz"] + step_rot]:
                            sc = eval_pose(rx, ry, rz, best["scale"], best["tube"])
                            if sc > best["iou"]:
                                best.update({"iou": sc, "rx": rx, "ry": ry, "rz": rz})
                for s in [max(0.4, best["scale"] - step_s), best["scale"] + step_s]:
                    sc = eval_pose(best["rx"], best["ry"], best["rz"], s, best["tube"])
                    if sc > best["iou"]:
                        best.update({"iou": sc, "scale": s})
                if args.geom in ("torusKnot", "torus"):
                    for tube in [max(0.08, best["tube"] - step_t), min(0.6, best["tube"] + step_t)]:
                        sc = eval_pose(best["rx"], best["ry"], best["rz"], best["scale"], tube)
                        if sc > best["iou"]:
                            best.update({"iou": sc, "tube": tube})

        # Render final verification mask
        best_url = page.evaluate(
            f"window.renderPose('{args.geom}', {best['tube']:.4f}, {args.p}, {args.q}, "
            f"{best['rx']:.4f}, {best['ry']:.4f}, {best['rz']:.4f}, {best['scale']:.4f})"
        )
        fit_mask = data_url_to_mask(best_url, (sw, sh))
        browser.close()

    harness_path.unlink(missing_ok=True)

    # Build 3-column verification PNG: REF | FIT MASK | 50% ONION (Pink=Ref only, Cyan=Fit only)
    ref_vis = np.zeros((sh, sw, 3), dtype=np.uint8)
    ref_vis[ref_mask] = (230, 255, 190)
    fit_vis = np.zeros((sh, sw, 3), dtype=np.uint8)
    fit_vis[fit_mask] = (120, 255, 220)
    onion = np.zeros((sh, sw, 3), dtype=np.uint8)
    onion[ref_mask & fit_mask] = (220, 220, 220)
    onion[ref_mask & ~fit_mask] = (255, 60, 150)
    onion[~ref_mask & fit_mask] = (40, 235, 220)

    sheet = Image.new("RGB", (sw * 3 + 12, sh + 22), (18, 18, 22))
    draw = ImageDraw.Draw(sheet)
    sheet.paste(Image.fromarray(ref_vis), (0, 22))
    sheet.paste(Image.fromarray(fit_vis), (sw + 6, 22))
    sheet.paste(Image.fromarray(onion), (sw * 2 + 12, 22))
    draw.text((4, 5), "REF MASK", fill=(198, 249, 125))
    draw.text((sw + 10, 5), "3D FIT", fill=(0, 255, 210))
    draw.text((sw * 2 + 16, 5), f"ONION IoU:{best['iou']:.3f}", fill=(255, 160, 255))
    sheet_path = out_dir / "fit_3d_verify.png"
    sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).save(sheet_path)

    result = {
        "geom": args.geom,
        "p": args.p,
        "q": args.q,
        "roi": args.roi,
        "iou": round(best["iou"], 4),
        "rotX": round(best["rx"], 4),
        "rotY": round(best["ry"], 4),
        "rotZ": round(best["rz"], 4),
        "scale": round(best["scale"], 4),
        "tube": round(best["tube"], 4),
        "threeSnippet": (
            f"new THREE.TorusKnotGeometry(1.0, {best['tube']:.3f}, 240, 44, {args.p}, {args.q}); "
            f"// rotation.set({best['rx']:.3f}, {best['ry']:.3f}, {best['rz']:.3f}); scale.setScalar({best['scale']:.3f});"
        ),
    }
    res_path = out_dir / "fit_3d_result.json"
    res_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"[fit_3d_pose] DONE IoU={result['iou']:.4f} | rot=({result['rotX']}, {result['rotY']}, {result['rotZ']}) scale={result['scale']} tube={result['tube']}")
    print(f"[fit_3d_pose] Saved: {res_path} & {sheet_path}")


if __name__ == "__main__":
    main()
