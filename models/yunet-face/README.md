# YuNet face model package

This package records the first-stage face detector for the facial-expression
interaction pipeline. The ONNX weight is stored in the external model cache and
was downloaded from the official OpenCV Hugging Face organization. Its SHA256
matches the Git LFS object SHA256 in `model.yaml`. The weight is intentionally
excluded from this repository until final third-party packaging is approved.

The upstream YuNet directory states that all files in the directory use the
MIT License. Preserve the upstream license file when the model asset is added.

No face-recognition or identity-matching capability is part of this package.
