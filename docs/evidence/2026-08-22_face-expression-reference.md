# Authorized static-image face-expression host reference

## Conclusion

The complete host pipeline passed its first authorized static-image test. YuNet
detected one face in each of three images, and MobileFaceNet FER produced the
expected visible-expression labels `neutral`, `happy`, and `neutral`. Each image
was run three times. Face boxes, landmarks, labels, and seven-class probability
vectors were identical across repeats.

This result validates the host reference path and the selected sample set only.
It does not establish population accuracy, calibration, target-board support,
or a person's internal emotional or medical state.

## Scope and privacy

* Stage: `PREP`, static-image host reference
* Evidence level: `E3`
* Test date: 2026-08-22
* Participant authorization: the participant supplied and labeled all three images for this project test
* Identity processing: none
* Public repository content: anonymous sample IDs, input hashes, numerical outputs, timings, and derived-image hashes
* Private content: source images, aligned faces, and annotated previews remain outside the repository
* Private file permissions: `0600`; private directories: `0700`
* Path-leak check: the public JSON contains no `/home/` or `/mnt/` path

The expected labels describe visible facial presentation. They are not labels
for true mood, intent, or health status.

## Inputs

| Sample | Participant label | Capture condition | SHA256 | Dimensions |
| --- | --- | --- | --- | --- |
| `sample-01` | `neutral` | glasses, no visible smile | `68ad4db81fb3d79bbcd92c6c97f763fbe486b926eaf5dfde3e1d86cc700ecd3f` | `1536 x 2048` |
| `sample-02` | `happy` | glasses, visible smile | `452e032e43b64a923cef7da46fb11716ff79df185838d0f295ed76602d513c67` | `1536 x 2048` |
| `sample-03` | `neutral` | no glasses, no visible smile | `3530d02d79a97bfb145b72a3527901e3ba7f413e9af6c70ab2c37bf0165cf425` | `1536 x 2048` |

## Configuration

| Item | Value |
| --- | --- |
| YuNet score threshold | `0.6` |
| YuNet NMS threshold | `0.3` |
| Primary-face rule | highest YuNet score |
| Alignment | five-landmark non-reflective similarity transform |
| Aligned face | `112 x 112` |
| FER preprocessing | BGR to RGB, FP32 divide by 255, subtract 0.5, divide by 0.5 |
| FER classes | angry, disgust, fearful, happy, neutral, sad, surprised |
| Reported probability | stable softmax over model output logits |
| Runs per image | 3 |

The local alignment implementation was compared with OpenCV Zoo's pinned
`FaceAlignment` reference on `sample-01`. The two aligned images were pixel
identical, with maximum and mean absolute pixel differences of `0`.

## Results

| Sample | Faces | YuNet score | Expected | Predicted | Top probability | Three-run deterministic | Total latency, median |
| --- | ---: | ---: | --- | --- | ---: | --- | ---: |
| `sample-01` | 1 | 0.72325242 | neutral | neutral | 0.99864464 | yes | 61.796 ms |
| `sample-02` | 1 | 0.69737369 | happy | happy | 0.99999747 | yes | 55.485 ms |
| `sample-03` | 1 | 0.69124585 | neutral | neutral | 0.99941874 | yes | 54.088 ms |

First-run seven-class probabilities:

| Sample | angry | disgust | fearful | happy | neutral | sad | surprised |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `sample-01` | 0.00003403 | 0.00052922 | 0.00000036 | 0.00065101 | 0.99864464 | 0.00004980 | 0.00009095 |
| `sample-02` | 0.00000008 | 0.00000160 | 0.00000007 | 0.99999747 | 0.00000048 | 0.00000021 | 0.00000010 |
| `sample-03` | 0.00001634 | 0.00009792 | 0.00000041 | 0.00022370 | 0.99941874 | 0.00023771 | 0.00000518 |

Median stage latency:

| Sample | YuNet | Alignment | FER | Total |
| --- | ---: | ---: | ---: | ---: |
| `sample-01` | 58.895 ms | 0.451 ms | 1.624 ms | 61.796 ms |
| `sample-02` | 53.463 ms | 0.367 ms | 1.660 ms | 55.485 ms |
| `sample-03` | 51.829 ms | 0.461 ms | 1.581 ms | 54.088 ms |

Peak process RSS reported by Linux was `269028 KiB`. Models were loaded once
before all nine inferences. The first run includes normal runtime warm-up, so
the three-run median is retained as the initial host reference.

## Reviewer assessment

1. The eyeglasses did not prevent the initial three-image pipeline from separating a visible smile from the two no-smile samples.
2. The three samples come from one participant in one environment. A `3/3` match is a pipeline check and cannot be reported as model accuracy.
3. YuNet scores of 0.691 to 0.723 clear the 0.6 threshold with limited margin. Lighting, head pose, distance, blur, or stronger reflections may produce misses.
4. FER softmax values are very high, but they are model-derived scores and have not been calibrated on this participant or camera.
5. A single image must not trigger speech in the final product. The planned multi-frame stability, duration, and cooldown gates remain mandatory.
6. The current set lacks no-glasses smiling, side-face, low-light, blur, occlusion, multiple-person, and no-face controls.

## Artifacts

| Artifact | SHA256 |
| --- | --- |
| `tools/face_expression/run_reference.py` | `3ed8144756eb1890c4930698b6bee68e0658b89928a61ee82e562500eed82e90` |
| `docs/evidence/2026-08-22_face-expression-reference.json` | `b9618f6d15b7adde9acfa2d446cd5171b1bca9195c14b6ea742d93110ef2c5ad` |
| `sample-01_aligned.jpg`, private | `1e878c6baa71d98d41c6064ff7a4e620784820fb1736b76af47b9ce3f4e0ae52` |
| `sample-02_aligned.jpg`, private | `361fb61d544c884ca6e1889beb612d66f5e301c69aa44ebfb0b9edde6701807c` |
| `sample-03_aligned.jpg`, private | `882a6691fb2b7ccff4e997c0e94e6b406e3429d6bf1109728505b7cfc6d32aa0` |

## Reproduction pattern

```bash
cd ~/work/openvela-contest/contest2026_420_jinyachengtianxiadiyikeai

~/.venvs/velak1-yolo/bin/python \
  tools/face_expression/run_reference.py \
  --yunet ~/work/model-cache/weights/face_detection_yunet_2023mar.onnx \
  --fer ~/work/model-cache/weights/facial_expression_recognition_mobilefacenet_2022july.onnx \
  --output docs/evidence/2026-08-22_face-expression-reference.json \
  --private-output ~/work/model-cache/private-face-results \
  --runs 3 \
  --sample <anonymous-id> <expected-label> <condition> <private-input-path>
```

## Sources

* OpenCV, OpenCV Zoo, `face_detection_yunet`, pinned revision `47534e27c9851bb1128ccc0102f1145e27f23f98`, accessed 2026-08-22: https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet
* OpenCV, OpenCV Zoo, `facial_expression_recognition`, pinned revision `47534e27c9851bb1128ccc0102f1145e27f23f98`, accessed 2026-08-22: https://github.com/opencv/opencv_zoo/tree/main/models/facial_expression_recognition
* Jiang et al., 2021, "Progressive Teacher: Boosting Facial Expression Recognition by A Semi-Supervised Progressive Teacher", IEEE International Conference on Computer Vision, DOI: 10.1109/ICCV48922.2021.00366.

## Next gate

Add controlled no-glasses smiling, side-face, low-light, blur, occlusion,
multiple-person, and no-face samples. Then implement host-camera temporal
filtering before any speech action is enabled.
