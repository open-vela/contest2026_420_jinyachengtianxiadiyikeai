# Evidence Contract

Use this contract for every K1 bring-up record.

## Evidence levels

| Level | Evidence | Allowed conclusion |
| --- | --- | --- |
| `E0` | hypothesis or plan | planned work only |
| `E1` | chip datasheet or architecture manual | `CHIP` capability |
| `E2` | board schematic, BOM, layout, or official board guide | `BOARD` routing or population |
| `E3` | pinned source, configuration, build output, or static code trace | implemented or buildable claim within the observed revision |
| `E4` | physical board log, measurement, repeated runtime test, and artifact hash | `MEASURED` behavior under recorded conditions |

A higher number does not replace a different scope. For example, a measured host simulator result remains host evidence and does not prove K1 board behavior.

## Required record sections

Every completed record must contain these level-two headings:

1. `## Conclusion`
2. `## Scope and stage`
3. `## Inputs`
4. `## Sources`
5. `## Commands`
6. `## Expected behavior`
7. `## Failure criteria`
8. `## Observed behavior`
9. `## Artifacts and hashes`
10. `## Verdict`
11. `## Open risks`
12. `## Next action`

Use `PASS`, `FAIL`, `BLOCKED`, or `PENDING` as the verdict.

## Metadata

Record at least:

- date, timezone, and author or GitHub login;
- board and hardware revision when known;
- host OS and kernel for host-dependent evidence;
- workspace and repository paths;
- branch and commit;
- configuration name;
- toolchain and relevant tool versions;
- stage and evidence level.

## Source entries

For each source record:

- owner or publisher;
- title or repository;
- version, branch, commit, or document revision;
- page, section, path, symbol, or line;
- URL or local path;
- access date;
- scope label: `CHIP`, `BOARD`, `OPENVELA`, `MEASURED`, or `PLANNED`.

Mark public contest projects as external examples. Record their license and access date. Do not use them as an unattributed source of implementation.

## Commands and raw output

- Preserve exact commands and relevant environment variables without secrets.
- Save long output as a separate raw log and link it from the record.
- Record exit codes.
- Preserve failure output that changed the diagnosis.
- Avoid screenshots as the only technical evidence when a text log is available.

## Artifacts and hashes

Hash material artifacts with SHA256:

```bash
sha256sum <firmware> <map> <config> <model> <image> <log>
```

Use a table:

| Artifact | Purpose | Size | SHA256 |
| --- | --- | ---: | --- |
| path | description | bytes | digest |

Never write a digest from memory. Recompute it from the exact artifact.

## Repetition and performance

For repeatability, record each attempt and do not report only the best run.

For performance, record:

- clock and power mode;
- input size and model hash;
- warm-up count;
- measured sample count;
- timing boundary;
- minimum, median, maximum, and units;
- peak memory measurement method;
- baseline and comparison path.

## Review rules

Reject a `PASS` verdict when any condition applies:

- required section is absent;
- placeholders remain;
- command or source revision is missing;
- only a compile result supports a runtime claim;
- only a simulator supports a board claim;
- board interface is inferred only from the SoC datasheet;
- a repeated-test requirement has fewer recorded attempts;
- a hash is missing for a material artifact;
- sensitive credentials appear;
- results cannot be mapped to the claimed branch and commit.

Use `BLOCKED` when required external facts or hardware are unavailable. Use `FAIL` when the attempted check ran and contradicted its pass criteria.

## AI Coding logs

Treat exported AI Coding JSONL as immutable evidence. Use the official collector, renderer, and validator. Do not hand-edit events, sequence numbers, manifest counts, timestamps, or tool results. If a session contains secrets, exclude the whole session and generate a clean future session after correcting the workflow.
