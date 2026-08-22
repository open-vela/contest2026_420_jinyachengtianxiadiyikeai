#!/usr/bin/env python3
"""Create and validate K1 bring-up Markdown evidence records."""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path


STAGES = ("PREP", "BOOT", "DRIVER", "YOLO", "ADVANCED")
LEVELS = ("E0", "E1", "E2", "E3", "E4")
SCOPES = ("CHIP", "BOARD", "OPENVELA", "MEASURED", "PLANNED")
VERDICTS = ("PASS", "FAIL", "BLOCKED", "PENDING")
REQUIRED_HEADINGS = (
    "Conclusion",
    "Scope and stage",
    "Inputs",
    "Sources",
    "Commands",
    "Expected behavior",
    "Failure criteria",
    "Observed behavior",
    "Artifacts and hashes",
    "Verdict",
    "Open risks",
    "Next action",
)
SECRET_PATTERNS = {
    "OpenAI API key": re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
    "GitHub token": re.compile(r"(?:ghp_|github_pat_)[A-Za-z0-9_]{20,}"),
    "Bearer token": re.compile(r"Bearer\s+[A-Za-z0-9._+/=-]{20,}", re.IGNORECASE),
    "private key": re.compile(r"BEGIN (?:OPENSSH|RSA|EC) PRIVATE KEY"),
}


def run_text(command: list[str], cwd: Path) -> str | None:
    try:
        result = subprocess.run(
            command,
            cwd=cwd,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        return result.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def git_metadata(workspace: Path) -> dict[str, str]:
    root = run_text(["git", "rev-parse", "--show-toplevel"], workspace)
    if not root:
        return {
            "repository": "unavailable",
            "branch": "unavailable",
            "commit": "unavailable",
            "working_tree": "unavailable",
        }

    repo = Path(root)
    branch = run_text(["git", "branch", "--show-current"], repo) or "detached"
    commit = run_text(["git", "rev-parse", "HEAD"], repo) or "unavailable"
    status = run_text(["git", "status", "--porcelain"], repo)
    working_tree = "clean" if status == "" else "dirty"
    if status is None:
        working_tree = "unavailable"
    return {
        "repository": str(repo),
        "branch": branch,
        "commit": commit,
        "working_tree": working_tree,
    }


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def markdown_list(values: list[str] | None, placeholder: str) -> str:
    if not values:
        return f"- TODO: {placeholder}"
    return "\n".join(f"- {value}" for value in values)


def command_block(values: list[str] | None) -> str:
    if not values:
        return "```text\nTODO: record exact commands and exit codes\n```"
    safe = [value.replace("```", "` ` `") for value in values]
    return "```bash\n" + "\n".join(safe) + "\n```"


def artifact_table(values: list[str] | None, workspace: Path) -> str:
    header = "| Artifact | Purpose | Size | SHA256 |\n| --- | --- | ---: | --- |"
    if not values:
        return header + "\n| TODO | describe purpose | TODO | TODO |"

    rows = []
    for value in values:
        path = Path(value).expanduser()
        if not path.is_absolute():
            path = workspace / path
        path = path.resolve()
        if not path.is_file():
            raise ValueError(f"artifact is not a file: {path}")
        rows.append(f"| `{path}` | evidence artifact | {path.stat().st_size} | `{sha256(path)}` |")
    return header + "\n" + "\n".join(rows)


def create_record(args: argparse.Namespace) -> int:
    workspace = Path(args.workspace).expanduser().resolve()
    output = Path(args.output).expanduser()
    if not output.is_absolute():
        output = workspace / output
    output = output.resolve()

    if output.exists():
        print(f"ERROR: refusing to overwrite existing record: {output}", file=sys.stderr)
        return 2

    try:
        artifacts = artifact_table(args.artifact, workspace)
    except ValueError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2

    metadata = git_metadata(workspace)
    now = datetime.now().astimezone()
    author = os.environ.get("GITHUB_LOGIN") or os.environ.get("USER") or "unknown"

    conclusion = args.conclusion or "TODO: summarize the outcome in one paragraph"
    expected = args.expected or "TODO: state the observable success condition"
    failure = args.failure_criteria or "TODO: state the observable failure condition"
    observed = args.observed or "TODO: record raw observed behavior and exit codes"
    risks = markdown_list(args.risk, "list remaining risks or write `None`")
    next_action = args.next_action or "TODO: state the next smallest action"

    text = f"""# {args.title}

## Conclusion

{conclusion}

## Scope and stage

- Stage: `{args.stage}`
- Evidence level: `{args.evidence_level}`
- Scope: `{args.scope}`
- Verdict: `{args.verdict}`

## Inputs

- Date: `{now.strftime('%Y-%m-%d %H:%M:%S %z')}`
- Author: `{author}`
- Workspace: `{workspace}`
- Repository: `{metadata['repository']}`
- Branch: `{metadata['branch']}`
- Commit: `{metadata['commit']}`
- Working tree: `{metadata['working_tree']}`
{markdown_list(args.input, 'record board, revision, configuration, and test inputs')}

## Sources

{markdown_list(args.source, 'record publisher, revision, path or URL, location, scope, and access date')}

## Commands

{command_block(args.command)}

## Expected behavior

{expected}

## Failure criteria

{failure}

## Observed behavior

{observed}

## Artifacts and hashes

{artifacts}

## Verdict

**Verdict:** `{args.verdict}`

## Open risks

{risks}

## Next action

{next_action}
"""

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(text, encoding="utf-8")
    print(f"CREATED: {output}")
    return 0


def validate_record(args: argparse.Namespace) -> int:
    path = Path(args.record).expanduser().resolve()
    if not path.is_file():
        print(f"ERROR: record is not a file: {path}", file=sys.stderr)
        return 2

    text = path.read_text(encoding="utf-8")
    found_headings = re.findall(r"^##\s+(.+?)\s*$", text, re.MULTILINE)
    errors = []

    for heading in REQUIRED_HEADINGS:
        count = found_headings.count(heading)
        if count == 0:
            errors.append(f"missing heading: ## {heading}")
        elif count > 1:
            errors.append(f"duplicate heading: ## {heading}")

    if re.search(r"\b(?:TODO|TBD)\b|<[^>]+>", text, re.IGNORECASE):
        errors.append("unresolved placeholder found")

    stage_match = re.search(r"^- Stage:\s*`?([A-Z]+)`?\s*$", text, re.MULTILINE)
    if not stage_match or stage_match.group(1) not in STAGES:
        errors.append("invalid or missing stage")

    level_match = re.search(r"^- Evidence level:\s*`?(E[0-4])`?\s*$", text, re.MULTILINE)
    if not level_match or level_match.group(1) not in LEVELS:
        errors.append("invalid or missing evidence level")

    scope_match = re.search(r"^- Scope:\s*`?([A-Z]+)`?\s*$", text, re.MULTILINE)
    if not scope_match or scope_match.group(1) not in SCOPES:
        errors.append("invalid or missing scope")

    verdict_match = re.search(r"^\*\*Verdict:\*\*\s*`?([A-Z]+)`?\s*$", text, re.MULTILINE)
    if not verdict_match or verdict_match.group(1) not in VERDICTS:
        errors.append("invalid or missing verdict")

    for name, pattern in SECRET_PATTERNS.items():
        if pattern.search(text):
            errors.append(f"possible {name} found")

    if errors:
        print(f"INVALID: {path}")
        for error in errors:
            print(f"- {error}")
        return 1

    print(f"VALID: {path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="action", required=True)

    create = subparsers.add_parser("create", help="create a new Markdown evidence record")
    create.add_argument("--stage", choices=STAGES, required=True)
    create.add_argument("--title", required=True)
    create.add_argument("--output", required=True)
    create.add_argument("--workspace", default=".")
    create.add_argument("--evidence-level", choices=LEVELS, default="E0")
    create.add_argument("--scope", choices=SCOPES, default="PLANNED")
    create.add_argument("--verdict", choices=VERDICTS, default="PENDING")
    create.add_argument("--conclusion")
    create.add_argument("--input", action="append")
    create.add_argument("--source", action="append")
    create.add_argument("--command", action="append")
    create.add_argument("--expected")
    create.add_argument("--failure-criteria")
    create.add_argument("--observed")
    create.add_argument("--artifact", action="append")
    create.add_argument("--risk", action="append")
    create.add_argument("--next-action")
    create.set_defaults(handler=create_record)

    validate = subparsers.add_parser("validate", help="validate a completed evidence record")
    validate.add_argument("record")
    validate.set_defaults(handler=validate_record)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.handler(args)


if __name__ == "__main__":
    sys.exit(main())
