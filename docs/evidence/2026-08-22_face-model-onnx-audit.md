# YuNet and MobileFaceNet FER ONNX graph audit

## Conclusion

Both verified FP32 ONNX files pass the ONNX 1.22.0 structural checker and shape
inference. Their graphs use standard `ai.onnx` operators, but current evidence
does not show that the openvela target runtime implements the complete operator
sets, YuNet decoding, landmark output handling, or NMS. Host OpenCV CPU remains
the reference runtime until the target backend is demonstrated.

## Scope and verdict

* Stage: `PREP`
* Scope: read-only ONNX protobuf structure audit
* Evidence level: `E3`
* Graph-integrity verdict: `PASS`
* Host inference verdict: `BLOCKED` pending an authorized face image
* openvela target-runtime verdict: `BLOCKED`

No model code, custom ONNX operator, or external data file was executed by the
audit. The tool parsed protobuf graphs, ran `onnx.checker.check_model()`, applied
ONNX shape inference, and counted tensors and operators.

## Environment change

ONNX inspection dependencies were added to the existing isolated environment:

| Package | Version |
| --- | --- |
| `onnx` | `1.22.0` |
| `protobuf` | `7.36.0` |
| `ml_dtypes` | `0.6.0` |

The environment at `/home/fx0xm/.venvs/velak1-yolo` increased from 274 MiB to
363 MiB. NumPy remains 2.2.6 and OpenCV remains 5.0.0.

## YuNet 2023mar graph

| Field | Measured value |
| --- | --- |
| File | `face_detection_yunet_2023mar.onnx` |
| SHA256 | `8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4` |
| Input | `input`, FLOAT, `[1, 3, 640, 640]` |
| Outputs | 12 tensors for class, objectness, box, and five-keypoint branches at strides 8, 16, and 32 |
| Nodes | 106 |
| Initializers | 112 |
| Initializer bytes | 212,520 |
| Dynamic graph dimensions | none reported |

Operator inventory:

| Operator | Count |
| --- | ---: |
| `Conv` | 53 |
| `Relu` | 15 |
| `Reshape` | 12 |
| `Transpose` | 12 |
| `Sigmoid` | 6 |
| `MaxPool` | 4 |
| `Add` | 2 |
| `Resize` | 2 |

The graph declares a static `640 x 640` tensor, while the successful OpenCV
black-image smoke test configured `FaceDetectorYN` for `320 x 320`. This API
behavior must be tested with a real face and coordinate assertions. Target-side
code must not assume that the raw graph is a native fixed `320 x 320` model.

YuNet postprocessing is also outside the raw network outputs. A target port must
implement the three-scale score combination, bounding-box decoding, five-point
landmark decoding, thresholding, and NMS or reuse a verified runtime that
provides those operations.

## MobileFaceNet FER graph

| Field | Measured value |
| --- | --- |
| File | `facial_expression_recognition_mobilefacenet_2022july.onnx` |
| SHA256 | `4f61307602fc089ce20488a31d4e4614e3c9753a7d6c41578c854858b183e1a9` |
| Input | `data`, FLOAT, `[1, 3, 112, 112]` |
| Output | `label`, FLOAT, `[1, 7]` |
| Nodes | 97 |
| Initializers | 135 |
| Initializer bytes | 4,775,708 |
| Dynamic graph dimensions | none reported |

Operator inventory:

| Operator | Count |
| --- | ---: |
| `Conv` | 50 |
| `PRelu` | 33 |
| `Add` | 12 |
| `Flatten` | 1 |
| `Gemm` | 1 |

`PRelu` and `Gemm` are the first target-runtime compatibility gates. The target
also needs the five-landmark similarity transform, BGR-to-RGB conversion,
`112 x 112` affine warp, FP32 normalization, and seven-output argmax outside the
graph.

## Reproducible command

```bash
cd ~/work/openvela-contest/contest2026_420_jinyachengtianxiadiyikeai

/home/fx0xm/.venvs/velak1-yolo/bin/python \
  tools/model_audit/audit_onnx.py \
  --output docs/evidence/2026-08-22_face-model-onnx-audit.json \
  /home/fx0xm/work/model-cache/weights/face_detection_yunet_2023mar.onnx \
  /home/fx0xm/work/model-cache/weights/facial_expression_recognition_mobilefacenet_2022july.onnx
```

## Evidence artifacts

| Artifact | SHA256 |
| --- | --- |
| `tools/model_audit/audit_onnx.py` | `59b0e0978f168be8346d5f5aa0bc95d42d3d1316dff6c4bf7413ebbdf65ee4e9` |
| `docs/evidence/2026-08-22_face-model-onnx-audit.json` | `15e722e7a17f8e7826e9876ea4bbc776de8033e9fe74fa77468dbed4b1e1a5ce` |
| `docs/prep/requirements-yolo-host.txt` | `a14951fab24118e1789bfd3c9e5cd1c9daf6f2e42aff7d14adbe31854b5a3237` |

## Next action

1. Add regression tests for deterministic audit output and missing or malformed files.
2. Run one participant-authorized face image through YuNet and FER three times.
3. Record face box, five landmarks, aligned image hash, seven raw probabilities,
   chosen label, latency, and peak host memory.
4. Compare the operator inventory with the selected openvela runtime before
   writing target inference code.
