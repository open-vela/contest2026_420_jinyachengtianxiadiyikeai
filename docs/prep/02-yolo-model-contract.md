# First object-detection model contract

> Audit date: 2026-08-22
> Stage: PREP
> Model route: YOLOX Nano primary compliance candidate, YOLO11n comparison candidate, final selection open
> Model asset status: not created

> Route update: the first-version product path changed to YuNet face detection plus MobileFaceNet facial-expression classification. This YOLO contract is retained for later multi-person, long-range, and general-object extensions. The active first-version plan is `docs/prep/03-facial-expression-interaction-plan.md`.

## Frozen first-version interface

| Field | First-version contract | Verification |
| --- | --- | --- |
| Model family | TBD after comparing YOLOX Nano and YOLO11n | Pin implementation, revision, architecture, code license, and weight terms |
| Host runtime | PyTorch training and static ONNX export candidate | Reproduce training, export, ONNX validation, and reference inference |
| Target runtime | TBD after exported-graph operator audit | Select only an Apache-compatible openvela runtime or an organizer-approved exception |
| Input size | `320 x 320` | Match `cfg`, preprocessing, and reference runner |
| Input layout | RGB, three channels | Fixed color-pattern test |
| Numeric format | FP32 | Compare Python and C input tensors |
| Class count | One to three | Check the training configuration, exported output channels, labels, and decoder |
| Weight origin | Trained by the participant | Preserve training configuration, logs, data sources, and hashes |
| Export | Static ONNX, batch 1, fixed `320 x 320`, NMS outside graph | Pin opset and inspect every node and tensor |
| Output | Raw detector tensor, exact shape frozen from the selected exported graph | Record tensor layout, box decoding, class scores, and prediction count |
| Initial score threshold | `0.25` | Tune only from recorded validation results |
| Initial NMS IoU | `0.45` | Compare Python and target postprocessing |
| First input asset | RAW or simple BMP | Keep image decoding outside the first inference uncertainty |
| First output | Class, confidence, and pixel box over serial or text log | Compare against a machine-readable host reference |

Both current candidates use anchor-free detection designs. The exact raw output layout must be taken from the selected exported graph and verified with one synthetic tensor test before target-side postprocessing is written.

## Selection rationale and license gate

Current evaluation order for this project:

1. `YOLOX Nano`, primary compliance candidate. The official project reports 0.91 million parameters, 1.08 GFLOPs, and 25.8 COCO box mAP at 416 input. Its source repository uses Apache License 2.0. Official release-weight terms and training-data lineage still require a separate record.
2. `YOLO11n`, higher-accuracy comparison candidate. Ultralytics reports 2.6 million parameters, 6.5 billion FLOPs, and 39.5 COCO box mAP at 640 input.
3. `YOLOv8n`, ecosystem comparison fallback. Ultralytics reports 3.2 million parameters, 8.7 billion FLOPs, and 37.3 COCO box mAP at 640 input.
4. `YOLOv10n`, research fallback. The official paper uses NMS-free end-to-end detection, which can reduce postprocessing but may introduce a harder target graph for a constrained openvela runtime.

The contest repository is required to use Apache License 2.0. Ultralytics states that its YOLO code, architectures, training pipelines, pretrained models, and trained or fine-tuned models are covered by AGPL-3.0 unless an Enterprise license is obtained. The official THU-MIG YOLOv10 repository is also AGPL-3.0.

Therefore `YOLO11n` is a comparison candidate and is not yet approved for formal submission. Do not copy Ultralytics or THU-MIG code, pretrained weights, exported models, or generated training assets into the Apache-2.0 contest repository until one of these gates closes:

1. The organizer grants a documented license exception for the selected model assets and training toolchain.
2. A separately licensed implementation and model-production route is identified and reviewed.
3. An Enterprise license covering the project is obtained and its redistribution terms are compatible with the contest submission.

## Unresolved fields

| Field | Current value | Closure action |
| --- | --- | --- |
| Detection classes | TBD, one to three classes | User selects the target event and available licensed data |
| Dataset | TBD | Record source URL, owner, version, image license, and annotation license |
| Training framework and revision | TBD, YOLOX Nano and YOLO11n comparison planned | Pin each evaluated framework and its license before installation or asset generation |
| Initial weights | TBD | Verify each checkpoint independently; do not infer weight terms only from a source-code license |
| Export opset and node list | TBD | Export fixed-shape ONNX and archive operator inventory |
| Normalization | TBD from the selected implementation | Compare reference preprocessing with target input |
| Letterbox policy | TBD | Freeze resize, padding color, and coordinate mapping |
| Host reference runner | TBD | Pin implementation and emit JSON results |
| Test images | TBD | Use three to ten licensed fixed images with SHA256 |
| Accuracy target | TBD | Define after class and dataset selection |
| Memory budget | TBD | Measure model, workspace, input, outputs, and peak heap |
| Latency target | Record-only for first version | Report warm-up, sample count, median, and worst value |

## Required model package

```text
models/<model-id>/
├── model.yaml
├── model-source-checkpoint
├── model.onnx
├── classes.txt
├── train_config.yaml
├── export_config.yaml
├── operator_inventory.json
├── dataset_sources.md
├── metrics.json
├── sha256sums.txt
└── samples/
    ├── inputs/
    └── expected/
```

Do not add large weights until the Git LFS endpoint has passed upload, clean clone, and hash verification.

## Host reference-result contract

Each fixed input produces one JSON file:

```json
{
  "model_id": "TBD",
  "model_sha256": "TBD",
  "image_sha256": "TBD",
  "input_size": [320, 320],
  "color_order": "RGB",
  "score_threshold": 0.25,
  "nms_iou": 0.45,
  "detections": [
    {
      "class_id": 0,
      "class_name": "TBD",
      "confidence": 0.0,
      "box_xyxy_pixels": [0, 0, 0, 0]
    }
  ]
}
```

Placeholder values make the model gate `BLOCKED`. Replace them only with generated measurements.

## Reproducibility gate

A model package passes the host gate when:

1. Source, training data, annotations, and initialization licenses are recorded.
2. Model, configuration, labels, anchors, inputs, and expected outputs have SHA256 values.
3. The same model and fixed images run three times with results inside a documented tolerance.
4. Preprocessing, output decoding, threshold, and external NMS are fully specified.
5. Unsupported input and missing-file behavior are recorded.
6. Model size and host peak memory are recorded.

## Runtime status

| Runtime | Current evidence | Decision |
| --- | --- | --- |
| YOLOX Nano host candidate | No package installed and no model asset created | Verify official weight terms, then create an isolated host environment |
| YOLO11n host candidate | No package installed and no model asset created | License decision required before installation |
| Static ONNX export | Both candidate projects document ONNX export, but no project graph exists | Export only after the applicable license gate closes |
| Target inference runtime | No confirmed openvela ONNX runtime or YOLOX or YOLO11 backend | Operator audit and runtime selection required |
| TFLM | Official `sim:tflm` currently fails in libc++ with `gnu++20`; current tool resolver has eight basic operators | Possible conversion target only after graph audit |
| Darknet | Host simulator build evidence exists, but Darknet does not provide a YOLO11 runtime | Historical baseline evidence only |
| K1 IME or RVV backend | No verified openvela backend or conversion chain | Advanced only |

## Evidence boundaries

1. A successful simulator build does not prove model inference.
2. Host inference does not prove K1 execution.
3. K1 chip AI capability does not prove the openvela backend uses IME.
4. Camera input cannot replace the fixed static-image baseline.
5. Dataset, training code, architecture, pretrained weights, participant-trained weights, and export tools require separate license records.

## Next actions

1. Verify official YOLOX Nano checkpoint terms and record the source URL, version, and SHA256.
2. Ask the organizer whether an AGPL-trained YOLO11 model may be included in an Apache-2.0 contest repository and final firmware if the comparison advances toward submission.
3. Select the first classes and dataset sources.
4. Freeze the licensed training implementation and revision.
5. Create the empty model package with an explicit model ID.
6. Train the first model, export a fixed-shape ONNX graph, and archive its operator inventory.
7. Generate three-run host reference results and hashes.
