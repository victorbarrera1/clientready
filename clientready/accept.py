"""Run the acceptance checks against the real automation and keep the evidence."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from clientready.engagement import Case, Engagement
from clientready.i18n import t
from clientready.redact import redact


class RunnerError(RuntimeError):
    """The automation could not be called."""


@dataclass
class CaseResult:
    id: str
    description: str
    runs: int
    passed_runs: int
    passed: bool
    problems: list[str] = field(default_factory=list)
    input: Any = None
    output: Any = None


def fingerprint(path: Path) -> str:
    """Short SHA-256 of a workflow export, ignoring volatile n8n fields."""
    if not path.exists():
        return ""
    raw = path.read_bytes()
    try:
        data = json.loads(raw)
    except ValueError:
        return hashlib.sha256(raw).hexdigest()[:12]
    if isinstance(data, dict):
        for key in ("updatedAt", "createdAt", "versionId", "active", "pinData", "meta", "staticData"):
            data.pop(key, None)
    canonical = json.dumps(data, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()[:12]


def _call_command(engagement: Engagement, payload: Any) -> Any:
    config = engagement.acceptance
    command = [sys.executable if part == "{python}" else str(part) for part in config["command"]]
    try:
        done = subprocess.run(
            command,
            input=json.dumps(payload, ensure_ascii=False),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=float(config.get("timeout", 60)),
            cwd=engagement.root,
            env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"},
        )
    except FileNotFoundError as exc:
        raise RunnerError(f"command not found: {command[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise RunnerError(f"timed out after {exc.timeout:g}s") from exc
    if done.returncode != 0:
        tail = (done.stderr or "").strip().splitlines()[-1:] or [""]
        raise RunnerError(f"exit code {done.returncode}: {tail[0]}")
    text = done.stdout.strip()
    try:
        return json.loads(text) if text else None
    except ValueError:
        return text


def _call_http(engagement: Engagement, payload: Any) -> Any:
    config = engagement.acceptance
    url = config.get("url") or os.environ.get(config.get("url_env", ""), "")
    if not url:
        raise RunnerError(f"set the {config.get('url_env')} environment variable to the webhook URL")
    headers = {"Content-Type": "application/json"}
    for name, env in config.get("header_env", {}).items():
        if os.environ.get(env):
            headers[name] = os.environ[env]
    request = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST"
    )
    try:
        with urllib.request.urlopen(request, timeout=float(config.get("timeout", 60))) as response:
            body = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        raise RunnerError(f"HTTP {exc.code}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise RunnerError(f"could not reach the webhook: {exc}") from exc
    try:
        return json.loads(body) if body.strip() else None
    except ValueError:
        return body


def _matches(expected: Any, actual: Any) -> bool:
    if isinstance(expected, dict):
        return isinstance(actual, dict) and all(
            key in actual and _matches(value, actual[key]) for key, value in expected.items()
        )
    if isinstance(expected, str) and expected.startswith("re:"):
        return isinstance(actual, str) and re.search(expected[3:], actual) is not None
    if isinstance(expected, bool) or isinstance(actual, bool):
        return expected is actual
    if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
        return float(expected) == float(actual)
    return expected == actual


def _unwrap(output: Any) -> Any:
    # n8n "Respond to Webhook" often returns a one-item list
    if isinstance(output, list) and len(output) == 1:
        return output[0]
    return output


def check(case: Case, output: Any) -> list[str]:
    problems = []
    value = _unwrap(output)
    for key, expected in case.expect.items():
        if not isinstance(value, dict) or key not in value:
            problems.append(f"missing '{key}'")
        elif not _matches(expected, value[key]):
            problems.append(f"'{key}' was {json.dumps(value[key], ensure_ascii=False)}, expected {json.dumps(expected, ensure_ascii=False)}")
    text = json.dumps(output, ensure_ascii=False).lower() if not isinstance(output, str) else output.lower()
    for needle in case.contains:
        if needle.lower() not in text:
            problems.append(f"does not contain \"{needle}\"")
    for needle in case.not_contains:
        if needle.lower() in text:
            problems.append(f"contains \"{needle}\", which it must not")
    return problems


def run(engagement: Engagement, only: list[str] | None = None, progress=None) -> list[CaseResult]:
    config = engagement.acceptance
    runner = config.get("runner")
    if runner not in ("command", "http"):
        raise RunnerError("set [acceptance] runner to 'command' or 'http' in engagement.toml")
    call = _call_command if runner == "command" else _call_http
    if only:
        unknown = [name for name in only if name not in {case.id for case in engagement.cases}]
        if unknown:
            raise RunnerError("unknown case id: " + ", ".join(unknown))
    runs = int(config.get("runs", 1))
    min_rate = float(config.get("min_pass_rate", 1.0))
    results = []
    for case in engagement.cases:
        if only and case.id not in only:
            continue
        passed_runs = 0
        problems: list[str] = []
        output: Any = None
        for attempt in range(runs):
            try:
                output = call(engagement, case.input)
                found = check(case, output)
            except RunnerError as exc:
                found = [f"run failed: {exc}"]
            if found:
                for problem in found:
                    if problem not in problems:
                        problems.append(problem)
            else:
                passed_runs += 1
            if progress:
                progress(case.id, attempt + 1, runs, not found)
        passed = passed_runs / runs >= min_rate
        results.append(
            CaseResult(
                id=case.id,
                description=case.description,
                runs=runs,
                passed_runs=passed_runs,
                passed=passed,
                problems=problems,
                input=redact(case.input)[0],
                output=redact(output)[0],
            )
        )
    return results


def report_data(engagement: Engagement, results: list[CaseResult], now: datetime | None = None) -> dict[str, Any]:
    workflow = engagement.handover.get("workflow")
    return {
        "project": engagement.project.get("name"),
        "client": engagement.project.get("client"),
        "ran_at": (now or datetime.now(timezone.utc)).replace(microsecond=0).isoformat(),
        "workflow": workflow or "",
        "workflow_fingerprint": fingerprint(engagement.resolve(workflow)) if workflow else "",
        "min_pass_rate": float(engagement.acceptance.get("min_pass_rate", 1.0)),
        "passed": all(r.passed for r in results),
        "cases": [asdict(r) for r in results],
    }


def render(engagement: Engagement, data: dict[str, Any]) -> str:
    lang = engagement.language
    cases = data["cases"]
    ok = sum(1 for c in cases if c["passed"])
    out = [f"# {t(lang, 'accept_title', name=data['project'])}", ""]
    out.append(f"**{t(lang, 'prepared_for')}:** {data['client']}  ")
    out.append(f"**{t(lang, 'ran_at')}:** {data['ran_at']}  ")
    if data["workflow_fingerprint"]:
        out.append(f"**{t(lang, 'workflow_fingerprint')}:** `{data['workflow_fingerprint']}` ({data['workflow']})  ")
    out += ["", f"**{t(lang, 'summary_line', ok=ok, total=len(cases))}**", ""]
    out += [f"| # | {t(lang, 'check')} | {t(lang, 'runs_passed')} | {t(lang, 'result')} |", "|---|---|---|---|"]
    for i, c in enumerate(cases, start=1):
        word = t(lang, "passed") if c["passed"] else t(lang, "failed")
        mark = "✅" if c["passed"] else "❌"
        out.append(f"| {i} | {c['description'] or c['id']} | {c['passed_runs']}/{c['runs']} | {mark} {word} |")
    out += ["", f"## {t(lang, 'details')}", ""]
    for c in cases:
        out.append(f"### {c['id']}")
        out.append("")
        out.append(f"{t(lang, 'input')}:")
        out.append("")
        out.append("```json")
        out.append(json.dumps(c["input"], ensure_ascii=False, indent=2))
        out.append("```")
        out.append("")
        out.append(f"{t(lang, 'output')}:")
        out.append("")
        out.append("```json")
        out.append(json.dumps(c["output"], ensure_ascii=False, indent=2))
        out.append("```")
        if c["problems"]:
            out += ["", f"{t(lang, 'problems')}:", ""]
            out += [f"- {p}" for p in c["problems"]]
        out.append("")
    return "\n".join(out)


def write(engagement: Engagement, data: dict[str, Any], folder: Path) -> tuple[Path, Path]:
    folder.mkdir(parents=True, exist_ok=True)
    json_path = folder / "acceptance-report.json"
    md_path = folder / "acceptance-report.md"
    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    md_path.write_text(render(engagement, data), encoding="utf-8", newline="\n")
    return md_path, json_path
