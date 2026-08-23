# MUTFER2024 source and external holdout audit

> Date: 2026-08-23
> Stage: PREP
> Verdict: PASS for a closed external holdout, identity isolation unproven

## Source

| Field | Verified value |
| --- | --- |
| Dataset | MUTFER2024 |
| Authors | Rogerant Tshibangu and Jules Tapamo |
| Version | 2 |
| DOI | `10.17632/vxtwysdsjw.2` |
| Published | 2025-04-02 |
| License | CC BY 4.0 |
| Official claimed size | 13,032 images across seven classes |
| Selected classes | `angry`, `happy`, `neutral`, `sad` |

The official Mendeley snapshot describes South African participants photographed under uncontrolled lighting, background, and accessory conditions. The public folder API exposed at least 1,000 files for each selected class during this audit. The API response appears capped at 1,000 entries per folder, so this value is recorded as an API-visible lower bound rather than the complete class size.

## Prepared holdout

| Check | Result |
| --- | ---: |
| Selection seed | `20260823` |
| Images per class | 72 |
| Total images | 288 |
| Total bytes | 25,872,952 |
| Width range | 73 to 3,000 pixels |
| Height range | 73 to 4,000 pixels |
| Exact SHA256 duplicates | 0 |
| Images passing hash and decode checks | 288 |
| Manifest SHA256 | `06f1c98dda0f86bd75cf5b47576bc1cf7cecd75eab523bd4dc85068c29276dc3` |

The first deterministic sample exposed two duplicate payload hashes, including one payload present under conflicting angry and sad labels. The sampler was corrected to exclude duplicate content globally, its unit test was extended, and the generated MUTFER cache was rebuilt. The final manifest contains no repeated SHA256 payload.

A separate non-model dHash audit found three pairs at Hamming distance 4 or less. These pairs remain in the frozen sample and must be disclosed as a small near-duplicate risk. Changing the sample after looking at future model results is prohibited.

## Closed-test controls

1. No expression model was run on these images during preparation.
2. No accuracy, class probability, confusion matrix, or threshold result exists for this holdout yet.
3. The manifest marks every file as `external-final-test-closed` and sets `development_use_forbidden` to true.
4. The files remain outside Git at `/home/fx0xm/work/model-cache/public-datasets/mutfer2024/external-final-test`.
5. The Git repository stores the downloader, its tests, source metadata, file hashes, dimensions, labels, and official download URLs.

## Limitation

Public filenames provide category and timestamp but no participant identifier. This audit cannot establish identity-disjoint sampling inside MUTFER2024. The entire MUTFER sample is isolated from development, which prevents direct train-to-test image leakage. Identity independence within the external test and effective sample independence remain unproven.

## Evidence

```text
tools/face_expression/prepare_mutfer_holdout.py
tests/host/test_prepare_mutfer_holdout.py
docs/evidence/2026-08-23_mutfer2024-external-holdout-manifest.json
docs/prep/06-expression-replacement-protocol.md
```
