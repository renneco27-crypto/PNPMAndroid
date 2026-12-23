# Segment Anything Python Recipes

Complete, production-tested Python recipes for common segmentation tasks with SAM and MobileSAM.

---

## 1. Environment Installation

```bash
# Standard Meta SAM:
pip install git+https://github.com/facebookresearch/segment-anything.git opencv-python matplotlib pillow

# Or MobileSAM (Recommended for CPU & low-spec systems):
pip install git+https://github.com/ChaoningZhang/MobileSAM.git opencv-python matplotlib pillow
```

---

## 2. Recipe A: Cutout / Transparent PNG from Bounding Box Prompt

Given an input image and a bounding box `[x_min, y_min, x_max, y_max]`, extracts the object and saves a transparent PNG.

```python
import cv2
import numpy as np
from PIL import Image
import torch
from segment_anything import sam_model_registry, SamPredictor

def extract_cutout_box(image_path, box, checkpoint_path, model_type="vit_b", output_png="cutout.png", device="cpu"):
    # Load model
    sam = sam_model_registry[model_type](checkpoint=checkpoint_path)
    sam.to(device=device)
    predictor = SamPredictor(sam)

    # Load and set image
    image = cv2.imread(image_path)
    image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    predictor.set_image(image_rgb)

    # Predict mask from bounding box: [x_min, y_min, x_max, y_max]
    input_box = np.array(box)
    with torch.inference_mode():
        masks, scores, _ = predictor.predict(
            point_coords=None,
            point_labels=None,
            box=input_box[None, :],
            multimask_output=False
        )

    best_mask = masks[0] # Boolean 2D array (H, W)

    # Create RGBA image with transparent background
    rgba = cv2.cvtColor(image, cv2.COLOR_BGR2BGRA)
    rgba[:, :, 3] = (best_mask * 255).astype(np.uint8)

    # Crop to subject bounding box
    y_indices, x_indices = np.where(best_mask)
    if len(y_indices) > 0 and len(x_indices) > 0:
        ymin, ymax = y_indices.min(), y_indices.max()
        xmin, xmax = x_indices.min(), x_indices.max()
        rgba_cropped = rgba[ymin:ymax+1, xmin:xmax+1]
        cv2.imwrite(output_png, rgba_cropped)
    else:
        cv2.imwrite(output_png, rgba)

    print(f"Saved transparent cutout to {output_png} (Confidence: {scores[0]:.2f})")
```

---

## 3. Recipe B: Point Prompt (Click to Segment)

```python
def segment_point(image_path, point_coords, point_labels, checkpoint_path, model_type="vit_b", device="cpu"):
    """
    point_coords: [[x1, y1], [x2, y2]]
    point_labels: [1, 0] (1 = positive foreground point, 0 = negative background exclusion)
    """
    sam = sam_model_registry[model_type](checkpoint=checkpoint_path)
    sam.to(device=device)
    predictor = SamPredictor(sam)

    image = cv2.imread(image_path)
    image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    predictor.set_image(image_rgb)

    input_points = np.array(point_coords)
    input_labels = np.array(point_labels)

    with torch.inference_mode():
        masks, scores, logits = predictor.predict(
            point_coords=input_points,
            point_labels=input_labels,
            multimask_output=True # Returns 3 candidate masks
        )

    best_idx = np.argmax(scores)
    return masks[best_idx], scores[best_idx]
```

---

## 4. Recipe C: MobileSAM Drop-in (Fast CPU)

```python
from mobile_sam import sam_model_registry, SamPredictor

def run_mobile_sam(image_path, box, checkpoint="mobile_sam.pt"):
    # MobileSAM uses 'vit_t' model type
    mobile_sam = sam_model_registry["vit_t"](checkpoint=checkpoint)
    mobile_sam.to(device="cpu")
    mobile_sam.eval()

    predictor = SamPredictor(mobile_sam)
    image = cv2.imread(image_path)
    image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    predictor.set_image(image_rgb)

    input_box = np.array(box)
    with torch.inference_mode():
        masks, scores, _ = predictor.predict(box=input_box[None, :], multimask_output=False)

    return masks[0], scores[0]
```
