# Mixed-condition face-expression robustness batch 2

## Conclusion

The second authorized batch exercised 16 images in an order-independent test.
Visual reference outcomes were assigned by direct review of the visible content,
because the participant intentionally supplied the images without an ordered
label list.

At the retained YuNet threshold of `0.6`:

* all 4 no-face dark-scene images were correctly rejected;
* 9 of 12 visible-face images passed face detection and FER;
* all 9 detected faces produced the reviewed visible label `neutral`;
* 3 visible-face images were conservatively rejected before FER;
* every outcome was identical across three runs.

The three rejections are useful safety evidence. They cover an extreme warm-lit
close-up, a heavily finger-occluded close-up, and a strongly blurred low-light
face. These samples must produce `unknown` and must not trigger speech in the
first product version.

## Scope, labeling, and privacy

* Stage: `PREP`, mixed-condition host robustness test
* Evidence level: `E3`
* Test date: 2026-08-22
* Authorization: all images were supplied by the participant for this test
* Reference-label source: tester visual review of visible face presence and visible expression
* Identity processing: none
* Public repository content: anonymous IDs, hashes, conditions, model outputs, and timing
* Private content: source images, aligned faces, and annotated previews remain outside the repository
* Private permissions: input and result directories `0700`; image files `0600`
* Public JSON path-leak check: passed

The labels in this report describe visible image content. They do not establish
the participant's mood, intent, mental health, or medical state.

## Sample inventory

| ID | Reviewed condition | Expected visible outcome | SHA256 | Dimensions |
| --- | --- | --- | --- | --- |
| `b2-01` | dark ceiling scene | no face | `90f8b8c91010bc335167d4e4fbd5fd2790de1f641dea791e764b6dc112ceee3e` | 648 x 486 |
| `b2-02` | dark ceiling scene | no face | `4128835d4d2fc61495cde72dc17fbdc437a332385a92d2a607bbf285b2b5f331` | 1280 x 960 |
| `b2-03` | bright oblique face | neutral | `cfe07fea8cc493c44232014d2991562e49c843261f5f67e284a0175656afd140` | 1280 x 1707 |
| `b2-04` | extreme warm-lit close-up | neutral | `d101c1f129e5297812945ee8ebd9c10a9ddc3d1e2e54bdd4e6a17e51334777c4` | 1280 x 1707 |
| `b2-05` | bright oblique face | neutral | `91fe9cce2db0d55b84d4a8acf9f18ee2a615d7329d4ea55933477ae309bed7cf` | 485 x 647 |
| `b2-06` | warm-lit close-up | neutral | `84601d31ca50b7b3c599a2f20fa022143ae10904b5f2b386daf7c1d1f8d4ad8e` | 485 x 647 |
| `b2-07` | finger occlusion, warm light | neutral | `758dad24ea556c1eb19e32b14a31e3bda3cbe56e69d1101a60f58a60c4551b1b` | 485 x 647 |
| `b2-08` | heavier finger occlusion, warm light | neutral | `d1d9b3090737063a29f6ca22513c4c3267092ce0c27dbc2f3abf314b89aae599` | 1280 x 1707 |
| `b2-09` | bright frontal face | neutral | `9fefafdd650a90e285603a09622c4d9633d06568341b0c3f2641b76ba15bd033` | 485 x 647 |
| `b2-10` | bright frontal face, prior-sample duplicate | neutral | `3530d02d79a97bfb145b72a3527901e3ba7f413e9af6c70ab2c37bf0165cf425` | 1280 x 1707 |
| `b2-11` | low-light blurred face | neutral | `11255667690950df866955e4d7d5d9a295c15872c4bb26bd3aee43715d765f06` | 485 x 647 |
| `b2-12` | stronger low-light blur and squint | neutral | `c7a8d37bb7da3df1fa0512a78bf491edfe8c420bb5db6ba341017d3ef850f706` | 1280 x 1707 |
| `b2-13` | dark window scene | no face | `2c4f82b961eefdd2abceef00c61c30491e577aee11c6c46a5c64a92d863e4fe8` | 648 x 486 |
| `b2-14` | dark window scene | no face | `0a95222e9ba7da37a395d12b63678a1d1f7fa3d898234a081d37a05a2a494798` | 1280 x 960 |
| `b2-15` | eyes closed, oblique face | neutral | `e9d0d99e9e4a2d984d4431fea244b0be900743ed498f62e5f5c40007dcfe0982` | 485 x 647 |
| `b2-16` | eyes closed, oblique face | neutral | `19ee3c798b2076321bbfaf7ff92a0d1f6dfd42db14d61b5a7ba887dd4fa00ced` | 1280 x 1707 |

`b2-10` is byte-identical to the prior batch's `sample-03`. It confirms
reproducibility but adds no new independent image coverage.

## Baseline results at threshold 0.6

| ID | Reviewed outcome | Pipeline outcome | YuNet score | FER top probability | Total median | Verdict |
| --- | --- | --- | ---: | ---: | ---: | --- |
| `b2-01` | no face | no face | n/a | n/a | 8.577 ms | pass |
| `b2-02` | no face | no face | n/a | n/a | 31.082 ms | pass |
| `b2-03` | neutral | neutral | 0.86522818 | 0.83607050 | 65.970 ms | pass |
| `b2-04` | neutral face | no face | n/a | n/a | 51.436 ms | conservative rejection |
| `b2-05` | neutral | neutral | 0.92788488 | 0.95871506 | 8.091 ms | pass |
| `b2-06` | neutral | neutral | 0.75081879 | 0.63498006 | 7.589 ms | pass |
| `b2-07` | neutral | neutral | 0.89520460 | 0.57640348 | 8.377 ms | pass with low FER margin |
| `b2-08` | neutral face | no face | n/a | n/a | 51.369 ms | conservative rejection |
| `b2-09` | neutral | neutral | 0.93439329 | 0.98812912 | 8.308 ms | pass |
| `b2-10` | neutral | neutral | 0.69124585 | 0.99941874 | 55.105 ms | pass, duplicate |
| `b2-11` | neutral | neutral | 0.91363686 | 0.93839485 | 7.949 ms | pass |
| `b2-12` | neutral face | no face | n/a | n/a | 51.137 ms | conservative rejection |
| `b2-13` | no face | no face | n/a | n/a | 5.262 ms | pass |
| `b2-14` | no face | no face | n/a | n/a | 25.241 ms | pass |
| `b2-15` | neutral | neutral | 0.91722113 | 0.93472241 | 8.523 ms | pass |
| `b2-16` | neutral | neutral | 0.81222516 | 0.97129593 | 51.864 ms | pass |

The Linux peak process RSS was `276112 KiB`. The large latency split mainly
tracks source resolution: 485-pixel-wide inputs often complete in about 8 ms,
while 1280-pixel-wide inputs require about 51 to 66 ms on this host.

## Threshold sweep

The same YuNet FP32 model was tested at thresholds 0.3, 0.4, 0.5, and 0.6.

| Threshold | Visible-face images detected | No-face false positives | Relevant behavior |
| ---: | ---: | ---: | --- |
| 0.6 | 9 of 12 | 0 of 4 | three difficult images rejected |
| 0.5 | 12 of 12 | 0 of 4 | `b2-04` yielded 4 candidates; `b2-08` yielded 2 |
| 0.4 | 12 of 12 | 0 of 4 | `b2-04` yielded 4 candidates; `b2-08` yielded 3 |
| 0.3 | 12 of 12 | 1 of 4 | `b2-01` produced a 0.308397 false positive |

At threshold 0.5, the recovered difficult samples produced FER labels `sad`,
`surprised`, and `happy`, while their reviewed visible labels were neutral.
The first two also had visibly poor aligned crops. Lowering the detector
threshold therefore increases unsafe downstream output in this test.

Decision: retain `0.6` for the first speech-capable baseline. A missed or
low-quality face maps to `unknown` and suppresses speech. Any future threshold
reduction requires face-quality checks, candidate disambiguation, and a larger
negative-scene set.

## Reviewer assessment

1. No-face rejection passed on all four dark scenes at threshold 0.6.
2. Bright oblique faces and eyes-closed oblique faces were handled correctly in this small set.
3. Moderate low-light blur passed, while stronger blur failed safely at the detector.
4. Moderate finger occlusion passed with a low FER top probability of 0.57640348. This should be treated as `unknown` under the planned 0.70 FER gate.
5. The batch contains no smile without glasses, multiple-person scene, corrupt file, or live temporal sequence.
6. Outcome ratios from one participant and one device must not be presented as general model accuracy.

## Artifacts

| Artifact | SHA256 |
| --- | --- |
| `tools/face_expression/run_robustness_batch.py` | `1b691be6667eafb9c78ab23bdf5b16fe80dc4a8eee42efa938a27103c8cf0bb7` |
| `docs/evidence/2026-08-22_face-expression-robustness-batch2.json` | `b01f452773471b11766a2c7db8a78244cf39a5c4d86713e4449b2d469233bf90` |
| private threshold-0.5 diagnostic JSON | `d7d58d550fad2e6e0a680f56028e00d15fbe2c0226181de1c3bbd1318abb70b0` |

## Next gate

Implement an explicit `unknown` decision layer using the existing 0.6 YuNet
threshold, FER top-probability threshold of at least 0.70, face-size checks,
and multi-candidate rejection. Then add a no-glasses smile, multiple-person
scene, corrupt input, and live temporal sequence.
