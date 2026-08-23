# Expression threshold calibration

> Date: 2026-08-23
> Stage: PREP
> Verdict: PASS FOR TEST OPENING

## Conclusion

Per-class selective confidence thresholds were calibrated on the 76-image
V_Expression validation split. The selected checkpoint and dataset manifest were
already frozen. The test split was not read during calibration.

## Frozen policy

The target selective precision was 0.90 with at least three accepted validation
predictions. A class is accepted only when it is the argmax output and its
softmax confidence is at least the recorded threshold.

| Class | Enabled | Threshold | Accepted | Correct | Validation selective precision |
| --- | --- | ---: | ---: | ---: | ---: |
| happy | yes | 0.59691268 | 15 | 14 | 0.933333 |
| angry | yes | 0.34760669 | 12 | 11 | 0.916667 |
| sad | yes | 0.63682181 | 4 | 4 | 1.000000 |
| neutral | no | n/a | 0 | 0 | n/a |

Neutral did not satisfy the precision and minimum-count requirements at any
threshold. It is therefore mapped to `unknown-and-silent` in this frozen test
policy. Neutral idle chat remains disabled until independent evidence supports it.

## Frozen inputs

* Checkpoint SHA256: `9c52fa4de37f1135c0ec540b77d9a491b5283543032cd26b039018d1d4ad3011`
* Dataset manifest SHA256: `08a156ecae89d473fad5d1a9e64e9470be3e21fe35e9bca6f7dd1164f5c18243`
* Threshold file: `models/expression-mobilenetv3-small/thresholds.json`
* Threshold file SHA256: `df78a51305079efb4a516c60b18601f803988e3d10538dd9b4fb4eb3f6c4aa3d`
* Calibration device: NVIDIA GeForce RTX 4060 Laptop GPU

## Test-opening rule

The threshold file must be committed before the 76-image test split is opened.
The formal test result may be reported, but it must not be used to change this
checkpoint or these thresholds. A later model requires a new development split
or a new independently held-out dataset.
