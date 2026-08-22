# VelaK1 EdgeVision current PREP status

> Audit date: 2026-08-22
> Project: VelaK1 EdgeVision
> Board: SpacemiT K1 MUSE Pi Pro
> Stage: PREP
> Current verdict: BLOCKED

## Scope

The project targets a new openvela hardware port for K1 MUSE Pi Pro plus a board-side modern object-detection demonstration. YOLOX Nano is the primary license-oriented candidate and YOLO11n is the higher-accuracy comparison candidate. Both remain subject to model-asset license and target-runtime gates. USB camera input is planned after the static-image baseline. K1 IME acceleration, MIPI CSI, ISP, and device-side Agent Skills are optional advanced work.

## Repository identity

| Item | Verified value |
| --- | --- |
| Official repository | `open-vela/contest2026_420_jinyachengtianxiadiyikeai` |
| Personal fork | `fxoxm/contest2026_420_jinyachengtianxiadiyikeai` |
| Local branch | `feat/k1-bringup` |
| Base commit at package creation | `8eb3ebf873b020ff4fdcc5a4864164f3bb43fc82` |
| openvela workspace | `/home/fx0xm/work/openvela-contest` |
| Manifest project count | 249 |
| Development distribution | Ubuntu 22.04.5 LTS under WSL2 |
| Git identity | `fxoxm`, configured contest email verified locally |

## Verified PREP facts

1. Ubuntu 22.04 development dependencies, Repo, Git LFS, CMake, Ninja, Python 3.10, bubblewrap, minicom, and picocom are available.
2. The openvela workspace has 249 manifest projects. A fresh `repo manifest -r` export reproduced the archived pinned-manifest SHA256 `22bc7e281120327b792721eef0635a2b9a3def75c1db49fddde4eda299b2e361`. The active entry file `.repo/manifest.xml` has SHA256 `59c8e23b5002f610fb42617908b44c4bd069a575473223b45480b009fe2199df`; this file selects manifest sources and is not the revision-pinned export.
3. The official Goldfish ARM64 CMake baseline built successfully in WSL2. After installing `libpulse0`, a recorded retry entered the genuine `goldfish-armv8a-ap>` NSH prompt and completed the minimum command set. A later clean rebuild completed 3,950 steps with exit code zero, and the clean runtime reported NuttX revision `dd92bcf4257` without the historical `-dirty` suffix.
4. Darknet sources were compiled into `apps/libapps.a`; after installing `libunwind-dev`, the complete simulator image linked successfully. Goldfish runtime execution is now verified, while Darknet model inference remains unverified.
5. No Darknet or YOLO NSH command exists yet. Model loading and static-image inference have not been demonstrated.
6. The official `sim:tflm` build currently fails in the libc++ and `gnu++20` path. TFLM remains a secondary route.
7. The AI Coding collector, Codex Stop Hook, official validator, and manual log-review workflow have passed.
8. The development Skill `k1-bringup-check` passed structural checks and a real read-only PREP audit.
9. Official K1 source snapshots are pinned. The current openvela `vendor_SpacemiT` K1 directory contains documentation only and has no buildable BSP.
10. The isolated YOLO host environment at `/home/fx0xm/.venvs/velak1-yolo` passed import, `320 x 320 RGB` resize, YAML parsing, and prefix-isolation tests.
11. The official openvela CLA status query returned `EMAIL_SIGNED` for the configured contest Git email.
12. Goldfish manual network configuration reached QEMU gateway `10.0.2.2` and public IPv4 address `8.8.8.8` with zero packet loss. DNS resolution through the current WSL and VPN path remains unresolved.

## Current blockers

| Gate | Blocker | Required closure evidence |
| --- | --- | --- |
| Board identity | Board hardware revision is unknown | Board label, order information, or official board document |
| Boot ownership | Execution cluster, boot owner, privilege level, loader, image format, load address, and entry are not confirmed | Organizer guidance plus original boot log |
| Board electrical data | Schematic, debug connector voltage, and 40-pin electrical mapping are unavailable | Official schematic or board design package |
| Runtime memory | Advertised 8 GB has no physical-board evidence | Runtime DTB, U-Boot `bdinfo`, memory map, and tests |
| Model assets | Trained weights, labels, licensed test images, and host reference output do not exist yet | Completed model package with licenses and SHA256 |
| Model license | Official YOLO11 code and models use AGPL-3.0 while the contest repository requires Apache-2.0 | Organizer-approved exception, compatible separate license route, or Enterprise terms reviewed for submission |
| Native validation | Official documentation excludes WSL as the final validation environment | Rebuild and rerun on native Ubuntu 22.04 before submission |
| Simulator automatic network initialization | Goldfish recognizes `eth0`, but the interface remains down at startup and does not receive the configured static address automatically | Trace late VirtIO registration and the one-shot network initialization path |
| Simulator DNS | Manual IPv4 configuration reaches the gateway and public IPv4, while `nslookup` times out through the current WSL and VPN DNS path | Add a bounded DNS test only if simulator name resolution becomes necessary |

## Stage decisions

1. Keep final model selection open. Evaluate YOLOX Nano first as the Apache-2.0 code candidate, while separately verifying official weight terms. Keep YOLO11n as a comparison candidate whose formal use is blocked until its license route is compatible with the contest requirement.
2. Freeze the first input at `320 x 320 RGB`, FP32, with one to three classes.
3. Start with a fixed static image, then add USB UVC camera input.
4. Export a fixed-shape graph and select the target runtime only after a complete operator audit.
5. Keep IME, RVV optimization, MIPI CSI, ISP, and device-side Agent Skill as optional advanced work.
6. Do not claim K1 runtime, 2 TOPS use, or board stability before physical evidence exists.

## Evidence pointers

| Evidence | Path |
| --- | --- |
| Skill validation | `docs/evidence/2026-08-22_k1-bringup-check-skill-validation.md` |
| K1 source matrix | `docs/prep/01-k1-source-matrix.md` |
| YOLO model contract | `docs/prep/02-yolo-model-contract.md` |
| YOLO Python environment | `docs/evidence/2026-08-22_yolo-python-environment.md` |
| CLA status check | `docs/evidence/2026-08-22_cla-status-check.md` |
| Goldfish build and launch attempt | `docs/evidence/2026-08-22_goldfish-build-and-launch-attempt.md` |
| AI Coding logs | `logs/fxoxm/` |
| Second read-only PREP audit | `docs/evidence/2026-08-22_prep-audit-after-localization.md` |

## Next smallest actions

1. Verify the redistribution terms for the selected YOLOX Nano release weights and preserve the official source URL and hash.
2. Ask the organizer to confirm whether an AGPL-trained YOLO11 model can be used in the Apache-2.0 contest repository and firmware if YOLO11 remains under consideration.
3. Choose the first detection classes and licensed data sources.
4. Create the first model package skeleton and host reference-result format after the license route is approved.
5. Obtain the board schematic and organizer answers for the K1 boot boundary.
6. Record the first pull request `cla/signature` check when that pull request is created.
7. Keep the verified Goldfish baseline pinned at clean-build evidence commit `a531f9c`; defer further simulator DNS work unless model or package retrieval inside NSH requires it.

## Verdict

`BLOCKED` for advancing from PREP to BOOT. Host setup and source research are usable, while the board boot contract and first model asset package remain open.
