"""Build the client handover pack (HANDOVER.md) from engagement.toml and an n8n export."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from clientready.accept import fingerprint
from clientready.engagement import Engagement
from clientready.i18n import t
from clientready.n8n import Workflow, describe_step, describe_trigger

SEVERITY = {"high": "🔴", "medium": "🟠", "low": "⚪"}


def _evidence(engagement: Engagement, workflow_path: Path, report: Path | None) -> list[str]:
    lang = engagement.language
    report = report or engagement.root / "acceptance-report.json"
    out = [f"## {t(lang, 'evidence')}", ""]
    if not report.exists():
        return out + [t(lang, "evidence_none"), ""]
    data: dict[str, Any] = json.loads(report.read_text(encoding="utf-8"))
    cases = data.get("cases", [])
    ok = sum(1 for c in cases if c.get("passed"))
    out.append(f"{t(lang, 'summary_line', ok=ok, total=len(cases))} ({t(lang, 'ran_at')}: {data.get('ran_at')})")
    accepted = data.get("workflow_fingerprint", "")
    current = fingerprint(workflow_path)
    if accepted and current:
        out.append("")
        key = "evidence_match" if accepted == current else "evidence_mismatch"
        mark = "✅" if accepted == current else "⚠️"
        out.append(f"{mark} {t(lang, key)} (`{accepted}` / `{current}`)")
    out.append("")
    return out


def render(
    engagement: Engagement,
    workflow: Workflow,
    workflow_path: Path,
    summary: tuple[str, str] | None = None,
    report: Path | None = None,
    files: list[str] | None = None,
) -> str:
    lang = engagement.language
    project = engagement.project
    hand = engagement.handover
    out = [f"# {t(lang, 'handover_title', name=project['name'])}", ""]
    out.append(f"**{t(lang, 'prepared_for')}:** {project['client']}  ")
    if project.get("provider"):
        out.append(f"**{t(lang, 'prepared_by')}:** {project['provider']}  ")
    out.append(f"**n8n:** {workflow.name}  ")
    out.append("")

    out += [f"## {t(lang, 'what_it_does')}", ""]
    if summary:
        text, model = summary
        out += [text, "", f"> {t(lang, 'ai_draft_note', model=model)}", ""]
    elif engagement.scope.get("outcome"):
        out += [engagement.scope["outcome"], ""]

    out += [f"## {t(lang, 'how_it_runs')}", ""]
    for trigger in workflow.triggers:
        out.append(f"**{t(lang, 'starts_when')}** {describe_trigger(trigger)}.")
    out += ["", f"**{t(lang, 'steps')}:**", ""]
    for i, step in enumerate(workflow.steps, start=1):
        out.append(f"{i}. **{step['name']}**: {describe_step(step)}")
    out.append("")

    out += [f"## {t(lang, 'accounts')}", "", t(lang, "accounts_intro"), ""]
    if workflow.credentials:
        out += [f"| {t(lang, 'account')} | {t(lang, 'name_in_tool')} | {t(lang, 'used_by')} |", "|---|---|---|"]
        for cred in workflow.credentials:
            out.append(f"| {cred['label']} | {cred['name']} | {', '.join(cred['used_by'])} |")
    else:
        out.append("-")
    out.append("")

    out += [f"## {t(lang, 'ai_register')}", ""]
    if workflow.ai:
        out += [t(lang, "ai_register_intro"), ""]
        out += [
            f"| {t(lang, 'step')} | {t(lang, 'provider')} | {t(lang, 'model')} | {t(lang, 'fields_sent')} | {t(lang, 'personal_data')} |",
            "|---|---|---|---|---|",
        ]
        for use in workflow.ai:
            fields = ", ".join(f"`{f}`" for f in use.fields) or "-"
            personal = ", ".join(f"`{f}`" for f in use.personal) or "-"
            out.append(f"| {use.step} | {use.provider} | {use.model} | {fields} | {personal} |")
        if engagement.scope.get("human_approval"):
            out += ["", f"**{t(lang, 'human_approval')}:** {engagement.scope['human_approval']}"]
    else:
        out.append(t(lang, "no_ai"))
    out.append("")

    if hand.get("safe_to_edit") or hand.get("do_not_touch"):
        out += [f"## {t(lang, 'safe_changes')}", ""]
        if hand.get("safe_to_edit"):
            out += [f"**{t(lang, 'safe_to_edit')}:**", ""] + [f"- {x}" for x in hand["safe_to_edit"]] + [""]
        if hand.get("do_not_touch"):
            out += [f"**{t(lang, 'do_not_touch')}:**", ""] + [f"- {x}" for x in hand["do_not_touch"]] + [""]

    out += [f"## {t(lang, 'when_fails')}", ""]
    error_wf = workflow.settings.get("errorWorkflow")
    out.append(t(lang, "alerts_on", name=error_wf) if error_wf else "⚠️ " + t(lang, "alerts_off"))
    out += ["", f"1. {t(lang, 'runbook_1')}", f"2. {t(lang, 'runbook_2')}", f"3. {t(lang, 'runbook_3')}", ""]
    if engagement.scope.get("rollback"):
        out += [f"**{t(lang, 'rollback')}:** {engagement.scope['rollback']}", ""]
    contacts = hand.get("contacts", [])
    if contacts:
        out += [f"**{t(lang, 'contacts')}:**", ""]
        for c in contacts:
            bits = [c.get("role", ""), c.get("name", ""), c.get("email", "")]
            out.append("- " + " · ".join(b for b in bits if b))
        out.append("")
    if hand.get("support_until"):
        out += [f"**{t(lang, 'support_until')}:** {hand['support_until']}", ""]

    out += [f"## {t(lang, 'rerun')}", ""]
    if workflow.acting:
        out += [t(lang, "rerun_effects"), ""]
        out += [f"- **{n['name']}**: {describe_step(n)}" for n in workflow.acting]
        out += ["", t(lang, "rerun_tip"), ""]
    else:
        out += [t(lang, "rerun_none"), ""]

    out += _evidence(engagement, workflow_path, report)

    out += [f"## {t(lang, 'readiness')}", ""]
    if workflow.findings:
        out += [f"- {SEVERITY[f.severity]} `{f.id}`: {f.message}" for f in workflow.findings]
    else:
        out.append("✅ " + t(lang, "readiness_ok"))
    out.append("")

    if files:
        out += [f"## {t(lang, 'files')}", ""] + [f"- `{f}`" for f in files] + [""]

    out += [f"## {t(lang, 'signoff')}", ""]
    out.append(f"{t(lang, 'signoff_client')}: ______________________ ({t(lang, 'signature_line')})")
    out.append("")
    return "\n".join(out)
