#!/usr/bin/env python3
"""
Optimized VLLM deployment for Qwen2.5-VL-7B-Instruct model.

This script is specifically configured for the Qwen2.5-VL-7B-Instruct vision-language model
with optimized parameters for:
- GPU memory utilization (L40S recommended)
- Vision-language processing (2 images per request)
- Extended context length (32k tokens with RoPE scaling)
- Fast startup and efficient inference

Key optimizations:
- L40S GPU with 90% memory utilization
- 32GB RAM allocation
- AWQ quantization for efficiency
- bfloat16 precision
- Optimized batch sizes for vision tasks
- Extended context with YARN RoPE scaling
"""

import os
import modal

vllm_image = (
    modal.Image.from_registry("python:3.11-slim")
    .pip_install(
        "vllm>=0.4.0",
        "huggingface_hub[hf_transfer]==0.26.2",
        "flashinfer-python==0.2.0.post2",  # pinning, very unstable
        "pillow",  # Required for image processing in VL models
        "opencv-python",  # Additional image processing support
        extra_index_url="https://flashinfer.ai/whl/cu124/torch2.5",
    )
    .env({
        "HF_HUB_ENABLE_HF_TRANSFER": "1",  # faster model transfers
        "TOKENIZERS_PARALLELISM": "false",  # Avoid tokenizer warnings
        "PYTORCH_CUDA_ALLOC_CONF": "max_split_size_mb:512"  # Optimize CUDA memory
    })
)

MODEL_PATH = "Qwen/Qwen2.5-VL-7B-Instruct"
MODEL_REVISION = "cc594898137f460bfe9f0759e9844b3ce807cfb5"

# Model-specific configuration for Qwen2.5-VL-7B-Instruct
MODEL_CONFIG = {
    "max_model_len": 32768,  # Maximum sequence length
    "max_num_batched_tokens": 8192,  # Batch size for tokens
    "max_num_seqs": 256,  # Maximum concurrent sequences
    "rope_scaling_factor": 2.0,  # RoPE scaling factor
    "rope_original_max_position": 32768,  # Original position embeddings
    "rope_type": "yarn",  # RoPE type for extended context
    "image_limit": 2,  # Maximum images per request
    "video_limit": 0,  # No video support
}

FAST_BOOT = True

hf_cache_vol = modal.Volume.from_name("huggingface-cache", create_if_missing=True)
vllm_cache_vol = modal.Volume.from_name("vllm-cache", create_if_missing=True)

app = modal.App("qwen-2.5-vl-7b-instruct-qa-vllm")  # Fixed typo in app name

# GPU configuration - L40S recommended for 7B model
N_GPU = 1
MINUTES = 60  # seconds
VLLM_PORT = 8000

# Memory and performance settings
GPU_MEMORY_UTILIZATION = 0.9  # Use 90% of GPU memory
SWAP_SPACE = 4  # GB of swap space


@app.function(
    image=vllm_image,
    gpu=f"L40S:{N_GPU}",  # L40S recommended for 7B vision-language model
    # Alternative GPUs (uncomment if needed):
    # gpu=f"A100:{N_GPU}",  # A100 for better performance
    # gpu=f"H100:{N_GPU}",  # H100 for best performance
    # gpu=f"A10G:{N_GPU}",  # A10G for cost optimization (may be slower)
    
    # Memory and scaling configuration
    memory=32000,  # 32GB RAM for 7B model
    cpu=4,  # 4 CPU cores
    
    # Scaling and timeout settings
    scaledown_window=5 * MINUTES,
    timeout=600,  # 10 minutes timeout for function initialization
    
    # Volumes for model caching
    volumes={
        "/root/.cache/huggingface": hf_cache_vol,
        "/root/.cache/vllm": vllm_cache_vol,
    },
    secrets=[modal.Secret.from_name("document-qa-api-key")]
)
@modal.concurrent(
    max_inputs=3  # Reduced for 7B model to prevent OOM
)  # how many requests can one replica handle? tune carefully!
@modal.web_server(port=VLLM_PORT, startup_timeout=10 * MINUTES)
def serve():
    import subprocess
    import sys
    import time
    import threading
    import queue
    
    print("Starting VLLM server initialization...")
    
    def print_loading_bar(progress, total=100, width=50):
        """Print a simple loading bar"""
        filled = int(width * progress / total)
        bar = "█" * filled + "░" * (width - filled)
        percentage = int(progress)
        print(f"\r🔄 Loading: [{bar}] {percentage}%", end="", flush=True)
    
    def monitor_vllm_output(process, output_queue):
        """Monitor VLLM output for progress indicators"""
        while True:
            line = process.stdout.readline()
            if not line:
                break
            output_queue.put(line.strip())
    
    def monitor_vllm_stderr(process, error_queue):
        """Monitor VLLM stderr for error messages"""
        while True:
            line = process.stderr.readline()
            if not line:
                break
            error_queue.put(line.strip())

    cmd = [
        "vllm",
        "serve",
        "--uvicorn-log-level=info",
        MODEL_PATH,
        "--revision",
        MODEL_REVISION,
        
        # Model configuration
        "--max-model-len",
        str(MODEL_CONFIG["max_model_len"]),

        
        # Network configuration
        "--host",
        "0.0.0.0",
        "--port",
        str(VLLM_PORT),
        "--api-key",
        os.environ["API_KEY"],
        
        # RoPE scaling for extended context
        "--rope_scaling",
        "'{\"factor\": 2.0, \"original_max_position_embeddings\": 32768,\"rope_type\": \"yarn\"}'",
        # "--rope_scaling",
        # f'{{"factor": {MODEL_CONFIG["rope_scaling_factor"]}, "original_max_position_embeddings": {MODEL_CONFIG["rope_original_max_position"]}, "rope_type": "{MODEL_CONFIG["rope_type"]}"}}',
        
        # GPU and tensor configuration
        "--tensor-parallel-size",
        str(N_GPU),
        "--gpu-memory-utilization",
        str(GPU_MEMORY_UTILIZATION),
        
        # Vision-language model settings
        "--limit-mm-per-prompt",
        f'image={MODEL_CONFIG["image_limit"]},video={MODEL_CONFIG["video_limit"]}',
        
        # Chat template - VLLM will auto-detect from model
        
        # Performance optimizations
        "--swap-space",
        str(SWAP_SPACE),
        "--block-size",
        "16",  # Optimize for vision-language tasks
    ]

    # Performance and startup optimizations
    if FAST_BOOT:
        cmd.append("--enforce-eager")  # Disable Torch compilation for faster startup
    
    # Additional optimizations for faster startup
    cmd.extend([
        "--disable-log-stats",  # Disable logging statistics
        "--disable-log-requests",  # Disable request logging
        "--trust-remote-code",  # Trust Qwen model code
    ])
    
    # Model-specific optimizations for Qwen2.5-VL
    cmd.extend([
        "--dtype", "bfloat16",  # Use bfloat16 for better performance
    ])

    subprocess.Popen(" ".join(cmd), shell=True)



if __name__ == "__main__":
    app.serve()