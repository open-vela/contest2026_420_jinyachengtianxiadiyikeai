# OpenCV Zoo face and expression model source audit

## Conclusion

The official OpenCV Zoo source was pinned and the YuNet and MobileFaceNet FER
model contracts were recorded. The GitHub Git LFS endpoint refused object
downloads because the upstream repository had exceeded its LFS budget. The two
FP32 ONNX files were then downloaded from the official OpenCV Hugging Face
organization. Both downloaded SHA256 values match the pinned Git LFS object
hashes, and both models passed an OpenCV 5 host-load smoke test.

## Scope and verdict

* Stage: `PREP`
* Scope: source, license declaration, and Git LFS pointer audit
* Evidence level: `E2`
* Verdict: `PASS` for source, weight integrity, and host loading
* Face-expression inference: not yet performed because no authorized face image is available

## Pinned source

| Field | Value |
| --- | --- |
| Repository | `https://github.com/opencv/opencv_zoo` |
| Revision | `47534e27c9851bb1128ccc0102f1145e27f23f98` |
| Local cache | `/home/fx0xm/work/model-cache/opencv_zoo` |
| Cache size without LFS objects | approximately `536 KiB` |
| Sparse directories | `models/face_detection_yunet`, `models/facial_expression_recognition` |

The caches are outside the personal contest repository and the WSL distribution
is stored on the user's F drive. They are not contest submission artifacts.

## License evidence

* YuNet `README.md` states that all files in its directory use the included MIT
  License. The license file SHA256 is
  `c83b8120c50ccbd4c4f96edf53141bdd566ebb8f8e9227e415326aa1b1aba958`.
* The facial-expression `README.md` states that all files in its directory use
  Apache License 2.0. At the pinned revision, its Markdown link points to a
  directory-local `LICENSE` path that is absent from the Git tree. The repository
  root contains the Apache 2.0 license with SHA256
  `c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4`.
  This packaging inconsistency is recorded and must remain visible in the final
  third-party notice review.

## Model pointers

| Model | Git LFS SHA256 | Expected size |
| --- | --- | ---: |
| `face_detection_yunet_2026may.onnx` | `ebafce4e3c118d6554634be5c27ab333b4c047a9a8c3faf1d7cf93101c22f0f0` | 229,738 bytes |
| `face_detection_yunet_2023mar.onnx` | `8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4` | 232,589 bytes |
| `facial_expression_recognition_mobilefacenet_2022july.onnx` | `4f61307602fc089ce20488a31d4e4614e3c9753a7d6c41578c854858b183e1a9` | 4,791,892 bytes |
| `facial_expression_recognition_mobilefacenet_2022july_int8.onnx` | `f0d7093aff10e2638c734c5f18a6a7eabd2b9239b20bdb9b8090865a6f69a1ed` | 1,364,007 bytes |

The hashes above come from version-pinned Git LFS pointer contents at the pinned Git
revision. A later download must be hashed independently and compared byte for
byte before the model status changes to verified.

## Interface evidence

The pinned OpenCV Zoo implementation uses YuNet through
`cv.FaceDetectorYN.create()` and returns face boxes plus five landmarks. The FER
implementation aligns those landmarks to a `112 x 112` template, converts BGR
to RGB, scales pixels by `1/255`, applies `(x - 0.5) / 0.5`, and forwards input
name `data`. It maps output name `label` to seven labels in this order:

```text
angry, disgust, fearful, happy, neutral, sad, surprised
```

## Failed download evidence

GitHub returned:

```text
This repository exceeded its LFS budget.
```

The local repository was then configured with Git LFS smudge disabled. No ONNX
weight or example image was downloaded from GitHub during that attempt.

## Official mirror download and integrity result

| Model | Official distribution | Downloaded SHA256 | Result |
| --- | --- | --- | --- |
| YuNet 2023mar FP32 | `https://huggingface.co/opencv/face_detection_yunet` | `8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4` | matches pointer |
| MobileFaceNet FER FP32 | `https://huggingface.co/opencv/facial_expression_recognition` | `4f61307602fc089ce20488a31d4e4614e3c9753a7d6c41578c854858b183e1a9` | matches pointer |

The verified files are stored under `/home/fx0xm/work/model-cache/weights/`.

## Host-load smoke test

The existing isolated host environment used Python 3.10.12 and OpenCV 5.0.0.
Observed result:

```json
{"blank_detect_return":1,"blank_face_count":0,"fer_layer_count":54,"fer_loaded":true,"fer_output_names":["label"],"opencv":"5.0.0","yunet_loaded":true}
```

YuNet loaded and returned zero faces for a synthetic black `320 x 320` image.
The FER graph loaded with 54 layers and unconnected output name `label`. OpenCV
printed a warning that target acceleration is not supported by its new graph
engine. This does not invalidate the successful default CPU load test.

## Next action

1. Install only the host ONNX inspection dependency required for graph audit.
2. Audit input, output, operators, initializers, and dynamic dimensions.
3. Run a participant-authorized face image through the complete two-model path.
4. Add formal third-party attribution before any verified weight is copied into
   the contest repository.
