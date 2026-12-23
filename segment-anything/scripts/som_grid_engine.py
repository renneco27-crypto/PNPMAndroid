#!/usr/bin/env python3
"""
Set-of-Mark (SoM) Visual Grounding & Position Grid Engine for Antigravity.
Segments UI elements using MobileSAM, assigns numbered tags, and exports a coordinate ledger.
"""
import os
import sys
import time
import json
import cv2
import numpy as np
import torch
from PIL import Image, ImageGrab
from mobile_sam import sam_model_registry, SamAutomaticMaskGenerator

WEIGHTS_PATH = r"C:\Users\yuze2\.gemini\config\skills\segment-anything\weights\mobile_sam.pt"

def capture_screen(region=None):
    """Captures the active screen or a specific region [x, y, w, h]."""
    img = ImageGrab.grab(bbox=region)
    temp_path = "current_screen_capture.png"
    img.save(temp_path)
    return temp_path

def build_som_grid(image_path, output_dir=None, min_area=400, max_area_ratio=0.75):
    """
    Parses screenshot with MobileSAM, filters UI bounding boxes,
    overlays Set-of-Mark (SoM) numeric tags, and builds a JSON spatial ledger.
    """
    start_time = time.time()
    
    # Load model on CPU
    sam = sam_model_registry["vit_t"](checkpoint=WEIGHTS_PATH)
    sam.to("cpu").eval()

    # Fast UI-oriented grid generator
    mask_generator = SamAutomaticMaskGenerator(
        model=sam,
        points_per_side=12,
        points_per_batch=32,
        pred_iou_thresh=0.82,
        stability_score_thresh=0.88,
        crop_n_layers=0,
        min_mask_region_area=min_area
    )

    img_bgr = cv2.imread(image_path)
    h, w = img_bgr.shape[:2]
    total_screen_area = h * w

    # Run SAM mask generation
    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    with torch.inference_mode():
        masks = mask_generator.generate(img_rgb)

    # Filter out full-screen backgrounds and tiny noise
    valid_elements = []
    for m in masks:
        area = m["area"]
        # Skip if element is more than 75% of whole screen (it's background/body)
        if area > total_screen_area * max_area_ratio:
            continue
        # Skip if too small to be interactive
        if area < min_area:
            continue
        valid_elements.append(m)

    # Sort top-to-bottom, left-to-right (reading order)
    valid_elements = sorted(
        valid_elements,
        key=lambda x: (x["bbox"][1] // 50, x["bbox"][0])
    )

    # Create Set-of-Mark (SoM) annotated image
    som_img = img_bgr.copy()
    ledger = []

    # Palette of distinct tag background colors
    TAG_COLORS = [
        (0, 0, 220),     # Red
        (220, 100, 0),   # Blue
        (0, 160, 0),     # Green
        (180, 0, 180),   # Purple
        (0, 140, 220)    # Orange
    ]

    for idx, elem in enumerate(valid_elements, start=1):
        x, y, bw, bh = [int(v) for v in elem["bbox"]]
        cx = x + bw // 2
        cy = y + bh // 2
        
        # Bounding box coordinates
        x2, y2 = x + bw, y + bh

        # 1. Draw subtle bounding box outline around UI element
        box_color = TAG_COLORS[(idx - 1) % len(TAG_COLORS)]
        cv2.rectangle(som_img, (x, y), (x2, y2), box_color, 2)

        # 2. Draw prominent numbered Set-of-Mark (SoM) pill tag at top-left
        tag_text = str(idx)
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.55
        font_thickness = 2
        (tw, th), baseline = cv2.getTextSize(tag_text, font, font_scale, font_thickness)

        tag_x1 = max(0, x)
        tag_y1 = max(0, y - th - 8)
        tag_x2 = tag_x1 + tw + 10
        tag_y2 = tag_y1 + th + 8

        # Draw filled tag badge
        cv2.rectangle(som_img, (tag_x1, tag_y1), (tag_x2, tag_y2), box_color, -1)
        # White text inside badge
        cv2.putText(
            som_img, tag_text, (tag_x1 + 5, tag_y2 - 5),
            font, font_scale, (255, 255, 255), font_thickness, cv2.LINE_AA
        )

        # 3. Record in Spatial Ledger
        ledger.append({
            "tag_id": idx,
            "center": [cx, cy],
            "bbox": [x, y, x2, y2],
            "width": bw,
            "height": bh,
            "area": elem["area"],
            "norm_center": [round(cx / w, 4), round(cy / h, 4)]
        })

    # Save output
    out_dir = output_dir if output_dir else os.path.dirname(image_path) or os.getcwd()
    base_name = os.path.splitext(os.path.basename(image_path))[0]
    som_path = os.path.join(out_dir, f"{base_name}_som_grid.png")
    ledger_path = os.path.join(out_dir, f"{base_name}_ledger.json")

    cv2.imwrite(som_path, som_img)
    with open(ledger_path, "w", encoding="utf-8") as f:
        json.dump(ledger, f, indent=2)

    elapsed = round(time.time() - start_time, 2)
    return {
        "success": True,
        "elements_count": len(ledger),
        "som_image": os.path.abspath(som_path),
        "ledger_json": os.path.abspath(ledger_path),
        "elapsed_seconds": elapsed
    }

if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else capture_screen()
    res = build_som_grid(target)
    print(json.dumps(res, indent=2))
