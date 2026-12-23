#!/usr/bin/env python3
"""
Segment Anything (SAM) Runner for /sam command.
Supports local image paths, clipboard images, and bounding box / point prompts.
Optimized for low-spec CPU inference using MobileSAM.
"""
import os
import sys
import time
import json
import argparse
import warnings

# Suppress warnings
warnings.filterwarnings("ignore")
os.environ["PYTHONWARNINGS"] = "ignore"

import cv2
import numpy as np
from PIL import Image, ImageGrab

def get_weights_path():
    # Primary location in Antigravity global skill directory
    global_path = r"C:\Users\yuze2\.gemini\config\skills\segment-anything\weights\mobile_sam.pt"
    if os.path.exists(global_path):
        return global_path
    
    # Fallback to local directory
    local_path = os.path.join(os.path.dirname(__file__), "..", "weights", "mobile_sam.pt")
    if os.path.exists(local_path):
        return local_path
        
    raise FileNotFoundError(f"MobileSAM weights not found at: {global_path}")

def load_image(input_arg):
    """Loads image from file path or clipboard."""
    if not input_arg or input_arg.lower() in ("clip", "clipboard", "--clipboard"):
        img = ImageGrab.grabclipboard()
        if img is None:
            raise ValueError("No image found in system clipboard! Please copy an image first or provide a file path.")
        
        # Save temporary clipboard image
        out_dir = os.getcwd()
        temp_path = os.path.join(out_dir, "clipboard_input.png")
        img.save(temp_path, "PNG")
        print(f"Captured image from clipboard -> {temp_path}")
        return temp_path, img

    # Otherwise treat as path
    path = input_arg.strip('"\'')
    if not os.path.exists(path):
        raise FileNotFoundError(f"Image file does not exist: {path}")

    pil_img = Image.open(path)
    return path, pil_img

def process_sam(image_path, box=None, points=None, labels=None, output_dir=None):
    start_time = time.time()
    weights = get_weights_path()

    # Load MobileSAM lazily
    import torch
    from mobile_sam import sam_model_registry, SamPredictor

    torch.set_grad_enabled(False)
    torch.set_num_threads(2)

    model = sam_model_registry["vit_t"](checkpoint=weights)
    model.to("cpu").eval()
    predictor = SamPredictor(model)

    # Read image
    img_bgr = cv2.imread(image_path)
    if img_bgr is None:
        raise ValueError(f"OpenCV failed to read image: {image_path}")
    
    orig_h, orig_w = img_bgr.shape[:2]
    
    # Optimization: If image is massive (>1600px), downscale for CPU safety
    max_side = 1400
    scale = 1.0
    if max(orig_h, orig_w) > max_side:
        scale = max_side / max(orig_h, orig_w)
        resized_w = int(orig_w * scale)
        resized_h = int(orig_h * scale)
        img_work = cv2.resize(img_bgr, (resized_w, resized_h), interpolation=cv2.INTER_AREA)
    else:
        img_work = img_bgr

    img_rgb = cv2.cvtColor(img_work, cv2.COLOR_BGR2RGB)
    predictor.set_image(img_rgb)
    cur_h, cur_w = img_rgb.shape[:2]

    # Prepare prompts
    input_box = None
    input_points = None
    input_labels = None

    if box:
        # Scale box if needed
        b = [float(x) * scale for x in box]
        input_box = np.array(b)[None, :]
    elif points:
        pts = [[float(p[0]) * scale, float(p[1]) * scale] for p in points]
        input_points = np.array(pts)
        input_labels = np.array(labels if labels else [1] * len(pts))
    else:
        # AUTO-SUBJECT HEURISTIC:
        # If no prompt is specified, place a high-confidence box around 90% of the center frame,
        # plus center positive point and 4 negative corner points to isolate the foreground!
        input_box = np.array([int(0.04 * cur_w), int(0.04 * cur_h), int(0.96 * cur_w), int(0.96 * cur_h)])[None, :]
        input_points = np.array([
            [cur_w // 2, cur_h // 2],          # Center point (foreground)
            [12, 12],                           # Top-left corner (background)
            [cur_w - 12, 12],                   # Top-right corner (background)
            [12, cur_h - 12],                   # Bottom-left corner (background)
            [cur_w - 12, cur_h - 12]            # Bottom-right corner (background)
        ])
        input_labels = np.array([1, 0, 0, 0, 0])

    with torch.inference_mode():
        masks, scores, _ = predictor.predict(
            point_coords=input_points,
            point_labels=input_labels,
            box=input_box,
            multimask_output=True if (points and not box) else False
        )

    # Pick the best scoring mask
    if len(masks.shape) == 3 and masks.shape[0] > 1:
        best_idx = int(np.argmax(scores))
        best_mask = masks[best_idx]
        best_score = float(scores[best_idx])
    else:
        best_mask = masks[0] if len(masks.shape) == 3 else masks
        best_score = float(scores[0]) if len(scores) > 0 else 1.0

    # Scale mask back to original image size if we resized
    if scale != 1.0:
        mask_full = cv2.resize((best_mask * 255).astype(np.uint8), (orig_w, orig_h), interpolation=cv2.INTER_NEAREST) > 128
    else:
        mask_full = best_mask

    # Generate transparent cutout (RGBA)
    rgba = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2BGRA)
    rgba[:, :, 3] = (mask_full * 255).astype(np.uint8)

    # Save outputs
    base_dir = output_dir if output_dir else os.path.dirname(image_path) or os.getcwd()
    stem = os.path.splitext(os.path.basename(image_path))[0]
    
    cutout_path = os.path.join(base_dir, f"{stem}_cutout.png")
    mask_path = os.path.join(base_dir, f"{stem}_mask.png")

    cv2.imwrite(cutout_path, rgba)
    cv2.imwrite(mask_path, (mask_full * 255).astype(np.uint8))

    elapsed = time.time() - start_time
    result = {
        "success": True,
        "input": os.path.abspath(image_path),
        "cutout": os.path.abspath(cutout_path),
        "mask": os.path.abspath(mask_path),
        "dimensions": f"{orig_w}x{orig_h}",
        "confidence": round(best_score, 4),
        "elapsed_seconds": round(elapsed, 2)
    }
    return result

def main():
    parser = argparse.ArgumentParser(description="/sam CLI Runner")
    parser.add_argument("image", nargs="?", default=None, help="Path to image file or 'clip' for clipboard")
    parser.add_argument("--box", type=str, help="Bounding box prompt: x1,y1,x2,y2")
    parser.add_argument("--points", type=str, help="Point prompts: x1,y1;x2,y2")
    parser.add_argument("--labels", type=str, help="Point labels: 1,0 (1=fg, 0=bg)")
    parser.add_argument("--output-dir", type=str, default=None, help="Custom output directory")
    parser.add_argument("--json", action="store_true", help="Output result as JSON")
    args = parser.parse_args()

    try:
        image_path, _ = load_image(args.image)

        box = [int(v.strip()) for v in args.box.split(",")] if args.box else None
        points = [[int(coord) for coord in p.split(",")] for p in args.points.split(";")] if args.points else None
        labels = [int(l.strip()) for l in args.labels.split(",")] if args.labels else None

        res = process_sam(image_path, box=box, points=points, labels=labels, output_dir=args.output_dir)

        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print("\n" + "=" * 50)
            print("  SAM Segmentation Complete!")
            print("=" * 50)
            print(f"  Input:      {res['input']}")
            print(f"  Cutout:     {res['cutout']}")
            print(f"  Mask:       {res['mask']}")
            print(f"  Dimensions: {res['dimensions']}")
            print(f"  Confidence: {res['confidence'] * 100:.1f}%")
            print(f"  Time:       {res['elapsed_seconds']}s")
            print("=" * 50)
    except Exception as e:
        if args.json:
            print(json.dumps({"success": False, "error": str(e)}))
        else:
            print(f"\n[ERROR] /sam failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
