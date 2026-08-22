# MobileFaceNet facial-expression model package

This package records the second-stage facial-expression classifier. The ONNX
weight is stored in the external model cache and was downloaded from the
official OpenCV Hugging Face organization. Its SHA256 matches the Git LFS object
SHA256 in `model.yaml`. The weight is intentionally excluded from this
repository until final third-party packaging is approved.

The model estimates seven visible expression labels from an aligned face. Its
output must not be presented as a verified mental state, medical assessment,
identity, or intent.

The upstream model directory states that all files in the directory use Apache
License 2.0. Preserve the repository license and the upstream README declaration
when adding the model asset.
