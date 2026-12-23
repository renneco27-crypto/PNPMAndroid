#!/usr/bin/env python3
"""
Spatial Landmark & Painted Map Engine for Segment Anything (SAM).
Combines organic painted color masks with exact directional geometric landmarks
(Top, Bottom, Left, Right, Center) for BOTH foreground objects AND blank/empty spaces.
"""
import os
import sys
import time
import json
import argparse
import warnings

warnings.filterwarnings("ignore")
os.environ["PYTHONWARNINGS"] = "ignore"

import cv2
import numpy as np
import torch
from PIL import Image, ImageGrab
from mobile_sam import sam_model_registry, SamAutomaticMaskGenerator, SamPredictor

WEIGHTS_PATH = r"C:\Users\yuze2\.gemini\config\skills\segment-anything\weights\mobile_sam.pt"

PALETTE = [
    (0, 230, 255),   # Neon Cyan
    (255, 60, 180),  # Hot Pink / Magenta
    (50, 255, 120),  # Neon Emerald
    (0, 160, 255),   # Bright Orange
    (180, 50, 255),  # Violet
    (255, 215, 0),   # Gold
    (0, 255, 255),   # Yellow
    (255, 105, 65),  # Coral
    (128, 255, 0),   # Lime
    (230, 190, 255), # Lavender
]

BLANK_COLORS = [
    (180, 180, 255), # Soft Lavender
    (255, 240, 160), # Soft Sky Blue
    (200, 255, 200), # Soft Mint
    (240, 220, 200)  # Light Pearl
]

def load_image(input_arg):
    if not input_arg or input_arg.lower() in ("clip", "clipboard"):
        img = ImageGrab.grabclipboard()
        if img is None:
            raise ValueError("No image found in clipboard!")
        temp_path = "clipboard_capture.png"
        img.save(temp_path)
        return temp_path
    path = input_arg.strip('"\'')
    if not os.path.exists(path):
        raise FileNotFoundError(f"Image not found: {path}")
    return path

def scribe_region_color(img_bgr, mask_bool):
    """
    Color Scriber: Extracts dominant, mean, and median color, HEX representation,
    and luminance classification (LIGHT_BG vs DARK_BG) of a segmented region.
    """
    if not np.any(mask_bool):
        return {
            "hex": "#000000",
            "rgb": [0, 0, 0],
            "luminance": 0.0,
            "tone": "DARK_BG"
        }
    pixels = img_bgr[mask_bool]
    mean_bgr = np.mean(pixels, axis=0)
    median_bgr = np.median(pixels, axis=0)
    
    r, g, b = int(round(mean_bgr[2])), int(round(mean_bgr[1])), int(round(mean_bgr[0]))
    hex_code = f"#{r:02X}{g:02X}{b:02X}"
    
    lum = round(0.299 * r + 0.587 * g + 0.114 * b, 1)
    tone = "LIGHT_BG" if lum >= 128 else "DARK_BG"
    
    return {
        "hex": hex_code,
        "rgb": [r, g, b],
        "median_rgb": [int(round(median_bgr[2])), int(round(median_bgr[1])), int(round(median_bgr[0]))],
        "luminance": lum,
        "tone": tone
    }

def extract_landmarks(contour):
    """Calculates Top, Bottom, Left, Right, and Center coordinates from a contour."""
    top_pt = tuple(contour[contour[:, :, 1].argmin()][0])
    bot_pt = tuple(contour[contour[:, :, 1].argmax()][0])
    left_pt = tuple(contour[contour[:, :, 0].argmin()][0])
    right_pt = tuple(contour[contour[:, :, 0].argmax()][0])

    M = cv2.moments(contour)
    if M["m00"] > 0:
        cx = int(M["m10"] / M["m00"])
        cy = int(M["m01"] / M["m00"])
    else:
        cx = int((left_pt[0] + right_pt[0]) / 2)
        cy = int((top_pt[1] + bot_pt[1]) / 2)

    return {
        "top": [int(top_pt[0]), int(top_pt[1])],
        "bottom": [int(bot_pt[0]), int(bot_pt[1])],
        "left": [int(left_pt[0]), int(left_pt[1])],
        "right": [int(right_pt[0]), int(right_pt[1])],
        "center": [cx, cy],
        "width": int(right_pt[0] - left_pt[0]),
        "height": int(bot_pt[1] - top_pt[1])
    }

def draw_hud_pins(canvas, landmarks, color, label_text=None, is_blank=False, color_info=None):
    """Draws HUD crosshair pinpoints and callout badge."""
    h, w = canvas.shape[:2]
    top_pt = tuple(landmarks["top"])
    bot_pt = tuple(landmarks["bottom"])
    left_pt = tuple(landmarks["left"])
    right_pt = tuple(landmarks["right"])
    center_pt = tuple(landmarks["center"])

    pts = [
        (top_pt, (0, 255, 255)),     # Yellow: TOP
        (bot_pt, (0, 180, 255)),     # Orange: BOT
        (left_pt, (255, 100, 100)),  # Light Blue: L
        (right_pt, (100, 255, 100)), # Light Green: R
        (center_pt, (255, 255, 255)) # White: CTR
    ]

    for pt, c in pts:
        px, py = int(pt[0]), int(pt[1])
        cv2.circle(canvas, (px, py), 4, (0, 0, 0), -1)
        cv2.circle(canvas, (px, py), 3, c, -1)
        cv2.line(canvas, (px - 5, py), (px + 5, py), c, 1)
        cv2.line(canvas, (px, py - 5), (px, py + 5), c, 1)

    if label_text:
        cx, cy = center_pt
        card_w, card_h = 260, 44
        card_x = max(10, min(w - card_w - 10, cx - card_w // 2))
        card_y = max(35, min(h - card_h - 10, cy - 20))

        cv2.rectangle(canvas, (card_x, card_y), (card_x + card_w, card_y + card_h), (20, 20, 25), -1)
        cv2.rectangle(canvas, (card_x, card_y), (card_x + card_w, card_y + card_h), color, 2 if not is_blank else 1)

        prefix = "[EMPTY]" if is_blank else "[OBJECT]"
        tag = f" | {color_info['hex']} {color_info['tone']}" if color_info else ""
        cv2.putText(canvas, f"{prefix} {label_text}{tag}", (card_x + 8, card_y + 16),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.38, (255, 255, 255), 1, cv2.LINE_AA)
        sub = f"T:{top_pt[1]} B:{bot_pt[1]} L:{left_pt[0]} R:{right_pt[0]}"
        cv2.putText(canvas, sub, (card_x + 8, card_y + 34),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.35, color, 1, cv2.LINE_AA)

def process_spatial_map(image_path, output_dir=None, min_area=400, max_area_ratio=0.75, detect_blanks=True):
    start_time = time.time()

    sam = sam_model_registry["vit_t"](checkpoint=WEIGHTS_PATH)
    sam.to("cpu").eval()

    generator = SamAutomaticMaskGenerator(
        model=sam,
        points_per_side=12,
        points_per_batch=32,
        pred_iou_thresh=0.84,
        stability_score_thresh=0.88,
        crop_n_layers=0,
        min_mask_region_area=min_area
    )

    img_bgr = cv2.imread(image_path)
    h, w = img_bgr.shape[:2]
    total_area = h * w

    scale = 1.0
    if max(h, w) > 900:
        scale = 900 / max(h, w)
        img_work = cv2.resize(img_bgr, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    else:
        img_work = img_bgr.copy()

    cur_h, cur_w = img_work.shape[:2]
    img_rgb = cv2.cvtColor(img_work, cv2.COLOR_BGR2RGB)
    with torch.inference_mode():
        masks_data = generator.generate(img_rgb)

    # Filter objects
    valid_masks = []
    fg_union = np.zeros((cur_h, cur_w), dtype=np.uint8)

    for m in masks_data:
        area = m["area"]
        if area > (cur_h * cur_w) * max_area_ratio:
            continue
        if area < (min_area * (scale ** 2)):
            continue
        valid_masks.append(m)
        fg_union = cv2.bitwise_or(fg_union, (m["segmentation"] * 255).astype(np.uint8))

    valid_masks = sorted(valid_masks, key=lambda x: x["area"], reverse=True)

    painted_canvas = img_work.copy()
    objects_ledger = []

    # 1. Paint and Map Foreground Objects
    for idx, m_info in enumerate(valid_masks):
        seg = m_info["segmentation"]
        color = PALETTE[idx % len(PALETTE)]

        color_layer = np.zeros_like(img_work, dtype=np.uint8)
        color_layer[seg] = color
        painted_canvas[seg] = cv2.addWeighted(img_work[seg], 0.50, color_layer[seg], 0.50, 0)

        mask_u8 = (seg * 255).astype(np.uint8)
        contours, _ = cv2.findContours(mask_u8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            continue
        c = max(contours, key=cv2.contourArea)
        cv2.drawContours(painted_canvas, [c], -1, (255, 255, 255), 1)

        lm = extract_landmarks(c)
        orig_lm = {
            k: [int(v[0] / scale), int(v[1] / scale)] if isinstance(v, list) else int(v / scale)
            for k, v in lm.items()
        }

        color_info = scribe_region_color(img_work, seg)

        objects_ledger.append({
            "entity_id": idx + 1,
            "category": "object",
            "top_point": orig_lm["top"],
            "bottom_point": orig_lm["bottom"],
            "left_point": orig_lm["left"],
            "right_point": orig_lm["right"],
            "center_point": orig_lm["center"],
            "width": orig_lm["width"],
            "height": orig_lm["height"],
            "area_px": int(m_info["area"] / (scale ** 2)),
            "iou_confidence": round(float(m_info["predicted_iou"]), 4),
            "color_scribed": color_info
        })

        draw_hud_pins(painted_canvas, lm, color, label_text=f"Obj {idx + 1}", color_info=color_info)

    # 2. Detect & Map Blank / Negative Spaces (Empty Regions)
    blank_ledger = []
    if detect_blanks:
        blank_mask = cv2.bitwise_not(fg_union)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
        blank_cleaned = cv2.morphologyEx(blank_mask, cv2.MORPH_OPEN, kernel)
        num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(blank_cleaned)

        b_idx = 1
        for i in range(1, num_labels):
            area = stats[i, cv2.CC_STAT_AREA]
            if area < (3000 * (scale ** 2)):
                continue

            region_mask = (labels == i).astype(np.uint8) * 255
            contours, _ = cv2.findContours(region_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if not contours:
                continue
            c = max(contours, key=cv2.contourArea)

            b_color = BLANK_COLORS[(b_idx - 1) % len(BLANK_COLORS)]
            c_layer = np.zeros_like(img_work)
            c_layer[labels == i] = b_color
            painted_canvas[labels == i] = cv2.addWeighted(img_work[labels == i], 0.62, c_layer[labels == i], 0.38, 0)
            cv2.drawContours(painted_canvas, [c], -1, b_color, 1, cv2.LINE_AA)

            lm = extract_landmarks(c)
            orig_lm = {
                k: [int(v[0] / scale), int(v[1] / scale)] if isinstance(v, list) else int(v / scale)
                for k, v in lm.items()
            }

            color_info = scribe_region_color(img_work, labels == i)
            cy = orig_lm["center"][1]
            desc = "Upper Background Void" if cy < h * 0.35 else ("Lower Ground Floor" if cy > h * 0.65 else "Negative Void Space")

            blank_ledger.append({
                "blank_id": b_idx,
                "category": "blank_space",
                "description": desc,
                "top_point": orig_lm["top"],
                "bottom_point": orig_lm["bottom"],
                "left_point": orig_lm["left"],
                "right_point": orig_lm["right"],
                "center_point": orig_lm["center"],
                "width": orig_lm["width"],
                "height": orig_lm["height"],
                "area_px": int(area / (scale ** 2)),
                "color_scribed": color_info
            })

            draw_hud_pins(painted_canvas, lm, b_color, label_text=f"Space {b_idx}", is_blank=True, color_info=color_info)
            b_idx += 1

    final_map = cv2.resize(painted_canvas, (w, h), interpolation=cv2.INTER_LINEAR)

    base_dir = output_dir if output_dir else os.path.dirname(image_path) or os.getcwd()
    stem = os.path.splitext(os.path.basename(image_path))[0]

    map_path = os.path.join(base_dir, f"{stem}_spatial_map.png")
    ledger_path = os.path.join(base_dir, f"{stem}_spatial_ledger.json")

    cv2.imwrite(map_path, final_map)
    global_bg_color = scribe_region_color(img_bgr, np.ones((h, w), dtype=bool))
    full_ledger = {
        "dimensions": f"{w}x{h}",
        "total_area_px": total_area,
        "canvas_background_scribe": global_bg_color,
        "foreground_objects": objects_ledger,
        "blank_spaces": blank_ledger
    }
    with open(ledger_path, "w", encoding="utf-8") as f:
        json.dump(full_ledger, f, indent=2)

    elapsed = round(time.time() - start_time, 2)
    return {
        "success": True,
        "objects_count": len(objects_ledger),
        "blank_spaces_count": len(blank_ledger),
        "map_png": os.path.abspath(map_path),
        "ledger_json": os.path.abspath(ledger_path),
        "elapsed_seconds": elapsed
    }

def main():
    parser = argparse.ArgumentParser(description="Spatial Landmark & Blank Space Engine")
    parser.add_argument("image", nargs="?", default=None, help="Image path or 'clip'")
    parser.add_argument("--output-dir", type=str, default=None, help="Output directory")
    parser.add_argument("--no-blanks", action="store_true", help="Disable blank space detection")
    parser.add_argument("--json", action="store_true", help="Print JSON output")
    args = parser.parse_args()

    try:
        img_path = load_image(args.image)
        res = process_spatial_map(img_path, output_dir=args.output_dir, detect_blanks=not args.no_blanks)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print("\n" + "=" * 50)
            print("  Spatial Landmark & Blank Space Map Complete!")
            print("=" * 50)
            print(f"  Foreground Objects: {res['objects_count']}")
            print(f"  Blank Spaces:       {res['blank_spaces_count']}")
            print(f"  Map Image:          {res['map_png']}")
            print(f"  JSON Ledger:        {res['ledger_json']}")
            print(f"  Time:               {res['elapsed_seconds']}s")
            print("=" * 50)
    except Exception as e:
        print(f"[ERROR] Failed to generate spatial map: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
