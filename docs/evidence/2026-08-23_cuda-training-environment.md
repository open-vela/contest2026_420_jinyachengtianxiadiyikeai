# RTX 4060 CUDA training environment

> Date: 2026-08-23
> Stage: PREP
> Verdict: PASS

## Verified hardware and WSL bridge

| Item | Verified value |
| --- | --- |
| GPU | NVIDIA GeForce RTX 4060 Laptop GPU |
| VRAM | 8,188 MiB |
| Windows driver | 581.80 |
| WSL CUDA compatibility | 13.0 |
| CUDA compute capability | 8.9 |
| WSL kernel | 6.18.35.2-microsoft-standard-WSL2 |
| WSL driver bridge | `/usr/lib/wsl/lib/libcuda.so.1` present |

The Windows NVIDIA driver supplies the WSL CUDA driver bridge. No Linux NVIDIA display driver was installed in Ubuntu.

## Verified Python runtime

```text
Virtual environment: /home/fx0xm/.venvs/velak1-yolo
PyTorch:            2.13.0+cu130
torchvision:        0.28.0+cu130
torch CUDA:         13.0
cuDNN:              9.20
ONNX Runtime GPU:   1.23.2
ONNX CUDA runtime:  CUDA 12 packages with cuDNN 9
```

`torch.cuda.is_available()` returned true. A CUDA tensor with shape `[32, 3, 112, 112]` was processed by a GPU `Conv2d(3, 16, 3)` layer for 100 synchronized iterations. The result shape was `[32, 16, 112, 112]`, and the measured loop time was 51.811 ms. This is an environment smoke test and does not represent model throughput.

ONNX Runtime reports `CUDAExecutionProvider` and uses it as the active provider after its official CUDA and cuDNN Python dependencies are preloaded. A MobileNetV3 Small FP32 ONNX parity test passed at absolute tolerance `1e-4`. Detailed model timing and hashes are recorded in `docs/evidence/2026-08-23_expression-mobilenetv3-cuda-onnx-parity.json`.

## Storage

The CUDA torch wheel is cached outside C drive:

```text
F:\NB666\cache\pytorch\torch-2.13.0+cu130-cp310-cp310-manylinux_2_28_x86_64.whl
```

Python packages are installed inside the Ubuntu WSL virtual disk, which is stored on F drive. The installation does not place the Python environment in C drive.

## Deployment boundary

RTX 4060 CUDA is used for host training, host inference, debugging, and ONNX comparison. The K1 board has no NVIDIA CUDA runtime. Board deployment must use a verified openvela CPU, RVV, TFLM, or SpacemiT AI backend.

## Official references

* NVIDIA, “CUDA on WSL User Guide”, CUDA Toolkit Documentation: https://docs.nvidia.com/cuda/wsl-user-guide/index.html
* PyTorch, “Start Locally”: https://pytorch.org/get-started/locally/
