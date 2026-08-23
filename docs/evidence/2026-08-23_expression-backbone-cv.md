# Expression backbone grouped cross-validation

> Date: 2026-08-23
> Stage: PREP
> Verdict: select ResNet18 for the replacement candidate

## Protocol

The comparison used only the original V_Expression train and validation identities. The opened 76-image historical test was excluded, and MUTFER2024 remained closed.

| Field | Value |
| --- | --- |
| Development identities | 108 |
| Development images | 432 |
| Classes | `happy`, `angry`, `sad`, `neutral` |
| Grouped folds | 3, exactly 36 identities and 144 images per validation fold |
| Seed | `20260823` |
| Input | aligned `224 x 224 RGB` |
| Head budget | at most 5 epochs |
| Fine-tuning budget | at most 10 epochs |
| Device | NVIDIA GeForce RTX 4060 Laptop GPU |
| PyTorch | 2.13.0+cu130 |
| torchvision | 0.28.0+cu130 |
| Runtime | 142.304 seconds |

All backbones used their official torchvision ImageNet weights, identical grouped folds, augmentation, batch size, optimizer family, learning-rate schedule, early-stopping rule, and macro F1 metric.

## Results

| Backbone | Parameters | Fold macro F1 | Mean macro F1 | Population standard deviation | Lowest fold and class recall |
| --- | ---: | --- | ---: | ---: | ---: |
| MobileNetV3 Small | 1,521,956 | 0.700885, 0.579913, 0.716982 | 0.665927 | 0.061175 | 0.388889 |
| EfficientNet-B0 | 4,012,672 | 0.826641, 0.785577, 0.777864 | 0.796694 | 0.021409 | 0.694444 |
| ResNet18 | 11,178,564 | 0.903090, 0.923790, 0.903524 | 0.910135 | 0.009657 | 0.833333 |

ResNet18 leads EfficientNet-B0 by 0.113441 macro F1 and MobileNetV3 Small by 0.244208. The lead is far beyond the frozen 0.02 simplicity tolerance, so parameter count does not change the selection. ResNet18 is the selected candidate.

ResNet18 mean per-class recall across folds was:

| Class | Mean recall |
| --- | ---: |
| `happy` | 0.907408 |
| `angry` | 0.953704 |
| `sad` | 0.879630 |
| `neutral` | 0.898148 |

## Leakage controls

1. Every identity appears in exactly one validation fold.
2. Every one of the 432 development images is an out-of-fold prediction exactly once per architecture.
3. The historical V_Expression test contributed zero images.
4. The MUTFER2024 external holdout contributed zero images and was not inferred.
5. The evidence JSON explicitly records `mutfer_external_test_opened: false`.

## Limitations

The 432 development images originate from one controlled source. High grouped cross-validation performance does not establish cross-dataset performance. ResNet18 has about 7.3 times the parameter count of MobileNetV3 Small, so K1 memory, latency, ONNX operator support, and quantization remain open gates. The MUTFER2024 result must remain unknown until the final model and OOF-derived thresholds are frozen in Git.

## Evidence hashes

| Artifact | SHA256 |
| --- | --- |
| Comparison JSON | `4b1360557ad83fe8231d99161dfc8ada60c86b611478795770d02cfcbbfdbb41` |
| Raw training log | `a7cb0ba03e26657ba97cc589fe668372054224ee40058bad51e99888304c8072` |
| Aligned dataset manifest | `08a156ecae89d473fad5d1a9e64e9470be3e21fe35e9bca6f7dd1164f5c18243` |

## Sources

* He et al., 2016, “Deep Residual Learning for Image Recognition”, IEEE/CVF CVPR, DOI `10.1109/CVPR.2016.90`, https://arxiv.org/pdf/1512.03385
* Tan and Le, 2019, “EfficientNet: Rethinking Model Scaling for Convolutional Neural Networks”, ICML, PMLR 97, https://proceedings.mlr.press/v97/tan19a/tan19a.pdf
* Howard et al., 2019, “Searching for MobileNetV3”, IEEE/CVF ICCV, DOI `10.1109/ICCV.2019.00140`, https://arxiv.org/pdf/1905.02244
