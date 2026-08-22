# YOLO Python host environment

## Conclusion

An isolated Python environment for YOLO host preprocessing, asset inspection, reference-result generation, and tests was created and passed a functional smoke test.

## Scope and stage

- Stage: `PREP`
- Evidence level: `E3`
- Scope: `MEASURED`
- Verdict: `PASS`

This verdict covers the host Python environment only. It does not cover training, model inference, openvela integration, or K1 board execution.

## Inputs

- Date: `2026-08-22`, Asia/Shanghai
- Author: `fxoxm`
- Host: Ubuntu 22.04.5 LTS under WSL2
- Base Python: `3.10.12`
- Environment: `/home/fx0xm/.venvs/velak1-yolo`
- Repository: `/home/fx0xm/work/openvela-contest/contest2026_420_jinyachengtianxiadiyikeai`
- Branch: `feat/k1-bringup`
- Base commit: `8eb3ebf873b020ff4fdcc5a4864164f3bb43fc82`
- Disk usage after installation: `274M`

## Sources

- Python Software Foundation, Python 3 `venv` documentation, https://docs.python.org/3/library/venv.html, accessed 2026-08-22
- PyPI packages resolved by pip for Python 3.10 on x86-64 Linux, accessed 2026-08-22
- Project model contract at `docs/prep/02-yolo-model-contract.md`

## Commands

```bash
python3 -m venv /home/fx0xm/.venvs/velak1-yolo
/home/fx0xm/.venvs/velak1-yolo/bin/python -m pip install --upgrade pip setuptools wheel
/home/fx0xm/.venvs/velak1-yolo/bin/python -m pip install numpy pillow opencv-python-headless pyyaml pytest
/home/fx0xm/.venvs/velak1-yolo/bin/python -m pip freeze --all
du -sh /home/fx0xm/.venvs/velak1-yolo
```

Activation:

```bash
source /home/fx0xm/.venvs/velak1-yolo/bin/activate
python --version
```

Exit:

```bash
deactivate
```

Recreate from the repository lock file:

```bash
python3 -m venv /home/fx0xm/.venvs/velak1-yolo
/home/fx0xm/.venvs/velak1-yolo/bin/python -m pip install \
  -r docs/prep/requirements-yolo-host.txt
```

## Expected behavior

The environment uses its own Python prefix, imports NumPy, OpenCV, Pillow, PyYAML, and pytest, resizes an RGB array to `320 x 320`, and parses the frozen input specification from YAML.

## Failure criteria

- Python executable or prefix resolves outside the virtual environment.
- Any required import fails.
- OpenCV resize returns the wrong shape or data type.
- YAML parsing changes the input dimensions or RGB field.
- Installed versions cannot be recorded.

## Observed behavior

The executable was `/home/fx0xm/.venvs/velak1-yolo/bin/python`, the environment prefix was `/home/fx0xm/.venvs/velak1-yolo`, and the base prefix was `/usr`.

The functional test returned:

```json
{"dtype":"uint8","numpy":"2.2.6","opencv":"5.0.0","pillow":"12.3.0","pytest":"9.1.1","python":"3.10.12","pyyaml":"6.0.3","resize_shape":[320,320,3],"yaml":{"color":"RGB","input":[320,320]}}
```

Installed direct-purpose packages:

| Package | Version | Purpose |
| --- | --- | --- |
| NumPy | 2.2.6 | Tensor and numerical reference operations |
| OpenCV headless | 5.0.0.93 | Resize, color conversion, and image inspection without GUI dependencies |
| Pillow | 12.3.0 | Image loading and simple asset checks |
| PyYAML | 6.0.3 | Training and model configuration records |
| pytest | 9.1.1 | Host preprocessing and postprocessing regression tests |
| ONNX | 1.22.0 | Static graph validation, shape inference, and operator inventory |
| protobuf | 7.36.0 | ONNX protobuf dependency |
| ml_dtypes | 0.6.0 | ONNX numeric type dependency |

PyTorch, Ultralytics, CUDA Python packages, and training frameworks remain deferred. ONNX 1.22.0 was later added for read-only graph inspection after the application route changed to YuNet face detection plus MobileFaceNet facial-expression classification. The environment size increased from 274 MiB to 363 MiB.

## Artifacts and hashes

| Artifact | Purpose | Size | SHA256 |
| --- | --- | ---: | --- |
| `docs/prep/requirements-yolo-host.txt` | Reproducible host dependency lock after ONNX audit support | 306 | `a14951fab24118e1789bfd3c9e5cd1c9daf6f2e42aff7d14adbe31854b5a3237` |

## Verdict

**Verdict:** `PASS`

## Open risks

- Latest PyPI resolution is reproducible only while the exact lock file and compatible wheels remain available.
- The environment has no installed training framework because the first task is reference inference and target-runtime auditing.
- No model, dataset, licensed test image, or host inference result exists yet.
- OpenCV 5 is new and must be covered by preprocessing regression tests before model results are frozen.

## Next action

Select the first detection classes and licensed dataset, then add a model package and three-run host reference results under the contract in `docs/prep/02-yolo-model-contract.md`.
