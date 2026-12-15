"""Write a client proposal in Markdown from engagement.toml."""

from __future__ import annotations

import json

from clientready.engagement import Engagement
from clientready.i18n import money, t


def _bullets(items: list[str]) -> list[str]:
    return [f"- {item}" for item in items]


def _expected(case) -> str:
    parts = [f"`{key}` = `{json.dumps(value, ensure_ascii=False)}`" for key, value in case.expect.items()]
    parts += [f"contains \"{text}\"" for text in case.contains]
    parts += [f"never \"{text}\"" for text in case.not_contains]
    return "; ".join(parts) or "-"


def render(engagement: Engagement) -> str:
    lang = engagement.language
    project = engagement.project
    scope = engagement.scope
    cur = engagement.currency
    out = [f"# {t(lang, 'proposal_title', name=project['name'])}", ""]
    out.append(f"**{t(lang, 'prepared_for')}:** {project['client']}  ")
    if project.get("provider"):
        out.append(f"**{t(lang, 'prepared_by')}:** {project['provider']}  ")
    if project.get("date"):
        out.append(f"**{t(lang, 'date')}:** {project['date']}  ")
    if project.get("valid_until"):
        out.append(f"**{t(lang, 'valid_until')}:** {project['valid_until']}  ")
    out.append("")

    if scope.get("outcome"):
        out += [f"## {t(lang, 'outcome')}", "", scope["outcome"], ""]
    if scope.get("in_scope"):
        out += [f"## {t(lang, 'included')}", "", *_bullets(scope["in_scope"]), ""]
    if scope.get("out_of_scope"):
        out += [f"## {t(lang, 'not_included')}", "", *_bullets(scope["out_of_scope"]), ""]
        out += [t(lang, "not_included_note"), ""]

    if scope.get("data_sources") or scope.get("excluded_data"):
        out += [f"## {t(lang, 'data')}", ""]
        if scope.get("data_sources"):
            out += [f"**{t(lang, 'data_used')}:**", "", *_bullets(scope["data_sources"]), ""]
        if scope.get("excluded_data"):
            out += [f"**{t(lang, 'data_excluded')}:**", "", *_bullets(scope["excluded_data"]), ""]
    if scope.get("human_approval"):
        out += [f"## {t(lang, 'human_approval')}", "", scope["human_approval"], ""]

    cases = engagement.cases
    if cases:
        out += [f"## {t(lang, 'done_when')}", "", t(lang, "done_when_intro"), ""]
        out += [f"| # | {t(lang, 'check')} | {t(lang, 'expected')} |", "|---|---|---|"]
        for i, case in enumerate(cases, start=1):
            out.append(f"| {i} | {case.description or case.id} | {_expected(case)} |")
        out.append("")

    milestones = engagement.milestones
    if milestones:
        out += [f"## {t(lang, 'plan_price')}", ""]
        out += [f"| {t(lang, 'milestone')} | {t(lang, 'weeks')} | {t(lang, 'price')} |", "|---|---|---|"]
        total = 0.0
        weeks = 0.0
        for m in milestones:
            price = float(m.get("price", 0))
            total += price
            weeks += float(m.get("weeks", 0))
            w = m.get("weeks", "")
            out.append(f"| {m['name']} | {w} | {money(price, cur)} |")
        weeks_text = f"{weeks:g}" if weeks else ""
        out.append(f"| **{t(lang, 'total')}** | {weeks_text} | **{money(total, cur)}** |")
        out.append("")

    maintenance = engagement.section("maintenance")
    if maintenance.get("monthly"):
        out += [f"## {t(lang, 'support')}", ""]
        out.append(t(lang, "per_month", amount=money(float(maintenance["monthly"]), cur)) + ".")
        out.append("")
        out += _bullets(maintenance.get("includes", []))
        if maintenance.get("response_time"):
            out.append(f"- {t(lang, 'response_time')}: {maintenance['response_time']}")
        out.append("")

    rate = engagement.section("changes").get("hourly_rate")
    if rate:
        out += [f"## {t(lang, 'changes')}", "", t(lang, "changes_text", rate=money(float(rate), cur)), ""]
    if scope.get("rollback"):
        out += [f"## {t(lang, 'rollback')}", "", scope["rollback"], ""]

    out += [f"## {t(lang, 'signoff')}", ""]
    out.append(f"{t(lang, 'signoff_client')}: ______________________ ({t(lang, 'signature_line')})")
    out.append("")
    out.append(f"{t(lang, 'signoff_provider')}: ______________________ ({t(lang, 'signature_line')})")
    out.append("")
    return "\n".join(out)
