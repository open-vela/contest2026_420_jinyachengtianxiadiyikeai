# V_Expression preparation and CUDA validation

> Date: 2026-08-23
> Stage: PREP
> Verdict: VALIDATION GATE PASS, FORMAL TEST CLOSED

## Source audit

The official V_Expression Version 1 page states 168 identities and 1,176 images.
The downloaded archive contained 127 complete identities and 889 JPEG images,
with 127 images for each of the seven expression codes. The archive passed ZIP
integrity validation and had SHA256
`09132fc48f62fefca309a41ab52b4f5f9dc8189a2f802fc206edf304e14a18f4`.

The four selected codes are `E01` neutral, `E02` happy, `E03` sad, and `E05`
angry. They produce 508 images. The fixed subject-disjoint split uses 89 train,
19 validation, and 19 test identities, corresponding to 356, 76, and 76 images.
The source manifest SHA256 is
`3f903b377dcfee5825f973610e9a61a125be64b016312819e4610be401318af2`.

## Face alignment

Directly resizing the original 2,976 by 1,984 images would retain excessive
black background and scale the face inconsistently. YuNet therefore detects the
face and five landmarks before a similarity transform generates a 224 by 224
aligned RGB crop.

The first audit at detector threshold 0.6 rejected 12 of 508 images. A second
offline preparation run used threshold 0.45 and selected the largest detected
face. It aligned all 508 images. Candidate counts ranged from one to five because
the lower threshold admitted false positives, so selecting the largest face was
required. A manual audit of the lowest-score outputs confirmed centered faces.
The aligned manifest SHA256 is
`08a156ecae89d473fad5d1a9e64e9470be3e21fe35e9bca6f7dd1164f5c18243`.
The realtime detector threshold remains 0.6. The lower threshold applies only to
this offline, visually audited preparation run.

## Validation-only CUDA training

MobileNetV3 Small used ImageNet initialization, a 224 by 224 RGB input, and the
fixed output order `happy`, `angry`, `sad`, `neutral`. Training ran on the NVIDIA
GeForce RTX 4060 Laptop GPU. The best frozen-feature head was selected at epoch 8.
Fine tuning reduced validation macro F1 and was rejected.

| Metric | Result |
| --- | ---: |
| Validation macro F1 | 0.672877 |
| Happy recall | 0.736842 |
| Angry recall | 0.578947 |
| Sad recall | 0.473684 |
| Neutral recall | 0.894737 |
| Elapsed training time | 11.91 s |

This clears the model-selection gate of macro F1 at least 0.60 and per-class
recall at least 0.45. Sad recall is close to the floor, so the result remains a
baseline. The test split stayed closed. No speech action may use this model until
confidence calibration, the one-time formal test, and participant-image challenge
tests are complete.

The selected checkpoint SHA256 is
`9c52fa4de37f1135c0ec540b77d9a491b5283543032cd26b039018d1d4ad3011`.
The ONNX SHA256 is
`b5e0f750c48847147e296fbbaa26274bd426b03d246c78d1a3faf651fffb0912`.

## CUDA ONNX inference parity

ONNX Runtime GPU 1.23.2 was installed with its CUDA 12 and cuDNN 9 runtime
packages. PyTorch continues to use its CUDA 13.0 runtime. Both runtimes execute on
the RTX 4060 through WSL2. TF32 was disabled in both paths for the parity test.

One aligned image was measured after 20 warmup runs for 100 iterations. PyTorch
CUDA and ONNX Runtime CUDA produced the same `happy` class. The maximum absolute
logit difference was `4.887580871582031e-06`, passing the `1e-4` tolerance. Median
model-only latency was 3.892 ms for PyTorch CUDA and 1.773 ms for ONNX Runtime
CUDA. These timings exclude image decoding, YuNet, alignment, preprocessing,
temporal filtering, and audio output.

## Storage cleanup

After the aligned set, manifests, hashes, and visual audit passed, the 1.52 GB
source ZIP, the 835 MB raw prepared copy, and the failed partial alignment output
were removed. The 11 MB aligned 508-image set remains in the F-drive-backed WSL
virtual disk. The source archive can be recovered from the official DOI.

## Evidence files

* `docs/evidence/2026-08-23_v-expression-training-split.json`
* `docs/evidence/2026-08-23_v-expression-yunet-alignment.json`
* `docs/evidence/2026-08-23_v-expression-yunet-alignment-v2.json`
* `docs/evidence/2026-08-23_expression-mobilenetv3-vexpression-validation.json`
* `docs/evidence/2026-08-23_expression-mobilenetv3-cuda-onnx-parity.json`

## Official source

Chau Ma-thi, 2025, “V_Expression”, Mendeley Data, Version 1, DOI
`10.17632/9gr9cn3bbn.1`, https://doi.org/10.17632/9gr9cn3bbn.1
