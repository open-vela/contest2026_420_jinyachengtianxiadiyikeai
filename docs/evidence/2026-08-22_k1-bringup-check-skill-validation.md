# k1-bringup-check Skill validation

## Conclusion

The k1-bringup-check development Skill was created with reusable stage gates, an evidence contract, and a deterministic record tool. Syntax, negative validation, positive validation, dual-path structure checks, a fresh Codex invocation, automatic log collection, and official log validation passed.

## Scope and stage

- Stage: `PREP`
- Evidence level: `E3`
- Scope: `OPENVELA`
- Verdict: `PASS`

## Inputs

- Date: `2026-08-22 14:20:45 +0800`
- Author: `fxoxm`
- Workspace: `/home/fx0xm/work/openvela-contest/contest2026_420_jinyachengtianxiadiyikeai`
- Repository: `/home/fx0xm/work/openvela-contest/contest2026_420_jinyachengtianxiadiyikeai`
- Branch: `feat/k1-bringup`
- Commit: `8eb3ebf873b020ff4fdcc5a4864164f3bb43fc82`
- Working tree: `dirty`
- Project VelaK1 EdgeVision on K1 MUSE Pi Pro
- Personal contest branch feat/k1-bringup

## Sources

- openvela contest overview at docs commit cb0389919ea4fc86774702fb36c08ee9b1366e6c, contest_overview.md sections covering AI Coding and effective Skills, accessed 2026-08-22
- openvela AI Skills at commit fa2ead7db669912bce49fb04e9876505b5455853, README_zh-cn.md and nuttx-driver-development/SKILL.md, accessed 2026-08-22
- OpenAI Codex Skills documentation, `https://learn.chatgpt.com/docs/build-skills`, sections "Where Codex loads skills from" and "Symlinked skill folders", accessed 2026-08-22
- Local project plan and K1 bring-up evidence, accessed 2026-08-22

## Commands

```bash
python3 -m py_compile .claude/skills/k1-bringup-check/scripts/evidence_record.py
python3 evidence_record.py validate incomplete.md, expected exit code 1
python3 evidence_record.py validate complete.md, expected exit code 0
python3 skill-creator/scripts/quick_validate.py .claude/skills/k1-bringup-check
readlink -f .agents/skills/k1-bringup-check
python3 skill-creator/scripts/quick_validate.py .agents/skills/k1-bringup-check
python3 .agents/skills/k1-bringup-check/scripts/evidence_record.py validate docs/evidence/2026-08-22_k1-bringup-check-skill-validation.md
codex exec -s read-only "Use k1-bringup-check to perform a read-only PREP stage audit of this contest repository..."
contest-snapshot --list
python3 ../.claude/skills/contest-log-collector/tools/validate-log.py logs/
```

## Expected behavior

Incomplete evidence fails, complete evidence passes, and the Skill structure validator reports valid.

## Failure criteria

Any syntax error, accepted placeholder, rejected complete record, invalid frontmatter, missing resource, or secret pattern is a failure.

## Observed behavior

The incomplete record returned exit code 1 for an unresolved placeholder; the complete record returned VALID. `quick_validate.py` reported `Skill is valid!` from both `.claude/skills/k1-bringup-check` and `.agents/skills/k1-bringup-check`. The compatibility link resolved to the canonical `.claude/skills/k1-bringup-check` directory, and the formal evidence record returned `VALID` through the Codex discovery path.

The canonical contest Skill remains under `.claude/skills`. Codex discovers the same files through `.agents/skills/k1-bringup-check`, which is a relative symbolic link to `../../.claude/skills/k1-bringup-check`. This keeps one maintained copy while satisfying both project conventions.

A fresh Codex 0.149.0 session, ID `01a02829-d013-78b1-92c5-699ad0da47c6`, discovered and read the Skill through `.agents/skills`, declared that it was applying the K1 bring-up check, loaded both references, and completed a read-only PREP audit. It returned `BLOCKED` instead of promoting unverified K1 hardware or model claims. The read-only sandbox prevented Repo from creating `.repo/TRACE_FILE`; this limitation was reported in the audit.

The first invocation exposed an audit-scope ambiguity because the Windows handbook and separate K1 reference tree were outside the personal repository root. The Skill was patched to establish readable audit roots and to say `not observed within the current audit scope` when undeclared or inaccessible external locations may contain the artifact. Both discovery paths passed validation again after this patch.

The Stop Hook collected the session as 23 events. `contest-snapshot --list` showed the session, and the official log validator checked 3 files with 50 total events and returned `ALL OK`. Automated scans found zero OpenAI key, GitHub token, bearer token, private-key header, or password-assignment patterns in the new session log.

The user rendered the full session with the official terminal renderer and reviewed the beginning, Skill discovery, reference loading, command output, blockers, evidence gaps, and final action. The manual review was confirmed complete on 2026-08-22. No password, token, private key, or other submission-blocking sensitive content was observed.

## Artifacts and hashes

| Artifact | Purpose | Size | SHA256 |
| --- | --- | ---: | --- |
| `/home/fx0xm/work/openvela-contest/contest2026_420_jinyachengtianxiadiyikeai/.claude/skills/k1-bringup-check/SKILL.md` | evidence artifact | 7960 | `36e3089b442fdc1a6c5c17b68ad5316a1ed6831ad1169a58a65dea03868ac194` |
| `/home/fx0xm/work/openvela-contest/contest2026_420_jinyachengtianxiadiyikeai/.claude/skills/k1-bringup-check/agents/openai.yaml` | evidence artifact | 235 | `ded1bca86b174232298336336d648d10fe6e7342697d1f7bd7f832089925de27` |
| `/home/fx0xm/work/openvela-contest/contest2026_420_jinyachengtianxiadiyikeai/.claude/skills/k1-bringup-check/references/stage-gates.md` | evidence artifact | 5529 | `493df65aff06765b63f89bab9d152b1c59f50ceb65e03a71c5b1866a1210dde2` |
| `/home/fx0xm/work/openvela-contest/contest2026_420_jinyachengtianxiadiyikeai/.claude/skills/k1-bringup-check/references/evidence-contract.md` | evidence artifact | 3976 | `bc56bc081a12dd2fcf31457ab10879a6afcc13dc1d8f085832bd3aec76c9500e` |
| `/home/fx0xm/work/openvela-contest/contest2026_420_jinyachengtianxiadiyikeai/.claude/skills/k1-bringup-check/scripts/evidence_record.py` | evidence artifact | 9327 | `7b4ec4db2146880a249253675f4fa29aec162af03a73bdd7e13ec2ddd5295834` |
| `/home/fx0xm/work/openvela-contest/contest2026_420_jinyachengtianxiadiyikeai/logs/fxoxm/2026-08-22/codex__01a02829-d013-78b1-92c5-699ad0da47c6.jsonl` | real Skill invocation log | 143488 | `cd0cc823c68bcd477e900509077ac0d7a60bdc316482f9075c79ecf28c1d69cb` |
| `/home/fx0xm/work/openvela-contest/contest2026_420_jinyachengtianxiadiyikeai/logs/fxoxm/manifest.json` | AI Coding session manifest after collection | 1011 | `1494b0e2ba31604f18c98681fd87c1c4f633eb79221b713af67f246f7a27ef1e` |

## Verdict

**Verdict:** `PASS`

## Open risks

- The PREP audit could not read the Windows handbook or the separate K1 reference tree because they were outside its declared audit root.
- The shell expanded the `$k1` portion of the initial prompt before Codex received it. Skill discovery still occurred from the task description, and the log preserves this fact.

## Next action

Add or link the selected PREP status, K1 source matrix, and model specification inside the personal repository before the next audit.
