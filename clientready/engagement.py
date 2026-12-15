"""Load and check an engagement.toml file."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

LANGUAGES = ("en", "es")


class EngagementError(ValueError):
    """The engagement file is missing or invalid."""


@dataclass
class Case:
    id: str
    description: str
    input: Any
    expect: dict[str, Any] = field(default_factory=dict)
    contains: list[str] = field(default_factory=list)
    not_contains: list[str] = field(default_factory=list)


@dataclass
class Engagement:
    path: Path
    data: dict[str, Any]

    @property
    def root(self) -> Path:
        return self.path.parent

    def section(self, name: str) -> dict[str, Any]:
        value = self.data.get(name, {})
        return value if isinstance(value, dict) else {}

    @property
    def project(self) -> dict[str, Any]:
        return self.section("project")

    @property
    def scope(self) -> dict[str, Any]:
        return self.section("scope")

    @property
    def language(self) -> str:
        return self.project.get("language", "en")

    @property
    def currency(self) -> str:
        return self.project.get("currency", "USD")

    @property
    def milestones(self) -> list[dict[str, Any]]:
        return list(self.data.get("milestones", []))

    @property
    def acceptance(self) -> dict[str, Any]:
        return self.section("acceptance")

    @property
    def handover(self) -> dict[str, Any]:
        return self.section("handover")

    @property
    def cases(self) -> list[Case]:
        out = []
        for raw in self.acceptance.get("cases", []):
            out.append(
                Case(
                    id=str(raw["id"]),
                    description=str(raw.get("description", "")),
                    input=raw.get("input", {}),
                    expect=dict(raw.get("expect", {})),
                    contains=list(raw.get("contains", [])),
                    not_contains=list(raw.get("not_contains", [])),
                )
            )
        return out

    def resolve(self, relative: str) -> Path:
        path = Path(relative)
        return path if path.is_absolute() else self.root / path


def _check(data: dict[str, Any]) -> list[str]:
    problems = []
    project = data.get("project")
    if not isinstance(project, dict):
        return ["missing [project] table"]
    for key in ("name", "client"):
        if not str(project.get(key, "")).strip():
            problems.append(f"[project] needs a '{key}'")
    language = project.get("language", "en")
    if language not in LANGUAGES:
        problems.append(f"[project] language must be one of {', '.join(LANGUAGES)}, got '{language}'")
    for i, milestone in enumerate(data.get("milestones", []), start=1):
        if "name" not in milestone:
            problems.append(f"milestone {i} needs a 'name'")
        price = milestone.get("price", 0)
        if not isinstance(price, (int, float)) or price < 0:
            problems.append(f"milestone {i} price must be a number of 0 or more")
    acceptance = data.get("acceptance", {})
    seen = set()
    for i, case in enumerate(acceptance.get("cases", []), start=1):
        case_id = case.get("id")
        if not case_id:
            problems.append(f"acceptance case {i} needs an 'id'")
        elif case_id in seen:
            problems.append(f"acceptance case id '{case_id}' is repeated")
        seen.add(case_id)
        if "expect" in case and not isinstance(case["expect"], dict):
            problems.append(f"acceptance case '{case_id}': expect must be a table")
    runner = acceptance.get("runner")
    if runner is not None and runner not in ("command", "http"):
        problems.append("[acceptance] runner must be 'command' or 'http'")
    if runner == "command" and not acceptance.get("command"):
        problems.append("[acceptance] runner 'command' needs a 'command' list")
    if runner == "http" and not (acceptance.get("url") or acceptance.get("url_env")):
        problems.append("[acceptance] runner 'http' needs 'url' or 'url_env'")
    rate = acceptance.get("min_pass_rate", 1.0)
    if not isinstance(rate, (int, float)) or not 0 < rate <= 1:
        problems.append("[acceptance] min_pass_rate must be above 0 and at most 1")
    runs = acceptance.get("runs", 1)
    if not isinstance(runs, int) or runs < 1:
        problems.append("[acceptance] runs must be a whole number of 1 or more")
    return problems


def load(path: str | Path) -> Engagement:
    path = Path(path)
    if path.is_dir():
        path = path / "engagement.toml"
    if not path.exists():
        raise EngagementError(f"{path} not found. Run 'clientready init' to create one.")
    try:
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    except tomllib.TOMLDecodeError as exc:
        raise EngagementError(f"{path}: {exc}") from exc
    problems = _check(data)
    if problems:
        raise EngagementError(f"{path} has problems:\n  - " + "\n  - ".join(problems))
    return Engagement(path=path.resolve(), data=data)
