#!/usr/bin/env python3
"""Generic structural validation for a DSH skill directory.

This validator is deliberately decoupled from any single skill: the root is the
directory above this script, the skill name is read from the SKILL.md
frontmatter, and every expectation is expressed as a rule instead of a literal
file list. It can therefore validate a renamed, translated, or merged skill
without edits.

It checks:

  1. SKILL.md frontmatter exists, closes, and declares a valid name plus a
     description that fits the DSH catalog display budget.
  2. Invocation syntax is ``/<name>`` and never ``$<name>``. A line that shows the
     ``$`` form only to warn against it is treated as an anti-example, not a use.
  3. The merged hard contracts are stated: text-only output, install onboarding
     only on explicit evidence, and extension-direction ambiguity asked first.
  4. Every markdown link and every ``references/*.md`` mention in SKILL.md
     resolves to a real file inside the skill directory.
  5. agents/openai.yaml exposes display_name and short_description.
  6. tests/cases.json, when present, is structurally valid.
  7. No TODO/TBD/FIXME placeholders remain in shipped text.
  8. NOTICE.md and CI wiring are advisory (warnings), never hard requirements.

Exit status: 0 => ``Validation passed: ...``; 1 => every failure listed.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Iterable, Sequence


ROOT = Path(__file__).resolve().parents[1]

NAME_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
DESCRIPTION_MIN = 80
DESCRIPTION_MAX = 500          # DSH catalog display budget; longer text is truncated
MIN_TEST_CASES = 10            # below this the case file is thin, not invalid

DOLLAR_SYNTAX = re.compile(r"\$(?=[a-z0-9])[a-z0-9]+(?:-[a-z0-9]+)*")
LINK_PATTERN = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
REFERENCE_MENTION = re.compile(r"references/[A-Za-z0-9._-]+\.md")
PLACEHOLDER = re.compile(r"\b(TODO|TBD|FIXME)\b", re.IGNORECASE)
FENCED_CODE = re.compile(r"(?ms)^\s*```.*?^\s*```")
INLINE_CODE = re.compile(r"`[^`\n]*`")

# A ``$`` form is allowed when the surrounding sentence only names it to reject it.
NEGATION_MARKERS = (
    "不是", "不识别", "不支持", "不要", "不得", "禁止", "错误", "而非",
    "不应", "不能", "别用", "never", "not ", "don't", "instead of",
)

# Each contract is satisfied when one single line of SKILL.md states every group,
# in any wording. Groups hold alternative spellings for the same idea. One line per
# statement is the convention throughout this skill, which keeps the check precise:
# a contract that is deleted or hedged stops matching instead of being propped up by
# unrelated wording elsewhere in the file.
CONTRACTS: tuple[tuple[str, tuple[tuple[str, ...], ...]], ...] = (
    (
        "text-only output, never generate video",
        (
            ("绝不", "不得", "不要", "禁止", "不", "never", "must not"),
            ("视频生成", "生成视频", "调用视频", "提交任务", "消耗积分", "generate video", "render the video"),
            ("文本提示词", "文字提示词", "只产出策划", "策划与文本", "只写提示词", "text prompt"),
        ),
    ),
    (
        "install onboarding only on explicit evidence",
        (
            ("明确", "主动", "explicitly", "explicit"),
            ("刚刚安装", "刚安装", "安装完成", "新安装", "just installed", "newly installed"),
            ("展示", "才展示", "引导", "onboarding", "guide"),
        ),
    ),
    (
        "a new conversation or first invocation is not a new installation",
        (
            ("新开一个对话", "新对话", "第一次被调用", "第一次调用", "首次调用", "new conversation", "first invocation"),
            ("不构成", "不算", "不是", "绝不", "is not", "never"),
            ("新安装", "刚安装", "安装", "installation", "installed"),
        ),
    ),
    (
        "extension-direction ambiguity must be asked about first",
        (
            ("延长", "续写", "向前", "向后", "extend", "extension"),
            ("方向", "direction"),
            ("先问", "追问", "必须先问", "问清", "确认后", "明确后", "不得先起草", "ask first", "ask before"),
            ("歧义", "缺失", "未定", "不明", "模糊", "ambiguous", "unclear", "missing"),
        ),
    ),
)


def _force_utf8_streams() -> None:
    """Keep piped output readable under a legacy ANSI code page.

    On Windows, Python encodes stdout/stderr with the ANSI code page (cp936
    here) whenever the stream is a pipe or a redirect, even though this report
    contains symbols outside that code page. Forcing UTF-8 keeps the same
    command working when its output is captured, logged, or piped.
    """
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def _read(path: Path, errors: list[str]) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as exc:
        errors.append(f"{path.relative_to(ROOT)} is unreadable as UTF-8: {exc}")
        return None


def _mask_code(text: str) -> str:
    """Blank out code spans, preserving offsets so line numbers stay accurate.

    Fenced blocks and inline spans may contain bracket pairs that look like
    links (for example a shell snippet ``[string]([char]0x955C)``). Masking them
    keeps the link scan honest instead of reporting a broken link that is not one.
    """
    chars = list(text)

    def blank(start: int, end: int) -> None:
        for index in range(start, end):
            if chars[index] != "\n":
                chars[index] = " "

    for match in FENCED_CODE.finditer(text):
        blank(match.start(), match.end())
    masked = "".join(chars)
    for match in INLINE_CODE.finditer(masked):
        blank(match.start(), match.end())
    return "".join(chars)


def _line_of(text: str, index: int) -> int:
    return text.count("\n", 0, index) + 1


def _negated(text: str, index: int, window: int = 90) -> bool:
    """True when the ``$`` form at ``index`` is shown only to be rejected."""
    line_start = text.rfind("\n", 0, index) + 1
    context = text[max(line_start, index - window):index].lower()
    return any(marker in context for marker in NEGATION_MARKERS)


def _yaml_scalar(block: str, key: str) -> str | None:
    match = re.search(rf"(?m)^{re.escape(key)}:\s*(.*)$", block)
    if not match:
        return None
    raw = match.group(1).strip()
    if raw in {">", "|", ">-", "|-", ">+", "|+"}:
        parts: list[str] = []
        for line in block[match.end():].splitlines():
            if line.strip() and not line[:1].isspace():
                break
            parts.append(line.strip())
        raw = " ".join(part for part in parts if part)
    return raw.strip().strip('"').strip("'") or None


def _logical_yaml_entries(block: str) -> list[tuple[str, str, int]]:
    """Return (key, single-line value, line offset) for top-level scalar keys."""
    entries: list[tuple[str, str, int]] = []
    for index, line in enumerate(block.splitlines()):
        if not line or line[:1].isspace():
            continue
        head = re.match(r"^([A-Za-z0-9_-]+):[ \t]*(.*)$", line)
        if not head:
            continue
        value = head.group(2).strip()
        if value[:1] in {">", "|"}:
            continue                      # block scalar, assembled by _yaml_scalar
        entries.append((head.group(1), value, index + 2))
    return entries


def _strict_yaml_parse(block: str, errors: list[str]) -> None:
    try:  # pragma: no cover - depends on the host environment
        import yaml
    except Exception:
        return
    try:
        parsed = yaml.safe_load(block)
    except Exception as exc:  # noqa: BLE001 - report whatever the parser says
        errors.append(
            "SKILL.md frontmatter does not parse as YAML, so DSH would ignore the whole skill: "
            f"{str(exc).splitlines()[0]}"
        )
        return
    if not isinstance(parsed, dict):
        errors.append("SKILL.md frontmatter must be a YAML mapping")
        return
    for key in ("name", "description"):
        if key not in parsed:
            errors.append(f"SKILL.md frontmatter parsed without `{key}`")


def validate_yaml_shape(block: str, errors: list[str]) -> None:
    """Reject frontmatter that a real YAML parser would refuse.

    The rest of this module reads frontmatter with a per-key regex: enough to
    extract the values, but blind to YAML syntax errors. That gap matters because
    DSH parses ``SKILL.md`` with a real parser, and an unquoted plain scalar
    containing ``": "`` throws

        Nested mappings are not allowed in compact mappings

    after which DSH skips the entire skill. A checker that prints
    "Validation passed" for a skill that is invisible in the catalog is the worst
    possible false negative, so the plain-scalar rule is enforced here. PyYAML is
    used as well when the running interpreter happens to have it.
    """
    for key, value, offset in _logical_yaml_entries(block):
        if value[:1] in {'"', "'"}:
            if len(value) > 1 and value[-1] != value[0]:
                errors.append(
                    f"SKILL.md:{offset} `{key}` opens a quote it never closes"
                )
            continue
        if ": " in value or value.endswith(":"):
            errors.append(
                f"SKILL.md:{offset} `{key}` is an unquoted YAML scalar containing a "
                "colon+space. That makes the frontmatter unparsable (nested mappings are not "
                "allowed in compact mappings) and DSH then ignores the whole skill. Use a "
                "full-width colon, a dash, or wrap the value in quotes."
            )
        if " #" in value:
            errors.append(
                f"SKILL.md:{offset} `{key}` contains ' #', which YAML reads as the start of a "
                "comment; quote the value or drop the space."
            )
    _strict_yaml_parse(block, errors)


def _states_contract(text: str, groups: Sequence[Sequence[str]]) -> bool:
    """True when one single line of SKILL.md states every group of the contract.

    Matching is per line rather than over a sliding character window: a window
    wide enough to span paragraphs will happily combine a statement about
    extension timing with the unrelated ``full-direction`` shell name and the
    sentence that says a new installation is *not* implied, and then report a
    contract that no longer exists as satisfied.
    """
    for line in text.splitlines():
        lowered = line.lower()
        if all(any(term.lower() in lowered for term in group) for group in groups):
            return True
    return False


def validate_frontmatter(errors: list[str]) -> tuple[str | None, str | None]:
    """Check SKILL.md frontmatter; return the declared (name, description)."""
    path = ROOT / "SKILL.md"
    text = _read(path, errors)
    if text is None:
        errors.append("missing required file: SKILL.md")
        return None, None

    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        errors.append("SKILL.md must start with YAML frontmatter delimited by ---")
        return None, None
    closing = next((index for index, line in enumerate(lines[1:], start=1) if line.strip() == "---"), None)
    if closing is None:
        errors.append("SKILL.md frontmatter is not closed with ---")
        return None, None

    block = "\n".join(lines[1:closing])
    validate_yaml_shape(block, errors)
    name = _yaml_scalar(block, "name")
    description = _yaml_scalar(block, "description")

    if not name:
        errors.append("SKILL.md frontmatter is missing name")
    elif not NAME_PATTERN.fullmatch(name):
        errors.append(
            f"SKILL.md name '{name}' must match [a-z0-9]+(-[a-z0-9]+)*"
        )
    if not description:
        errors.append("SKILL.md frontmatter is missing description")
    elif not DESCRIPTION_MIN <= len(description) <= DESCRIPTION_MAX:
        errors.append(
            f"SKILL.md description is {len(description)} characters; "
            f"must be {DESCRIPTION_MIN}-{DESCRIPTION_MAX} so the DSH catalog does not truncate trigger words"
        )
    return name, description


def validate_invocation_syntax(name: str, errors: list[str], warnings: list[str]) -> None:
    """The DSH invocation syntax is /<name>; $<name> is Codex/Claude Code syntax.

    A hyphenated ``$token`` is skill-name shaped and fails outright. A bare
    ``$word`` could be prose about a variable, so it is only reported.
    """
    targets = [ROOT / "SKILL.md", ROOT / "agents" / "openai.yaml", ROOT / "tests" / "cases.json"]
    # Sweep every shipped text artifact, not just the four the first version happened to
    # list: a ``$name`` that regresses into README.md or a script is just as broken for the
    # user as one in references/, and the merge intent was "the whole repo uses /name".
    targets += sorted(ROOT.glob("*.md"))
    if (ROOT / "references").is_dir():
        targets += sorted((ROOT / "references").glob("*.md"))
    if (ROOT / "scripts").is_dir():
        targets += sorted(
            path for path in (ROOT / "scripts").iterdir()
            if path.is_file() and path.suffix in {".py", ".mjs", ".js"}
        )
    if (ROOT / "agents").is_dir():
        targets += sorted((ROOT / "agents").glob("*.yaml"))
    if (ROOT / "tests").is_dir():
        targets += sorted(
            path for path in (ROOT / "tests").iterdir()
            if path.is_file() and path.suffix in {".json", ".yaml", ".yml"}
        )
    seen: set[Path] = set()
    targets = [path for path in targets if not (path in seen or seen.add(path))]

    # Shell/environment variables and documentation placeholders are not skill invocations.
    # Without this the sweep reports `$py`, `$env`, `$token`, `$name` from the local-change
    # notes and from this file's own docstrings.
    benign = {
        "py", "env", "token", "word", "name", "value", "path", "file", "dir", "root",
        "text", "key", "line", "code", "source", "target", "index", "offset", "exit",
    }

    for path in targets:
        text = _read(path, errors)
        if text is None:
            continue
        relative = path.relative_to(ROOT)
        masked = _mask_code(text)
        for match in DOLLAR_SYNTAX.finditer(text):
            if _negated(text, match.start()):
                continue
            token = match.group(0)
            bare = token[1:]
            if bare in benign:
                continue
            # A `$token` inside a code span is an example, not an invocation.
            if masked[match.start():match.end()] != token:
                continue
            where = f"{relative}:{_line_of(text, match.start())}"
            if token == f"${name}" or "-" in token:
                errors.append(
                    f"{where} uses '{token}' invocation syntax; DSH requires '/{name}'"
                )
            else:
                warnings.append(
                    f"{where} contains '{token}'; if it names a skill it must be '/{name}'"
                )

    skill_md = _read(ROOT / "SKILL.md", errors)
    if skill_md and f"/{name}" not in skill_md:
        errors.append(f"SKILL.md never shows the '/{name}' invocation syntax")


def validate_contracts(skill_text: str, errors: list[str]) -> None:
    for label, groups in CONTRACTS:
        if not _states_contract(skill_text, groups):
            errors.append(f"SKILL.md does not state the required contract: {label}")


def validate_links(errors: list[str]) -> None:
    """Every relative markdown link must resolve to a real file inside the skill.

    Code spans are masked first, because a snippet such as
    ``[string]([char]0x955C)`` is an example, not a link.
    """
    root = ROOT.resolve()
    for path in sorted(ROOT.rglob("*.md")):
        text = _read(path, errors)
        if text is None:
            continue
        relative = path.relative_to(ROOT)
        masked = _mask_code(text)

        for match in LINK_PATTERN.finditer(masked):
            target = match.group(1).strip()
            bare = target.split("#", 1)[0].strip()
            if not bare or "://" in bare or bare.startswith(("#", "mailto:")):
                continue
            resolved = (path.parent / bare).resolve()
            try:
                resolved.relative_to(root)
            except ValueError:
                errors.append(
                    f"{relative}:{_line_of(text, match.start())} link escapes the skill directory: {target}"
                )
                continue
            if not resolved.exists():
                errors.append(f"{relative}:{_line_of(text, match.start())} broken link: {target}")

        if path == ROOT / "SKILL.md":
            for match in REFERENCE_MENTION.finditer(masked):
                if not (ROOT / match.group(0)).is_file():
                    errors.append(
                        f"{relative}:{_line_of(text, match.start())} missing reference file: {match.group(0)}"
                    )


def validate_agent_metadata(errors: list[str], warnings: list[str], name: str) -> None:
    path = ROOT / "agents" / "openai.yaml"
    text = _read(path, errors)
    if text is None:
        errors.append("missing required file: agents/openai.yaml")
        return
    for key in ("display_name", "short_description"):
        if not re.search(rf"(?m)^\s*{key}\s*:\s*\S", text):
            errors.append(f"agents/openai.yaml is missing {key}")
    if f"/{name}" not in text:
        warnings.append(f"agents/openai.yaml does not mention the '/{name}' invocation syntax")


def validate_test_cases(errors: list[str], warnings: list[str]) -> None:
    path = ROOT / "tests" / "cases.json"
    text = _read(path, errors)
    if text is None:
        return
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        errors.append(f"invalid tests/cases.json: {exc}")
        return

    if isinstance(data, dict):
        data = data.get("cases")
    if not isinstance(data, list):
        errors.append("tests/cases.json must hold a list of cases (or an object with a cases list)")
        return
    if not data:
        warnings.append("tests/cases.json contains no cases")
        return

    seen: set[str] = set()
    for index, case in enumerate(data):
        label = f"tests/cases.json case {index}"
        if not isinstance(case, dict):
            errors.append(f"{label} must be an object")
            continue
        case_id = case.get("id")
        if isinstance(case_id, str) and case_id:
            label = f"tests/cases.json case '{case_id}'"
            if case_id in seen:
                errors.append(f"{label} has a duplicate id")
            seen.add(case_id)
        else:
            errors.append(f"{label} is missing a string id")
        for field in ("category", "request"):
            if not isinstance(case.get(field), str) or not case[field].strip():
                errors.append(f"{label} is missing a non-empty {field}")
        expected = case.get("expected")
        if not isinstance(expected, list) or not expected or not all(isinstance(item, str) for item in expected):
            errors.append(f"{label} expected must be a non-empty list of strings")
    if len(data) < MIN_TEST_CASES:
        warnings.append(
            f"tests/cases.json holds {len(data)} cases; fewer than {MIN_TEST_CASES} rarely covers the routing matrix"
        )


def validate_placeholders(errors: list[str]) -> None:
    targets = [ROOT / "SKILL.md", ROOT / "agents" / "openai.yaml", ROOT / "tests" / "cases.json"]
    if (ROOT / "references").is_dir():
        targets += sorted((ROOT / "references").glob("*.md"))
    for path in targets:
        text = _read(path, errors)
        if text is None:
            continue
        match = PLACEHOLDER.search(text)
        if match:
            errors.append(
                f"{path.relative_to(ROOT)}:{_line_of(text, match.start())} contains placeholder {match.group(0)}"
            )


def validate_advisory(warnings: list[str]) -> None:
    """Upstream-only furniture: worth reporting, never worth failing a merge."""
    if not (ROOT / "NOTICE.md").is_file():
        warnings.append("NOTICE.md is absent; add attribution if the skill derives from third-party docs")
    if not (ROOT / "references").is_dir():
        warnings.append("references/ directory is absent; the skill ships no detail files")
    workflow = ROOT / ".github" / "workflows" / "validate.yml"
    if workflow.is_file():
        text = _read(workflow, warnings) or ""
        if "validate_skill.py" not in text:
            warnings.append(".github/workflows/validate.yml does not run scripts/validate_skill.py")


def run() -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    name, _description = validate_frontmatter(errors)
    skill_text = _read(ROOT / "SKILL.md", errors) or ""
    if name:
        validate_invocation_syntax(name, errors, warnings)
        validate_agent_metadata(errors, warnings, name)
    if skill_text:
        validate_contracts(skill_text, errors)
    validate_links(errors)
    validate_test_cases(errors, warnings)
    validate_placeholders(errors)
    validate_advisory(warnings)
    return errors, warnings


def main(argv: Iterable[str] | None = None) -> int:
    _force_utf8_streams()
    arguments = list(argv if argv is not None else sys.argv[1:])
    if arguments and arguments[0] in {"-h", "--help"}:
        print("usage: python3 scripts/validate_skill.py  (validates the skill directory above this script)")
        return 0

    errors, warnings = run()
    if errors:
        print(f"Validation failed: {ROOT.name} ({len(errors)} errors, {len(warnings)} warnings)")
        for error in errors:
            print(f"- {error}")
        for warning in warnings:
            print(f"  warning: {warning}")
        return 1

    print(
        f"Validation passed: {ROOT.name} — frontmatter, invocation syntax, hard contracts, "
        f"links, agent metadata, test cases, and placeholders are consistent "
        f"({len(warnings)} warnings)."
    )
    for warning in warnings:
        print(f"  warning: {warning}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
