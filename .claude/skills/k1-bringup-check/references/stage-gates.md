# K1 Bring-up Stage Gates

Use one primary stage per task. Treat every unchecked required item as an open gate.

## PREP

Purpose: prepare a reproducible host, source tree, evidence chain, and model baseline before the board arrives.

Required inputs:

- Ubuntu 22.04 development environment;
- openvela contest branch and personal repository;
- Git identity, Fork remote, feature branch, and CLA plan;
- official K1 data and board sources with pinned revisions;
- AI Coding log collector and at least one test session;
- selected inference candidates and licensed test assets.

Checks:

1. Record OS, kernel, CPU, memory, disk, compiler, CMake, Ninja, Python, Git, Repo, and Git LFS versions.
2. Record manifest revision and project count.
3. Build and run an official simulator baseline when supported.
4. Validate AI Coding logs with the official validator.
5. Build a source matrix for boot, memory, UART, interrupt, timer, clock, reset, pinmux, and intended peripherals.
6. Define YOLO input shape, color order, quantization, labels, operator compatibility, expected output, and host reference result.

Pass criteria:

- environment check has no unexplained failures;
- source and build revisions are pinned;
- one official baseline build is reproducible;
- one AI Coding session is collected and validated;
- unresolved K1 boot facts are listed as blockers;
- model and test assets have clear licenses and hashes.

PREP cannot prove K1 runtime behavior.

## BOOT

Purpose: reach a stable openvela NSH prompt on the physical K1 MUSE Pi Pro.

Required inputs:

- confirmed execution core and boot owner;
- load address, entry address, memory reservation, image format, and loading method;
- clock, reset, UART, interrupt controller, and timer sources;
- board schematic or official debug connector information;
- recovery image and a documented rollback path.

Implementation order:

1. startup entry and linker memory layout;
2. minimum clock and reset control;
3. early UART;
4. interrupt controller;
5. system timer and tick;
6. heap and memory regions;
7. NSH and minimum file system;
8. exception and reset diagnostics.

Pass criteria:

- three cold boots reach the same NSH prompt;
- complete serial logs exist for every boot;
- entry, load, stack, heap, and major reserved regions are explainable;
- `help`, `ps`, `free`, and `uname -a` complete;
- timer and interrupts show no continuing fault;
- deliberate invalid command and reset recovery are recorded;
- configuration, firmware, map, serial log, and hashes are archived.

Do not mark BOOT passed from U-Boot, Linux, a simulator, or a single openvela warm boot.

## DRIVER

Purpose: validate one K1 peripheral through the openvela or NuttX driver architecture.

Required inputs:

- schematic signal and voltage confirmation;
- register, clock, reset, pinmux, interrupt, DMA, cache, and power dependencies;
- selected NuttX upper-half or VFS pattern;
- board registration and Kconfig path;
- physical wiring and test equipment when applicable.

Recommended order:

1. GPIO or LED;
2. I2C;
3. SPI;
4. SD or eMMC;
5. USB Host;
6. network;
7. display or framebuffer;
8. USB camera.

Pass criteria for each driver:

- Kconfig and both supported build-system paths are traced;
- positive function test passes;
- invalid argument, absent device, timeout, or recovery path is exercised;
- repeated init, use, deinit, or reboot does not leak resources;
- ISR, DMA, cache, locking, and error paths are reviewed when applicable;
- wiring, configuration, commands, raw logs, and hashes are archived;
- source style and relevant automated checks pass.

Do not combine several unverified peripherals under one PASS verdict.

## YOLO

Purpose: produce a reproducible object-detection path from input to result and event action.

Required inputs:

- model source and license;
- labels and licensed test images;
- input shape, layout, color order, normalization, and quantization parameters;
- runtime and operator compatibility result;
- host reference output;
- memory budget and expected output decoding.

Implementation order:

1. static image input;
2. preprocessing;
3. model load and inference;
4. decode, threshold, NMS, and labeled output;
5. GPIO, buzzer, or network action;
6. USB camera input;
7. optimization comparison.

Pass criteria:

- fixed test image produces an explainable result against the host baseline;
- model, labels, input, output, firmware, and configuration hashes exist;
- model size, firmware delta, peak memory, and per-frame latency are measured;
- warm-up policy, sample count, median, and worst latency are reported;
- repeated inference is stable;
- invalid or unsupported input behavior is recorded;
- camera mode does not replace the static-image baseline evidence.

Report CPU, RVV, and K1 AI acceleration separately. Claim 2 TOPS use only when the executed backend and measured result prove it.

## ADVANCED

Purpose: add optional performance or Agent interaction after earlier gates pass.

Candidates:

- K1 AI custom-instruction backend;
- MIPI CSI and ISP;
- ai_agent event ingestion;
- device-side Skill under `/data/agent/skills/`;
- detect, decide, act, and notify loop.

Pass criteria:

- fallback path remains usable;
- interfaces and dependencies are documented;
- baseline and optimized outputs match within a stated tolerance;
- end-to-end behavior is repeatable;
- failure of the advanced feature does not invalidate BOOT, DRIVER, or YOLO evidence.

Treat every ADVANCED item as optional until the base submission is complete.
