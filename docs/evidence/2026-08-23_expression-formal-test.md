# V_Expression frozen-model formal test

> Date: 2026-08-23
> Stage: PREP
> Verdict: FAIL FOR SPEECH RELEASE

## Conclusion

The 76-image V_Expression test split was opened once after checkpoint commit
`ea492ee` and threshold-freeze commit `a2f5e00`. Raw macro F1 reached 0.605493,
but angry recall and the frozen selective precision of happy and angry failed the
release targets. The model must not trigger expression-specific speech.

## Frozen inputs

* Checkpoint SHA256: `9c52fa4de37f1135c0ec540b77d9a491b5283543032cd26b039018d1d4ad3011`
* Dataset manifest SHA256: `08a156ecae89d473fad5d1a9e64e9470be3e21fe35e9bca6f7dd1164f5c18243`
* Threshold file SHA256: `df78a51305079efb4a516c60b18601f803988e3d10538dd9b4fb4eb3f6c4aa3d`
* Test images: 76, with 19 images per class
* Device: NVIDIA GeForce RTX 4060 Laptop GPU

## Raw argmax result

| Class | Precision | Recall | F1 |
| --- | ---: | ---: | ---: |
| happy | 0.714286 | 0.789474 | 0.750000 |
| angry | 0.714286 | 0.263158 | 0.384615 |
| sad | 0.900000 | 0.473684 | 0.620690 |
| neutral | 0.500000 | 1.000000 | 0.666667 |

Overall accuracy was 0.631579 and macro F1 was 0.605493. The model frequently
mapped angry and sad images to neutral. This is a controlled-dataset test and
does not establish camera-domain performance.

## Frozen selective policy result

| Class | Threshold | Accepted | Correct | Test selective precision |
| --- | ---: | ---: | ---: | ---: |
| happy | 0.59691268 | 18 | 14 | 0.777778 |
| angry | 0.34760669 | 7 | 5 | 0.714286 |
| sad | 0.63682181 | 1 | 1 | 1.000000 |
| neutral | disabled | 0 | 0 | n/a |

The policy accepted 26 of 76 images, giving coverage 0.342105. Happy and angry
failed the 0.90 selective-precision target. Sad accepted only one image, which is
insufficient evidence for deployment despite perfect precision on that sample.

## Decision

1. Preserve the checkpoint, threshold file, and formal result unchanged.
2. Do not use this test split for model selection, threshold changes, or further
   training decisions.
3. Keep all expression-specific speech actions disabled for this model.
4. A replacement model needs a new development protocol and an independent
   final holdout. The opened test set may remain a historical comparison only.

Raw machine-readable evidence is stored in
`docs/evidence/2026-08-23_expression-mobilenetv3-vexpression-formal-test.json`.
