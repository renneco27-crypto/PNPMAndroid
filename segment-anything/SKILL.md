---
name: segment-anything
description: "Segment Anything Model (SAM) skill for zero-shot image segmentation, mask generation, background removal, object cutout, spatial landmark mapping (Top, Bottom, Left, Right, Center), and blank/negative space detection. Includes hardware-aware auto-selection between Meta SAM (ViT-B/L/H) and lightweight edge variants (MobileSAM / SAM 2) with CPU memory optimizations."
version: 1.2.0
---

# Segment Anything Model (SAM) Skill

This skill provides complete workflows, scripts, and safety rules for running Meta's Segment Anything Model (SAM), MobileSAM, and SAM 2 for image segmentation, cutout generation, whole-image parsing, **spatial landmark mapping (Top, Bottom, Left, Right, Center coordinates)**, and **automated blank/negative space detection**.

---

## When to Use This Skill

Activate this skill when:
- Segmenting objects or subjects from photos, screenshots, or design assets.
- Generating transparent cutouts (PNG) by extracting foreground objects from backgrounds.
- Performing prompt-guided segmentation using bounding boxes `[x1, y1, x2, y2]` or click coordinates `(x, y)`.
- Generating **Spatial Landmark Maps** with translucent painted color fills and exact boundary touchpoints (⬆️ Top, ⬇️ Bottom, ⬅️ Left, ➡️ Right, 🎯 Center).
- Detecting **Blank / Empty Spaces (Negative Voids)** across any image to know where whitespace or unoccupied regions exist.
- Automating whole-image mask generation (`SamAutomaticMaskGenerator`) to map 100% of the image geometry into a structured JSON ledger.
- Turning screenshots into spatial action maps for GUI agents and visual grounding.

---

## Core Tools & Scripts in This Skill

| Script | Purpose | Typical Run Command |
|---|---|---|
| [`spatial_map_engine.py`](scripts/spatial_map_engine.py) | Generates painted color maps with Top, Bottom, Sides & Center pins for **both objects and blank spaces** | `sam photo.jpg --spatial` |
| [`run_sam.py`](scripts/run_sam.py) | Main cutout and segmentation CLI (transparent PNG, mask) | `sam image.png` or `sam clip` |
| [`som_grid_engine.py`](scripts/som_grid_engine.py) | Set-of-Mark numbered badge tagger for GUI automation | `python som_grid_engine.py image.png` |
| [`sam_helper.py`](scripts/sam_helper.py) | Hardware checker and model weights downloader | `python sam_helper.py --check-hw` |

---

## 1. Spatial Landmark & Blank Space Mapping

Instead of coarse bounding boxes or unmapped voids, SAM maps **100% of the canvas** into:
1. **Foreground Objects**: Discrete entities with Top, Bottom, Left, Right, Center pins.
2. **Blank / Empty Spaces**: Background voids, negative space, and empty layout slots with exact directional bounds.

```
                     (top_pt)  <--- Highest pixel coordinate (min Y)
                        ▲
                        │
      (left_pt) ◄────── ┼ ──────► (right_pt)  <--- Lateral boundaries (min X, max X)
                        │
                        ▼
                    (bottom_pt)  <--- Lowest baseline coordinate (max Y)
```

### Running the Spatial Map Engine:
```bash
sam "photo.jpg" --spatial
```
Or from terminal:
```bash
python "C:\Users\yuze2\.gemini\config\skills\segment-anything\scripts\spatial_map_engine.py" "photo.jpg"
```

### Outputs Generated:
1. `<image>_spatial_map.png`: Multi-colored translucent painted map displaying:
   * **Objects** (bold vibrant fills + white contour outlines).
   * **Blank Spaces** (soft pastel fills + dashed boundaries + `[EMPTY]` HUD cards).
   * 🟡 **TOP (Yellow Pin)**: Highest point
   * 🟠 **BOT (Orange Pin)**: Lowest baseline point
   * 🔵 **L (Blue Pin)**: Leftmost boundary
   * 🟢 **R (Green Pin)**: Rightmost boundary
   * ⚪ **CTR (White Pin)**: Centroid center of mass
2. `<image>_spatial_ledger.json`: Structured JSON ledger detailing all foreground entities and negative blank spaces.

---

## 2. Bounding-Box Cutout Extraction (Transparent PNG)

```bash
sam "input.png"
```
Or via Python:
```python
import cv2, torch, numpy as np
from mobile_sam import sam_model_registry, SamPredictor

sam = sam_model_registry["vit_t"](checkpoint="weights/mobile_sam.pt")
sam.to("cpu").eval()
predictor = SamPredictor(sam)

img_bgr = cv2.imread("input.png")
predictor.set_image(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB))

with torch.inference_mode():
    masks, scores, _ = predictor.predict(box=np.array([50, 50, 400, 400])[None, :], multimask_output=False)

rgba = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2BGRA)
rgba[:, :, 3] = (masks[0] * 255).astype(np.uint8)
cv2.imwrite("cutout.png", rgba)
```

---

## Detailed References

- [spatial-landmarks-and-vision-grounding.md](references/spatial-landmarks-and-vision-grounding.md): Extremal contour point math, blank space inversion algorithm, and JSON schema.
- [model-checkpoints.md](references/model-checkpoints.md): Weights URLs, parameter counts, and RAM/VRAM specs.
- [low-spec-optimization.md](references/low-spec-optimization.md): CPU optimizations, `torch.inference_mode()`, memory cleanup, and input downscaling.
- [python-recipes.md](references/python-recipes.md): End-to-end Python recipes for transparent cutouts, point prompts, and SVG contours.
