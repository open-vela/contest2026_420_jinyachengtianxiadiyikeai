# openvela CLA status check

## Conclusion

The official openvela CLA status query returned `EMAIL_SIGNED` for the configured contest Git email. The CLA website gate is therefore passed for that email.

## Scope and stage

- Stage: `PREP`
- Evidence level: `E2`
- Scope: `OPENVELA`
- Verdict: `PASS`

## Inputs

- Date: `2026-08-22`, Asia/Shanghai
- GitHub login used for the contest: `fxoxm`
- Official page: `https://openvela.com/#/community/cla`
- Status page reached after selecting the query action: `https://openvela.com/#/community/signState`

## Sources

- openvela official CLA page, Beijing Xiaomi Mobile Software Co., Ltd., accessed 2026-08-22
- openvela contest repository README, CLA and `cla/signature` guidance on branch `dev-ai-contest-2026`

## Commands

After explicit user confirmation, the configured contest Git email was submitted to the official openvela CLA status query. The website frontend calls the official openvela backend endpoint `/openvela_cla/check` for this query.

## Expected behavior

The official page accepts the contributor email and returns an authoritative signed or unsigned status.

## Failure criteria

- A status is claimed without the official result.
- The wrong GitHub account or email is queried.
- Personal data is submitted without user confirmation.
- A website result is treated as proof for a different account.

## Observed behavior

The official CLA page displayed both `查询 CLA 签署状态` and `签署 CLA`. The query action opened the email status form. The official query response was:

```text
EMAIL_SIGNED
```

## Artifacts and hashes

No screenshot containing the email was saved. The authoritative response token recorded in this evidence is `EMAIL_SIGNED`.

## Verdict

**Verdict:** `PASS`

## Open risks

- A first pull request still needs the `cla/signature` status check even after a positive website result.
- The website result proves the queried email status. Repository access and GitHub account linkage remain subject to the contest repository and pull request checks.

## Next action

When the first pull request is created, record the GitHub `cla/signature` check result and keep the email out of public screenshots.
