# Expression training data selection evidence

> Date: 2026-08-23
> Stage: PREP
> Verdict: use the 624 valid CMU Face Images samples as the first training baseline

## Decision

The first self-trained classifier will use MobileNetV3 Small 1.0 with ImageNet initialization and four output classes: `happy`, `angry`, `sad`, and `neutral`. YuNet remains the face detector. The training dataset is limited to the 624 valid original-resolution CMU Face Images samples.

## Why the pretrained classifiers were rejected

Two public pretrained FER models were evaluated on the same 624-image CMU set:

| Classifier | Detection rate | Top-1 accuracy on detected faces | Accepted selective accuracy |
| --- | ---: | ---: | ---: |
| OpenCV Zoo MobileFaceNet FER | 83.17% | 38.34% | 42.93% |
| Intel `emotions-recognition-retail-0003` | 83.17% | 35.84% | 46.04% |

The results show severe transfer failure, especially for angry and sad samples. These models remain reference implementations and cannot support the final four-class product claim.

## Dataset preparation result

* Source: Mitchell, 1997, “CMU Face Images”, UCI Machine Learning Repository.
* DOI: `10.24432/C5JC79`.
* License: CC BY 4.0.
* Archive SHA256: `01a8b6cc58ac2f825f72abd6cf2b393df067c6529d96f7a90b22dede71b142cc`.
* Valid images: 624.
* Subjects: 20.
* Split seed: `20260822`.
* Train split: 14 subjects, 434 images.
* Validation split: 3 subjects, 94 images.
* Test split: 3 subjects, 96 images, exactly 24 per class.
* Manifest SHA256: `5c2740127fabca0b829184121172249a8ac27200011c65f0fa5d7e21fa772512`.

The prepared files are hard links inside the external WSL model cache, so the categorized directory consumes no second copy of the image payload. The Git repository stores the preparation script and evidence only.

## Storage paths

```text
/home/fx0xm/work/model-cache/public-datasets/cmu-face-images/faces/faces
/home/fx0xm/work/model-cache/public-datasets/cmu-face-images/prepared/cmu-expression-4class-v1
```

The incomplete 208 MB V_Expression archive was deleted after the data-volume decision changed. It was an unusable partial download and can be downloaded again from its public source if later needed.

## Runtime status

The virtual environment is `/home/fx0xm/.venvs/velak1-yolo`. PyTorch 2.13.0+cu130 and torchvision 0.28.0+cu130 were installed from the official PyTorch CUDA 13.0 package index. WSL2 exposes the NVIDIA GeForce RTX 4060 Laptop GPU with 8,188 MiB VRAM and CUDA capability 8.9. `torch.cuda.is_available()` returned true. CUDA 13.0, cuDNN 9.20, GPU tensor allocation, and a 100-iteration `Conv2d` smoke test all passed.

The earlier incomplete CPU-wheel attempt failed after 59 MB and was superseded by the verified CUDA environment. The CUDA torch wheel is cached at `F:\NB666\cache\pytorch` for recoverable reinstallation.

## Limitations

CMU Face Images contains only 20 identities and low-resolution images from the 1990s. Subject isolation reduces direct identity leakage, while broad demographic, camera, and lighting generalization remains unproven. The participant-authorized private images must remain an independent challenge set. Any weak class should output `unknown` until its precision is adequate for speech triggering.
