# Low-Spec & CPU Memory Optimization for SAM

Running Vision Transformer models like SAM on systems with $\le$ 8 GB RAM and no dedicated NVIDIA GPU requires specific configuration to prevent system freezes and Out-Of-Memory (OOM) errors.

---

## 1. The Core Bottleneck: The Image Encoder

SAM has two main stages:
1. **Heavy Image Encoder (Vision Transformer)**: Takes a $1024 \times 1024$ image and produces an image embedding tensor. This consumes **95% of the computation and RAM**.
2. **Lightweight Prompt & Mask Decoder**: Takes point coordinates, bounding boxes, or text queries and generates masks in $< 50\text{ms}$.

On low-spec machines, running the heavy encoder with `vit_h` crashes the system because the attention matrix and intermediate activations exceed available physical RAM.

---

## 2. Low-Spec Rules of Engagement

### Rule 1: Never load `vit_h` on machines with $< 16\text{GB}$ RAM
- Always default to **MobileSAM** or **ViT-B** (`sam_vit_b_01ec64.pth`).
- MobileSAM replaces the 636M-parameter encoder with a lightweight TinyViT (39MB), cutting RAM usage by $90\%$ and CPU run time by $95\%$.

### Rule 2: Limit Input Dimensions
SAM internally resizes images so the longest edge is $1024\text{px}$. If you pass an uncompressed 24-megapixel photo (e.g., $6000 \times 4000$), OpenCV and PyTorch will allocate gigabytes of raw float buffers during decompression:
```python
import cv2

def load_optimized_image(path, max_dim=1024):
    image = cv2.imread(path)
    if image is None:
        raise ValueError(f"Could not read image: {path}")
    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    h, w = image.shape[:2]
    if max(h, w) > max_dim:
        scale = max_dim / max(h, w)
        image = cv2.resize(image, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    return image
```

### Rule 3: Enforce `torch.inference_mode()` & Single-Thread Allocation
PyTorch by default attempts to spin up worker threads for all CPU cores, which causes thrashing on dual-core CPUs:
```python
import torch

# Prevent gradient graph retention
torch.set_grad_enabled(False)

# On dual-core CPUs (e.g. Ryzen 3 3250U), limit thread contention
torch.set_num_threads(2)
```

### Rule 4: Explicit Garbage Collection
```python
import gc

# After generating mask and extracting subject:
del predictor
gc.collect()
```
