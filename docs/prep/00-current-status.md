# VelaK1 EdgeVision current PREP status

> Audit date: 2026-08-23
> Project: VelaK1 EdgeVision
> Board: SpacemiT K1 MUSE Pi Pro
> Stage: PREP
> Current verdict: BLOCKED

## Scope

The project targets a new openvela hardware port for K1 MUSE Pi Pro plus a board-side visible facial-expression and voice-companion demonstration. The current replacement route uses YuNet face detection and a self-trained four-class ResNet18 classifier, followed by temporal filtering and local voice responses. The failed MobileNetV3 Small baseline remains immutable. The OpenCV Zoo MobileFaceNet model remains a host reference only after failing independent-dataset checks. YOLO remains a later multi-person and general-object extension. USB camera input is planned after the static-image baseline. K1 IME acceleration, MIPI CSI, ISP, and device-side Agent Skills are optional advanced work.

## Repository identity

| Item | Verified value |
| --- | --- |
| Official repository | `open-vela/contest2026_420_jinyachengtianxiadiyikeai` |
| Personal fork | `fxoxm/contest2026_420_jinyachengtianxiadiyikeai` |
| Local branch | `feat/k1-bringup` |
| Base commit at package creation | `8eb3ebf873b020ff4fdcc5a4864164f3bb43fc82` |
| openvela workspace | `/home/fx0xm/work/openvela-contest` |
| Manifest project count | 249 |
| Development distribution | Ubuntu 22.04.5 LTS under WSL2 |
| Git identity | `fxoxm`, configured contest email verified locally |

## Verified PREP facts

1. Ubuntu 22.04 development dependencies, Repo, Git LFS, CMake, Ninja, Python 3.10, bubblewrap, minicom, and picocom are available.
2. The openvela workspace has 249 manifest projects. A fresh `repo manifest -r` export reproduced the archived pinned-manifest SHA256 `22bc7e281120327b792721eef0635a2b9a3def75c1db49fddde4eda299b2e361`. The active entry file `.repo/manifest.xml` has SHA256 `59c8e23b5002f610fb42617908b44c4bd069a575473223b45480b009fe2199df`; this file selects manifest sources and is not the revision-pinned export.
3. The official Goldfish ARM64 CMake baseline built successfully in WSL2. After installing `libpulse0`, a recorded retry entered the genuine `goldfish-armv8a-ap>` NSH prompt and completed the minimum command set. A later clean rebuild completed 3,950 steps with exit code zero, and the clean runtime reported NuttX revision `dd92bcf4257` without the historical `-dirty` suffix.
4. Darknet sources were compiled into `apps/libapps.a`; after installing `libunwind-dev`, the complete simulator image linked successfully. Goldfish runtime execution is now verified, while Darknet model inference remains unverified.
5. No Darknet or YOLO NSH command exists yet. Model loading and static-image inference have not been demonstrated.
6. The official `sim:tflm` build currently fails in the libc++ and `gnu++20` path. TFLM remains a secondary route.
7. The AI Coding collector, Codex Stop Hook, official validator, and manual log-review workflow have passed.
8. The development Skill `k1-bringup-check` passed structural checks and a real read-only PREP audit.
9. Official K1 source snapshots are pinned. The current openvela `vendor_SpacemiT` K1 directory contains documentation only and has no buildable BSP.
10. The isolated YOLO host environment at `/home/fx0xm/.venvs/velak1-yolo` passed import, `320 x 320 RGB` resize, YAML parsing, and prefix-isolation tests.
11. The official openvela CLA status query returned `EMAIL_SIGNED` for the configured contest Git email.
12. Goldfish manual network configuration reached QEMU gateway `10.0.2.2` and public IPv4 address `8.8.8.8` with zero packet loss. DNS resolution through the current WSL and VPN path remains unresolved.
13. YuNet 2023mar and MobileFaceNet FER FP32 weights were downloaded from the official OpenCV Hugging Face organization into the external model cache. Their SHA256 values match the pinned OpenCV Zoo Git LFS pointers, and both graphs passed an OpenCV 5 host-load smoke test.
14. ONNX 1.22.0 structural checks and deterministic graph audits passed. YuNet contains 106 nodes across eight operator types with input `[1, 3, 640, 640]`; MobileFaceNet FER contains 97 nodes across five operator types with input `[1, 3, 112, 112]` and output `[1, 7]`.
15. Three participant-authorized static images passed the complete YuNet, five-landmark alignment, and MobileFaceNet FER host pipeline. Expected labels `neutral`, `happy`, and `neutral` matched all outputs; boxes, landmarks, labels, and probabilities were identical across three repeats per image. Private images remain outside the repository.
16. A second order-independent batch covered 16 images: four dark no-face scenes and twelve visible-face scenes. At YuNet threshold 0.6, all no-face scenes were rejected, nine visible faces passed detection and neutral classification, and three difficult faces were conservatively rejected. A threshold sweep showed unsafe recovered classifications below 0.6, so the baseline threshold remains 0.6.
17. A third participant-authorized batch covered no-glasses frontal, left-oblique, and right-oblique smiles. All nine repeated runs produced `happy`, with FER top probabilities from 0.999887 to 0.999997.
18. The host companion policy now enforces face quality, FER confidence, three-frame stability, class cooldowns, neutral idle chat, and multi-face per-class median aggregation. Nine deterministic unit tests pass.
19. Two third-party pretrained FER models were checked on the 624-image CMU Face Images set. OpenCV Zoo MobileFaceNet reached 38.34% top-1 accuracy on detected faces, while Intel `emotions-recognition-retail-0003` reached 35.84%. Both are rejected as final classifiers for this project.
20. CMU Face Images was used as the first self-training pipeline baseline under CC BY 4.0. All 624 valid images were arranged into a subject-disjoint split with seed `20260822`: 434 train, 94 validation, and 96 test images. The test split contains 24 images per class.
21. The selected classifier is MobileNetV3 Small 1.0 with ImageNet initialization, `224 x 224 RGB` input, and four outputs in the fixed order `happy`, `angry`, `sad`, `neutral`.
22. WSL2 exposes the NVIDIA GeForce RTX 4060 Laptop GPU with 8,188 MiB VRAM and CUDA capability 8.9. PyTorch 2.13.0+cu130 and torchvision 0.28.0+cu130 are installed in `/home/fx0xm/.venvs/velak1-yolo`; CUDA 13.0, cuDNN 9.20, tensor allocation, and a 100-iteration convolution smoke test passed.
23. Two CMU MobileNetV3 Small training runs completed on CUDA. The best subject-disjoint validation macro F1 was 0.284311. The first run opened the test split once and reached macro F1 0.189151. A 32-image overfit diagnostic reached 100% training accuracy, so the training implementation works while CMU generalization is inadequate.
24. V_Expression Version 1 is selected for the replacement baseline. Its page claims 168 identities and 1,176 images, while the downloaded ZIP contains 127 complete identities and 889 images. Four selected expressions produce 508 images within the requested cap. The subject-disjoint split is 89 train, 19 validation, and 19 test identities. YuNet alignment produced all 508 required 224 by 224 face crops.
25. Validation-only V_Expression training completed on the RTX 4060. The selected frozen-feature head reached macro F1 0.672877, with per-class recall from 0.473684 to 0.894737. The formal test split remains closed.
26. ONNX Runtime GPU 1.23.2 now uses `CUDAExecutionProvider`. With TF32 disabled, PyTorch CUDA and ONNX Runtime CUDA produced the same class and a maximum absolute logit error of `4.887580871582031e-06`. Model-only median latency was 3.892 ms and 1.773 ms respectively over 100 runs.
27. Validation-only per-class threshold calibration is frozen. Happy, angry, and sad reached selective precision 0.933333, 0.916667, and 1.0. Neutral did not clear the 0.90 target with at least three accepted predictions and is disabled for speech. The V_Expression test split remains closed at this commit.
28. The frozen 76-image V_Expression test split was opened once. Raw macro F1 was 0.605493, while angry recall was 0.263158. Frozen selective precision was 0.777778 for happy, 0.714286 for angry, and 1.0 for sad with only one accepted sad sample. The result fails the speech-release gate, so all expression-specific speech remains disabled.
29. A replacement protocol now excludes the opened 76-image test from all development. The new experiment uses 432 V_Expression development images and a closed 288-image MUTFER2024 external holdout, for 720 active images. MUTFER2024 is CC BY 4.0, balanced at 72 images per class, passes 288 hash and decode checks, and contains no exact SHA256 duplicate. Public identity metadata is unavailable, so identity isolation is not claimed.
30. A three-fold identity-grouped comparison used the same 432 development images for MobileNetV3 Small, EfficientNet-B0, and ResNet18. Mean macro F1 was 0.665927, 0.796694, and 0.910135 respectively. ResNet18 won all three folds with low fold variation and is selected for the replacement candidate. The historical test and MUTFER2024 were not used.
31. The final ResNet18 candidate was trained on all 432 development images. Its checkpoint and ONNX hashes are frozen, and ONNX checker passed a 49-node, seven-operator graph audit.
32. All 432 unique ResNet18 out-of-fold predictions calibrated four enabled class thresholds. OOF selective precision was 0.970297 for happy, 0.936364 for angry, 0.903846 for sad, and 0.901235 for neutral. Neither historical test set nor MUTFER2024 was used.
33. PyTorch CUDA and ONNX Runtime CUDA produced the same class with maximum absolute logit error `3.337860107421875e-06`. Median model-only latency was 1.936050 ms and 1.527084 ms respectively over 100 runs.
34. MUTFER2024 preprocessing ran without expression inference. YuNet and frozen quality rules aligned 224 of 288 images; 25 heavily cropped, 32 multi-face, six no-face, and one landmark-out-of-frame image remain end-to-end failures in the formal denominator.
35. After freeze commit `7276c68`, the 288-row MUTFER external test was opened once. End-to-end macro F1 was 0.394654 and all three release gates failed. The result is immutable, and every expression-specific or neutral speech action remains disabled.
36. Three possible third-cycle holdouts were audited without FER inference. Emotion Detection Dataset was rejected because its delivered folder tree cannot verify the claimed participant split and its visible API records contain five cross-label exact duplicates. SM_Image_Dataset was rejected because all 392 payloads are undecodable `.ENCR` files with no published decryption procedure. BookClub Version 3 remains on HOLD until its external `bc2e` expression archive can be downloaded and audited reproducibly.
37. The third-cycle development manifest now pins 656 verified aligned images: 432 from V_Expression and 224 from the opened MUTFER material. Every file hash matches its source evidence. Source-balanced and class-balanced sample weights are fixed, while training remains disabled until a new independent final holdout is closed.

## Current blockers

| Gate | Blocker | Required closure evidence |
| --- | --- | --- |
| Board identity | Board hardware revision is unknown | Board label, order information, or official board document |
| Boot ownership | Execution cluster, boot owner, privilege level, loader, image format, load address, and entry are not confirmed | Organizer guidance plus original boot log |
| Board electrical data | Schematic, debug connector voltage, and 40-pin electrical mapping are unavailable | Official schematic or board design package |
| Runtime memory | Advertised 8 GB has no physical-board evidence | Runtime DTB, U-Boot `bdinfo`, memory map, and tests |
| Facial-expression release | Both the MobileNetV3 historical baseline and the ResNet18 MUTFER external test failed | Define a new development cycle with broader domains and a new independent closed holdout; keep all expression speech disabled |
| Target inference runtime | Host OpenCV can exercise the candidate models, while no verified openvela OpenCV DNN or equivalent ONNX backend has been demonstrated | ONNX operator inventory plus a reproducible openvela CPU, RVV, TFLM, or vendor-backend result |
| Native validation | Official documentation excludes WSL as the final validation environment | Rebuild and rerun on native Ubuntu 22.04 before submission |
| Simulator automatic network initialization | Goldfish recognizes `eth0`, but the interface remains down at startup and does not receive the configured static address automatically | Trace late VirtIO registration and the one-shot network initialization path |
| Simulator DNS | Manual IPv4 configuration reaches the gateway and public IPv4, while `nslookup` times out through the current WSL and VPN DNS path | Add a bounded DNS test only if simulator name resolution becomes necessary |

## Stage decisions

1. Use YuNet for face boxes and five landmarks, then classify an aligned `224 x 224` face with the frozen four-class ResNet18 replacement candidate. Keep the MobileNetV3 Small result as the immutable failed baseline.
2. Treat outputs as visible-expression estimates. Do not infer mental-health, medical, identity, or intent claims.
3. Start with one participant-authorized static image, then add host USB-camera input, temporal filtering, and local audio playback.
4. Pin both model revisions, licenses, hashes, tensors, and ONNX operator inventories before adding formal assets to the repository.
5. Keep YOLOX Nano and YOLO11n as later object-detection comparisons, subject to their separate license gates.
6. Keep IME, RVV optimization, MIPI CSI, ISP, and device-side Agent Skill as optional advanced work.
7. Do not claim K1 runtime, 2 TOPS use, or board stability before physical evidence exists.

## Evidence pointers

| Evidence | Path |
| --- | --- |
| Skill validation | `docs/evidence/2026-08-22_k1-bringup-check-skill-validation.md` |
| K1 source matrix | `docs/prep/01-k1-source-matrix.md` |
| YOLO model contract | `docs/prep/02-yolo-model-contract.md` |
| Facial-expression interaction plan | `docs/prep/03-facial-expression-interaction-plan.md` |
| Static-image face-expression reference | `docs/evidence/2026-08-22_face-expression-reference.md` and `.json` |
| Mixed-condition robustness batch 2 | `docs/evidence/2026-08-22_face-expression-robustness-batch2.md` and `.json` |
| No-glasses smile batch 3 | `docs/evidence/2026-08-22_face-expression-smile-batch3.md` and `.json` |
| Companion event policy | `docs/prep/04-companion-event-policy.md` |
| Self-training plan | `docs/prep/05-expression-self-training-plan.md` |
| CMU training split | `docs/evidence/2026-08-23_cmu-expression-training-split.json` |
| Pretrained FER CMU checks | `docs/evidence/2026-08-22_cmu-face-images-cross-dataset-evaluation.json` and `docs/evidence/2026-08-22_cmu-face-images-openvino-fer-evaluation.json` |
| CUDA training environment | `docs/evidence/2026-08-23_cuda-training-environment.md` |
| CMU MobileNetV3 training result | `docs/evidence/2026-08-23_expression-mobilenetv3-cmu-training.md` and two JSON records |
| V_Expression preparation and validation | `docs/evidence/2026-08-23_v-expression-preparation-and-cuda-validation.md` and linked JSON records |
| CUDA ONNX parity | `docs/evidence/2026-08-23_expression-mobilenetv3-cuda-onnx-parity.json` |
| Threshold calibration | `docs/evidence/2026-08-23_expression-threshold-calibration.md` and `models/expression-mobilenetv3-small/thresholds.json` |
| Frozen formal test | `docs/evidence/2026-08-23_expression-formal-test.md` and `.json` |
| Replacement protocol | `docs/prep/06-expression-replacement-protocol.md` |
| MUTFER2024 source and closed-holdout audit | `docs/evidence/2026-08-23_mutfer2024-source-and-holdout-audit.md` and linked manifest JSON |
| Three-backbone grouped comparison | `docs/evidence/2026-08-23_expression-backbone-cv.md`, linked JSON, and raw log |
| Frozen ResNet18 replacement | `docs/evidence/2026-08-23_expression-resnet18-freeze.md` and linked JSON records |
| MUTFER YuNet preprocessing | `docs/evidence/2026-08-23_mutfer2024-yunet-alignment.json` |
| ResNet18 MUTFER formal test | `docs/evidence/2026-08-23_expression-resnet18-mutfer-formal-test.md` and `.json` |
| Third-cycle holdout candidate audit | `docs/evidence/2026-08-23_expression-holdout-candidate-audit.md` and `.json` |
| Third-cycle development manifest | `docs/evidence/2026-08-23_expression-cycle3-development-manifest.md` and `.json` |
| YOLO Python environment | `docs/evidence/2026-08-22_yolo-python-environment.md` |
| CLA status check | `docs/evidence/2026-08-22_cla-status-check.md` |
| Goldfish build and launch attempt | `docs/evidence/2026-08-22_goldfish-build-and-launch-attempt.md` |
| AI Coding logs | `logs/fxoxm/` |
| Second read-only PREP audit | `docs/evidence/2026-08-22_prep-audit-after-localization.md` |

## Next smallest actions

1. Preserve the failed V_Expression checkpoint, thresholds, and formal test as an immutable baseline.
2. Preserve freeze commit `7276c68` and the failed MUTFER formal result without changing its model or thresholds.
3. Reproduce and audit the BookClub `bc2e` archive, or select another subject-addressable and decodable CC BY dataset, before training another classifier.
4. Keep every expression-specific and neutral speech action disabled until a future replacement model clears all frozen release gates.
5. Continue camera, multi-person, corrupt-file, and temporal-policy work with speech output disconnected from model labels.
6. Compare the audited operator sets with the selected openvela target runtime.
7. Add minimum stable duration to the three-frame rule and verify event-to-WAV playback after live temporal tests pass.
8. Obtain the board schematic and organizer answers for the K1 boot boundary.
9. Record the first pull request `cla/signature` check when that pull request is created.
10. Keep the verified Goldfish baseline pinned at clean-build evidence commit `a531f9c`; defer further simulator DNS work unless model or package retrieval inside NSH requires it.

## Verdict

`BLOCKED` for advancing from PREP to BOOT. Host setup, three static-image test batches, and the decision policy are usable, while the board boot contract, real multi-person evidence, and live-camera temporal validation remain open.
