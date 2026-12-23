#!/usr/bin/env python3
"""
Color Scriber for Segment Anything & Spatial Layout Verification.
Inspects images/screenshots to accurately report dominant colors, blank negative space colors,
background luminance, and layout contrast (LIGHT_BG vs DARK_BG).
"""
import sys
import os
import json
import cv2
import numpy as np

def scribe_image_colors(image_path):
    if not os.path.exists(image_path):
        print(f"Error: Image not found: {image_path}")
        return None

    img = cv2.imread(image_path)
    if img is None:
        print(f"Error: Failed to read image: {image_path}")
        return None

    h, w = img.shape[:2]
    
    # Global background stats
    mean_bgr = np.mean(img, axis=(0, 1))
    median_bgr = np.median(img, axis=(0, 1))
    
    r_mean, g_mean, b_mean = int(mean_bgr[2]), int(mean_bgr[1]), int(mean_bgr[0])
    r_med, g_med, b_med = int(median_bgr[2]), int(median_bgr[1]), int(median_bgr[0])
    
    global_hex = f"#{r_mean:02X}{g_mean:02X}{b_mean:02X}"
    median_hex = f"#{r_med:02X}{g_med:02X}{b_med:02X}"
    
    lum = round(float(0.299 * r_mean + 0.587 * g_mean + 0.114 * b_mean), 1)
    tone = "LIGHT_BG" if lum >= 128 else "DARK_BG"
    
    # Sample corner regions (often true canvas background)
    corners = {
        "top_left": img[0:min(40, h), 0:min(40, w)],
        "top_right": img[0:min(40, h), max(0, w-40):w],
        "bottom_left": img[max(0, h-40):h, 0:min(40, w)],
        "bottom_right": img[max(0, h-40):h, max(0, w-40):w],
        "center_void": img[int(h*0.35):int(h*0.65), int(w*0.35):int(w*0.65)]
    }
    
    corner_scribes = {}
    for name, patch in corners.items():
        if patch.size == 0:
            continue
        c_mean = np.mean(patch, axis=(0, 1))
        cr, cg, cb = int(c_mean[2]), int(c_mean[1]), int(c_mean[0])
        c_lum = round(float(0.299 * cr + 0.587 * cg + 0.114 * cb), 1)
        corner_scribes[name] = {
            "hex": f"#{cr:02X}{cg:02X}{cb:02X}",
            "rgb": [cr, cg, cb],
            "luminance": c_lum,
            "tone": "LIGHT_BG" if c_lum >= 128 else "DARK_BG"
        }

    # Detect blank negative spaces via color variance / morphological opening
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 30, 120)
    # Dilate edges to find content clusters
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15))
    dilated = cv2.dilate(edges, kernel)
    blank_mask = (dilated == 0)
    
    blank_info = None
    if np.any(blank_mask):
        blank_pixels = img[blank_mask]
        b_mean = np.mean(blank_pixels, axis=0)
        br, bg, bb = int(b_mean[2]), int(b_mean[1]), int(b_mean[0])
        b_lum = round(float(0.299 * br + 0.587 * bg + 0.114 * bb), 1)
        blank_info = {
            "negative_space_ratio": round(float(np.sum(blank_mask)) / (h * w), 3),
            "hex": f"#{br:02X}{bg:02X}{bb:02X}",
            "rgb": [br, bg, bb],
            "luminance": b_lum,
            "tone": "LIGHT_BG" if b_lum >= 128 else "DARK_BG"
        }

    result = {
        "image_path": image_path,
        "resolution": f"{w}x{h}",
        "global_average": {
            "hex": global_hex,
            "median_hex": median_hex,
            "rgb": [r_mean, g_mean, b_mean],
            "luminance": lum,
            "tone": tone
        },
        "negative_space_scribe": blank_info,
        "sample_zones": corner_scribes
    }
    
    def default_serializer(o):
        if isinstance(o, (np.integer, np.int64, np.int32, np.int16, np.int8)):
            return int(o)
        elif isinstance(o, (np.floating, np.float64, np.float32, np.float16)):
            return float(o)
        elif isinstance(o, np.ndarray):
            return o.tolist()
        return str(o)

    print(json.dumps(result, indent=2, default=default_serializer))
    return result

if __name__ == "__main__":
    if len(sys.argv) > 1:
        scribe_image_colors(sys.argv[1])
    else:
        print("Usage: python color_scriber.py <image_path>")
