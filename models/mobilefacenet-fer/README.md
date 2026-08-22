# MobileFaceNet facial-expression model package

This package records the second-stage facial-expression classifier. The ONNX
weight is intentionally absent until an official OpenCV distribution endpoint
is used and the file matches the Git LFS object SHA256 in `model.yaml`.

The model estimates seven visible expression labels from an aligned face. Its
output must not be presented as a verified mental state, medical assessment,
identity, or intent.

The upstream model directory states that all files in the directory use Apache
License 2.0. Preserve the repository license and the upstream README declaration
when adding the model asset.

