# Segment Anything Model (SAM) Checkpoints & Hardware Requirements

This reference lists official model checkpoints for Meta's Segment Anything Model (SAM), SAM 2, and lightweight edge variants, with their RAM/VRAM footprints and speed profiles.

---

## 1. Official Meta SAM Models (`facebookresearch/segment-anything`)

| Model | Checkpoint File | File Size | Parameters | Min System RAM (CPU) | Min VRAM (GPU) | Approx CPU Speed (2-core) |
|---|---|---|---|---|---|---|
| **SAM ViT-B** (Base) | `sam_vit_b_01ec64.pth` | **375 MB** | 91M | **4 GB** | 4 GB | ~3–6s / image |
| **SAM ViT-L** (Large) | `sam_vit_l_0b3195.pth` | **1.25 GB** | 308M | **8 GB** | 8 GB | ~12–25s / image |
| **SAM ViT-H** (Huge) | `sam_vit_h_4b8939.pth` | **2.56 GB** | 636M | **16 GB** | 12 GB+ | **Freezes / OOM on <8GB** |

### Official Direct Download URLs
- **ViT-B (Recommended for CPU)**:  
  `https://dl.fbaipublicfiles.com/segment_anything/sam_vit_b_01ec64.pth`
- **ViT-L**:  
  `https://dl.fbaipublicfiles.com/segment_anything/sam_vit_l_0b3195.pth`
- **ViT-H (Default in Meta repo, very heavy)**:  
  `https://dl.fbaipublicfiles.com/segment_anything/sam_vit_h_4b8939.pth`

---

## 2. Ultra-Lightweight Alternatives for Low-Spec & CPU Machines

When running on laptops without a dedicated NVIDIA GPU or with $\le$ 8 GB RAM, standard ViT-H/ViT-L will thrash swap memory or crash. Use these drop-in replacements:

### A. MobileSAM (`ChaoningZhang/MobileSAM`)
- **Weights Size**: **39 MB** (`mobile_sam.pt`).
- **Speed**: **40x to 60x faster** than SAM ViT-H.
- **RAM footprint**: ~400 MB RAM on CPU.
- **Accuracy**: Retains ~97% of SAM ViT-H segmentation mask quality by replacing the heavy ViT image encoder with a lightweight TinyViT while keeping the same mask decoder.
- **Repository**: `https://github.com/ChaoningZhang/MobileSAM`
- **Download**: `https://github.com/ChaoningZhang/MobileSAM/raw/master/weights/mobile_sam.pt`

### B. FastSAM (YOLOv8-based Segment Anything)
- **Weights Size**: ~140 MB (`FastSAM-s.pt` or `FastSAM-x.pt`).
- **Speed**: Real-time on CPU (~100–300ms).
- **RAM footprint**: < 1 GB.
- **Repository**: `https://github.com/CASIA-IVA-Lab/FastSAM`

### C. Meta SAM 2 (`facebookresearch/segment-anything-2`)
- **SAM 2 Hiera-Tiny (`sam2_hiera_tiny.pt`)**: **155 MB** weights. Supports image and video segmentation with lower latency than SAM 1 ViT-B.
- **Repository**: `https://github.com/facebookresearch/segment-anything-2`

---

## 3. Hardware Fit Verdict

| Your Hardware | ViT-H (2.56 GB) | ViT-L (1.25 GB) | ViT-B (375 MB) | MobileSAM (39 MB) |
|---|---|---|---|---|
| **High-end (RTX 3080/4090, 16GB+ VRAM)** | Optimal | Optimal | Overkill (Instant) | Instant (<10ms) |
| **Mid-range (RTX 3060/4060, 8GB VRAM)** | Usable | Smooth | Real-time | Real-time |
| **CPU Only (16GB+ System RAM, 8+ cores)** | Slow (8–15s) | Tolerable (4–8s) | Usable (1.5–3s) | Very Fast (<300ms) |
| **Low-Spec CPU (Ryzen 3 / i3, 6-8GB RAM)** | **CRASH / FREEZE** | **Lag / Swap Thrash** | **Usable (4–7s)** | **BEST CHOICE (<500ms)** |
