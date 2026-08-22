---
name: k1-bringup-check
description: Verify and document SpacemiT K1 MUSE Pi Pro openvela bring-up, BSP and driver tests, YOLO demo readiness, and contest evidence completeness. Use for K1 environment preparation, source and register audits, boot or NSH checks, UART, timer, interrupt, memory, GPIO, I2C, SPI, storage, USB, network, display or camera validation, build and run failures, performance measurements, board-arrival checks, and reproducible evidence archiving.
---

# K1 Bring-up Check

Apply evidence-first stage gates to K1 MUSE Pi Pro work. Keep every conclusion traceable to a source, command, raw artifact, and verdict.

## Start every task

1. Locate the openvela workspace by finding `.repo/` in the current directory or a parent.
2. Locate the personal contest repository and run `git status --short` before any edit.
3. Establish the readable audit roots before searching. Include the openvela workspace, personal repository, and any handbook or reference paths explicitly supplied by the user.
4. Read the repository's current status, bring-up plan, latest development log, and existing evidence records when present.
5. State the active stage and the exact gate being checked.
6. Separate read-only diagnosis from authorized implementation. Do not change source code when the request only asks for inspection, explanation, or diagnosis.

If the workspace, board identity, or target repository cannot be established, stop and request the missing path or hardware identity.

When a required artifact may exist outside the readable audit roots, report `not observed within the current audit scope`. Do not report it as absent until every declared source location has been checked. List inaccessible or undeclared source locations as evidence-scope gaps.

## Classify every hardware claim

Label important claims with one of these scopes:

| Scope | Meaning |
| --- | --- |
| `CHIP` | K1 SoC capability documented by the chip vendor |
| `BOARD` | Capability physically routed or populated on MUSE Pi Pro |
| `OPENVELA` | Capability implemented and buildable in the current openvela tree |
| `MEASURED` | Capability observed on the user's actual board or host |
| `PLANNED` | Intended work without implementation evidence |

Never infer `BOARD`, `OPENVELA`, or `MEASURED` from a `CHIP` claim alone. Record unknowns explicitly.

Use this source priority:

1. Local K1 Datasheet V7.1 and official board schematic or design package.
2. SpacemiT official source, firmware, documentation, and runtime device tree.
3. openvela official contest branch and NuttX upstream source.
4. Measured build output, serial logs, register dumps, hashes, and repeated tests.
5. Public contest projects as attributed risk references only.

Record the source path or URL, revision or commit, page or symbol, and access date. Do not copy another team's source or patch.

## Select the stage gate

Read [stage-gates.md](references/stage-gates.md), then select exactly one primary stage:

| Stage | Goal |
| --- | --- |
| `PREP` | Host environment, source, toolchain, model, and evidence readiness |
| `BOOT` | Entry, memory, clock, reset, UART, interrupt, timer, heap, NSH |
| `DRIVER` | One peripheral driver with functional and failure testing |
| `YOLO` | Static image or camera inference with reproducible metrics |
| `ADVANCED` | K1 AI acceleration, CSI or ISP, ai_agent, device Skill |

Do not skip an earlier blocking gate. Mark the task `BLOCKED` when required inputs are absent and list the shortest recovery path.

## Execute the check

### 1. Establish inputs

Record:

- target board and hardware revision;
- workspace, repository, branch, and commit;
- relevant configuration and build command;
- authoritative sources;
- expected observable behavior;
- failure criteria;
- output and evidence paths.

### 2. Inspect before editing

Search the current tree before proposing new code. Prefer `rg` and `rg --files`.

For driver work:

1. Find the closest NuttX in-tree subsystem pattern.
2. Find a K1 or SpacemiT implementation for register, clock, reset, interrupt, and pinmux facts.
3. Trace Kconfig, Make.defs, CMakeLists.txt, board registration, initialization order, and runtime command path.
4. Use the official `nuttx-driver-development` Skill for driver implementation details when available.
5. Use the official `driver-code-reviewer` Skill before a driver submission when available.

### 3. Make the smallest testable change

Split implementation into reviewable batches. Preserve unrelated user changes. Avoid broad formatting or generated-file churn.

For each batch:

1. State the hypothesis.
2. Identify the files and interfaces affected.
3. Implement one coherent change.
4. Build or run the narrowest relevant check.
5. Save raw output and hashes.
6. Update the evidence verdict before continuing.

### 4. Test positive and negative paths

Require at least:

- one expected-success test;
- one failure, boundary, or recovery test;
- one repeatability check;
- exact commands and configuration;
- raw log or machine-readable output;
- artifact SHA256 when a firmware, model, image, or log is material.

For board boot, require three cold boots before declaring stability. For performance, report measurement conditions, sample count, warm-up policy, units, median, and worst observed value.

### 5. Archive evidence

Read [evidence-contract.md](references/evidence-contract.md). Use the bundled script to create or validate a record:

```bash
python3 .claude/skills/k1-bringup-check/scripts/evidence_record.py create \
  --stage PREP \
  --title "Ubuntu 22.04 environment check" \
  --output docs/evidence/2026-08-22_environment-check.md

python3 .claude/skills/k1-bringup-check/scripts/evidence_record.py validate \
  docs/evidence/2026-08-22_environment-check.md
```

Do not overwrite an existing record. Add a new dated record or update it through an explicit patch so history remains reviewable.

## Protect evidence integrity

- Do not fabricate board results, register values, timing, memory usage, hashes, or test counts.
- Do not convert a successful compile into a runtime-pass claim.
- Do not convert a simulator result into a K1 board result.
- Do not convert a single warm boot into cold-boot stability.
- Do not edit exported AI Coding JSONL files. Use the official collector and validator.
- Keep secrets, passwords, tokens, private keys, personal datasets, and proprietary files out of evidence.
- Record failed commands and abandoned hypotheses when they influenced the final solution.

## Stop conditions

Stop implementation and report `BLOCKED` when any required item remains unknown:

- execution core or boot owner;
- load address, entry address, memory reservation, or image format;
- clock, reset, interrupt, pinmux, or power-domain dependency;
- board schematic or connector voltage for physical wiring;
- model license, operator compatibility, input layout, or quantization parameters;
- a destructive flash, partition, credential, or remote-write action lacking explicit authority.

Continue with read-only research, templates, host tests, or a clearly marked fallback when those activities remain valid.

## Report format

Lead with the verdict. Use this order:

1. Stage and verdict: `PASS`, `FAIL`, `BLOCKED`, or `PENDING`.
2. What was verified and what remains unverified.
3. Source and scope labels.
4. Commands and configuration.
5. Observed results and failure behavior.
6. Artifacts, paths, revisions, and SHA256.
7. Source changes and test coverage.
8. Risks and the next smallest action.

Never claim the next stage is ready until the current stage's required evidence passes.

## Resources

- [stage-gates.md](references/stage-gates.md): required inputs and pass criteria for each development stage.
- [evidence-contract.md](references/evidence-contract.md): evidence levels, record schema, and review rules.
- `scripts/evidence_record.py`: create and validate reproducible Markdown evidence records.
