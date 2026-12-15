"""Six-point scope triage: is this project ready to quote?

Each point is green, amber or red. The verdict says what kind of work to
quote first, so a beginner doesn't promise a build that can't be accepted.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from clientready.engagement import Engagement

GREEN, AMBER, RED = "green", "amber", "red"
SYMBOLS = {GREEN: "[ok]", AMBER: "[??]", RED: "[!!]"}

VAGUE = re.compile(
    r"\b(add ai|use ai|ai agent|an agent|automate everything|chatbot|make it smart|"
    r"con ia|un agente|automatizar todo)\b",
    re.IGNORECASE,
)
MEASURABLE = re.compile(
    r"\d|\b(every|each|within|per|under|less than|before|cada|dentro de|menos de|antes de|por)\b",
    re.IGNORECASE,
)
NO_HUMAN = re.compile(r"^\s*(none|no|n/a|fully automatic|ninguna|ninguno|automático total)\s*$", re.IGNORECASE)


@dataclass
class Point:
    name: str
    status: str
    reason: str


def _outcome(scope: dict) -> Point:
    outcome = str(scope.get("outcome", "")).strip()
    if not outcome:
        return Point("Outcome", RED, "No outcome written. Ask: what changes for the client when this works?")
    if VAGUE.search(outcome) and not MEASURABLE.search(outcome):
        return Point("Outcome", RED, "Outcome names a technology, not a result. Ask what it should change.")
    if not MEASURABLE.search(outcome):
        return Point("Outcome", AMBER, "Outcome can't be measured yet. Add a number, a time or 'every ...'.")
    return Point("Outcome", GREEN, "One measurable outcome.")


def _data(scope: dict) -> Point:
    used = scope.get("data_sources") or []
    excluded = scope.get("excluded_data") or []
    if not used:
        return Point("Data boundary", RED, "No data sources listed. You can't estimate without them.")
    if not excluded:
        return Point("Data boundary", AMBER, "List the data it must never touch, too.")
    return Point("Data boundary", GREEN, f"{len(used)} source(s) in, {len(excluded)} kept out.")


def _human(scope: dict) -> Point:
    text = str(scope.get("human_approval", "")).strip()
    if not text:
        return Point("Human approval", RED, "Nobody reviews the AI's work. Start with 'draft and route', not 'decide and send'.")
    if NO_HUMAN.match(text):
        return Point("Human approval", AMBER, "Fully automatic from day one. Consider a review step for the first weeks.")
    return Point("Human approval", GREEN, "A person stays in charge of the risky step.")


def _evidence(engagement: Engagement) -> Point:
    labeled = engagement.scope.get("labeled_examples", 0) or 0
    cases = len(engagement.cases)
    if labeled >= 30 or cases >= 5:
        return Point("Evidence", GREEN, f"{cases} acceptance case(s), {labeled} labeled example(s).")
    if labeled or cases:
        return Point("Evidence", AMBER, f"Only {cases} case(s) and {labeled} labeled example(s). Aim for 30 real examples.")
    return Point("Evidence", RED, "No real examples. Ask the client for past cases before quoting a build.")


def _evaluation(engagement: Engagement) -> Point:
    cases = engagement.cases
    runner = engagement.acceptance.get("runner")
    if not cases:
        return Point("Evaluation", RED, "No acceptance cases, so 'done' is a matter of opinion.")
    if any(not (c.expect or c.contains or c.not_contains) for c in cases):
        return Point("Evaluation", AMBER, "Some cases have no expected result.")
    if not runner:
        return Point("Evaluation", AMBER, "Cases are written but nothing runs them. Set [acceptance] runner.")
    return Point("Evaluation", GREEN, f"{len(cases)} runnable case(s) with expected results.")


def _rollback(scope: dict) -> Point:
    if str(scope.get("rollback", "")).strip():
        return Point("Rollback", GREEN, "There is a way back if it misbehaves.")
    return Point("Rollback", RED, "No way back. Write what happens when it's switched off.")


def triage(engagement: Engagement) -> list[Point]:
    scope = engagement.scope
    return [
        _outcome(scope),
        _data(scope),
        _human(scope),
        _evidence(engagement),
        _evaluation(engagement),
        _rollback(scope),
    ]


def verdict(points: list[Point]) -> tuple[str, str]:
    statuses = {p.status for p in points}
    if RED in statuses:
        return RED, "Quote a paid discovery first: risks and data boundary, then the build."
    if AMBER in statuses:
        return AMBER, "Quote a written plan with milestones, and fix the amber points before the build."
    return GREEN, "Ready: quote the build, with the acceptance checks as the definition of done."


def render(points: list[Point]) -> str:
    lines = []
    for point in points:
        lines.append(f"{SYMBOLS[point.status]} {point.name:<15} {point.reason}")
    status, advice = verdict(points)
    lines.append("")
    lines.append(f"Verdict: {status.upper()}. {advice}")
    return "\n".join(lines)
