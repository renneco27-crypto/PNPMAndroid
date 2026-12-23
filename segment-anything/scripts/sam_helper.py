#!/usr/bin/env python3
"""
SAM Helper CLI - Segment Anything with hardware safety checks and auto-model selection.
"""
import os
import sys
import argparse
import urllib.request

CHECKPOINT_URLS = {
    "vit_b": "https://dl.fbaipublicfiles.com/segment_anything/sam_vit_b_01ec64.pth",
    "mobile_sam": "https://github.com/ChaoningZhang/MobileSAM/raw/master/weights/mobile_sam.pt"
}

def download_checkpoint(model_type, target_dir="./weights"):
    os.makedirs(target_dir, exist_ok=True)
    if model_type not in CHECKPOINT_URLS:
        raise ValueError(f"Unknown model type: {model_type}. Choices: {list(CHECKPOINT_URLS.keys())}")
    
    url = CHECKPOINT_URLS[model_type]
    filename = os.path.basename(url)
    dest_path = os.path.join(target_dir, filename)

    if os.path.exists(dest_path):
        print(f"Checkpoint already exists: {dest_path}")
        return dest_path

    print(f"Downloading {model_type} from {url}...")
    def reporthook(blocknum, blocksize, totalsize):
        read = blocknum * blocksize
        if totalsize > 0:
            percent = min(100.0, read * 100 / totalsize)
            sys.stdout.write(f"\rDownloading: {percent:.1f}% ({read // (1024*1024)}MB / {totalsize // (1024*1024)}MB)")
            sys.stdout.flush()

    urllib.request.urlretrieve(url, dest_path, reporthook)
    print(f"\nDownloaded to {dest_path}")
    return dest_path

def check_hardware():
    import psutil
    ram_gb = psutil.virtual_memory().total / (1024**3)
    free_ram_gb = psutil.virtual_memory().available / (1024**3)
    
    has_cuda = False
    gpu_name = "None"
    try:
        import torch
        has_cuda = torch.cuda.is_available()
        if has_cuda:
            gpu_name = torch.cuda.get_device_name(0)
    except:
        pass

    return {
        "ram_gb": ram_gb,
        "free_ram_gb": free_ram_gb,
        "has_cuda": has_cuda,
        "gpu_name": gpu_name
    }

def main():
    parser = argparse.ArgumentParser(description="SAM Helper - Safe Segment Anything CLI")
    parser.add_argument("--check-hw", action="store_true", help="Inspect hardware and recommend best SAM variant")
    parser.add_argument("--download", choices=["vit_b", "mobile_sam"], help="Download checkpoint")
    args = parser.parse_args()

    if args.check_hw:
        try:
            hw = check_hardware()
            print("=" * 50)
            print("Hardware Assessment for Segment Anything:")
            print(f"  Total RAM:    {hw['ram_gb']:.1f} GB")
            print(f"  Available:    {hw['free_ram_gb']:.1f} GB")
            print(f"  CUDA GPU:     {hw['gpu_name']} (Available: {hw['has_cuda']})")
            print("-" * 50)
            if not hw['has_cuda']:
                print("Verdict: NO NVIDIA CUDA GPU DETECTED (CPU mode required).")
                if hw['ram_gb'] <= 8.0:
                    print("CRITICAL: System has <= 8GB RAM.")
                    print("-> Meta SAM ViT-H (2.56GB) WILL FREEZE/CRASH YOUR SYSTEM.")
                    print("-> RECOMMENDATION: Use MobileSAM (39MB) or SAM ViT-B (375MB).")
                else:
                    print("-> Use SAM ViT-B on CPU.")
            else:
                print("Verdict: CUDA GPU detected. Can run ViT-B or ViT-L smoothly.")
            print("=" * 50)
        except Exception as e:
            print("Error checking hardware:", e)
        return

    if args.download:
        download_checkpoint(args.download)

if __name__ == "__main__":
    main()
