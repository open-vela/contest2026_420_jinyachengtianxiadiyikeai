# VelaK1 EdgeVision PREP audit package

This directory contains the repository-local inputs for the `k1-bringup-check` PREP gate. It is intentionally concise and traceable. Detailed working notes remain in the local master handbook.

## Files

| File | Purpose |
| --- | --- |
| `00-current-status.md` | Current project state, verified host facts, blockers, and next gates |
| `01-k1-source-matrix.md` | K1 boot, memory, UART, interrupt, timer, clock, reset, pinmux, and peripheral evidence |
| `02-yolo-model-contract.md` | YOLO object-detection expansion route, asset requirements, validation rules, and unresolved fields |
| `03-facial-expression-interaction-plan.md` | Current first-version face detection, expression classification, temporal filtering, and voice-interaction plan |
| `04-companion-event-policy.md` | Frozen quality gates, multi-face median aggregation, temporal stability, cooldown, dialogue rules, and comparable GitHub projects |
| `05-expression-self-training-plan.md` | Four-class MobileNetV3 Small training data, subject-isolated splits, metrics, export contract, and safety gates |
| `06-expression-replacement-protocol.md` | Failed-baseline isolation, three-backbone comparison, frozen ResNet18 candidate, and the closed MUTFER2024 external-test protocol |
| `07-expression-domain-generalization-cycle.md` | Third-cycle 656-image cross-domain development proposal and the gated new external-holdout candidate |
| `requirements-yolo-host.txt` | Exact Python host-environment dependency lock |
| `requirements-expression-train.txt` | CUDA PyTorch and torchvision versions for expression-model training |
| `requirements-expression-onnx-gpu.txt` | ONNX Runtime GPU and CUDA 12 runtime versions for host inference parity |

## Audit rule

Run `k1-bringup-check` from the personal contest repository and include this directory as the primary PREP status source. Treat every unchecked item as an open gate. Hardware runtime claims require physical-board evidence and cannot be inferred from host builds or simulators.

## Canonical local handbook

The detailed local handbook is stored outside this Git repository at:

```text
E:\XIAZAI\小米\openvela_K1_参赛开发总手册.md
```

The files in this directory are the submission-facing summaries. Update them whenever a verified project decision changes.
