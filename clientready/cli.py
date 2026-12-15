"""Command line interface."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from clientready import __version__, accept, changes, handover, n8n, proposal, triage
from clientready.ai import AIError, payload, summarize
from clientready.engagement import EngagementError, load
from clientready.i18n import money
from clientready.redact import redact
from clientready.templates import BLANK

EXAMPLE = Path(__file__).parent / "examples" / "lead_triage"


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def cmd_init(args) -> int:
    folder = Path(args.folder)
    target = folder / "engagement.toml"
    if target.exists() and not args.force:
        print(f"{target} already exists (use --force to replace it)", file=sys.stderr)
        return 1
    folder.mkdir(parents=True, exist_ok=True)
    if args.example:
        for item in EXAMPLE.iterdir():
            if item.is_file() and item.suffix in (".toml", ".json", ".py"):
                shutil.copy(item, folder / item.name)
        print(f"Example project copied to {folder}/ (engagement.toml, workflow.json, fake_workflow.py)")
    else:
        _write(target, BLANK.format(name=args.name, client=args.client))
        print(f"Created {target}")
    return 0


def cmd_triage(args) -> int:
    points = triage.triage(load(args.engagement))
    print(triage.render(points))
    status, _ = triage.verdict(points)
    return 0 if status != triage.RED else 2


def cmd_proposal(args) -> int:
    engagement = load(args.engagement)
    text = proposal.render(engagement)
    if args.output == "-":
        sys.stdout.write(text)
    else:
        out = Path(args.output) if args.output else engagement.root / "proposal.md"
        _write(out, text)
        print(f"Wrote {out}")
    return 0


def cmd_change(args) -> int:
    engagement = load(args.engagement)
    folder = engagement.root / "changes"
    change_id = changes.next_id(folder)
    text = changes.render(engagement, args.request, args.hours, change_id)
    found = changes.classify(engagement, args.request)
    out = folder / f"{change_id}.md"
    _write(out, text)
    labels = {"out": "listed as NOT included", "in": "may already be included", "new": "new request"}
    rate = float(engagement.section("changes").get("hourly_rate", 0))
    print(f"Wrote {out}: {labels[found.kind]}, {args.hours:g} h = {money(rate * args.hours, engagement.currency)}")
    if found.match:
        print(f"  matched: {found.match}")
    return 0


def cmd_accept(args) -> int:
    engagement = load(args.engagement)

    def progress(case_id, attempt, total, ok):
        if not args.quiet:
            mark = "ok" if ok else "FAIL"
            print(f"  {case_id:<24} run {attempt}/{total} {mark}")

    try:
        results = accept.run(engagement, only=args.case or None, progress=progress)
    except accept.RunnerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    data = accept.report_data(engagement, results)
    folder = Path(args.output) if args.output else engagement.root
    md, _ = accept.write(engagement, data, folder)
    ok = sum(1 for r in results if r.passed)
    print(f"\n{ok}/{len(results)} checks passed. Report: {md}")
    for r in results:
        if not r.passed:
            print(f"  ✗ {r.id}: " + "; ".join(r.problems[:3]))
    return 0 if data["passed"] else 1


def _workflow_path(engagement, given: str | None) -> Path:
    if given:
        return Path(given)
    name = engagement.handover.get("workflow")
    if not name:
        raise EngagementError("give --workflow or set [handover] workflow in engagement.toml")
    return engagement.resolve(name)


def cmd_handover(args) -> int:
    engagement = load(args.engagement)
    path = _workflow_path(engagement, args.workflow)
    raw = json.loads(path.read_text(encoding="utf-8"))
    workflow = n8n.load(path)
    summary = None
    if args.ai:
        prompt = payload(workflow, engagement.scope.get("outcome", ""), engagement.language)
        if args.show_ai_payload:
            print("--- sent to the model ---\n" + prompt + "\n-------------------------")
        try:
            summary = summarize(args.ai, prompt, model=args.model)
        except AIError as exc:
            print(f"AI summary skipped: {exc}", file=sys.stderr)
    out = Path(args.output) if args.output else engagement.root / "handover"
    report = engagement.root / "acceptance-report.json"
    clean, hidden = redact(raw)
    if isinstance(clean, dict):
        clean.pop("pinData", None)
    files = ["HANDOVER.md", path.name]
    _write(out / path.name, json.dumps(clean, ensure_ascii=False, indent=2) + "\n")
    for extra in ("acceptance-report.md", "proposal.md"):
        if (engagement.root / extra).exists():
            shutil.copy(engagement.root / extra, out / extra)
            files.append(extra)
    text = handover.render(engagement, workflow, path, summary=summary, report=report, files=files)
    _write(out / "HANDOVER.md", text)
    print(f"Wrote {out}/ ({', '.join(files)})")
    print(f"  {len(workflow.credentials)} account(s), {len(workflow.ai)} AI step(s), {hidden} secret(s) hidden")
    for finding in workflow.findings:
        print(f"  {finding.severity:<6} {finding.id}: {finding.message}")
    return 0


def cmd_redact(args) -> int:
    raw = json.loads(Path(args.workflow).read_text(encoding="utf-8"))
    clean, hidden = redact(raw)
    if isinstance(clean, dict) and not args.keep_pinned:
        clean.pop("pinData", None)
    text = json.dumps(clean, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        _write(Path(args.output), text)
        print(f"Wrote {args.output} ({hidden} secret(s) hidden)", file=sys.stderr)
    else:
        sys.stdout.write(text)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="clientready",
        description="Scope, accept and hand over AI automations for clients.",
    )
    parser.add_argument("--version", action="version", version=f"clientready {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="create engagement.toml (or copy the example project)")
    p.add_argument("folder", nargs="?", default=".")
    p.add_argument("--example", action="store_true", help="copy the dental-clinic example project")
    p.add_argument("--name", default="New automation")
    p.add_argument("--client", default="Client name")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_init)

    eng = {"nargs": "?", "default": "engagement.toml", "help": "engagement.toml or its folder"}

    p = sub.add_parser("triage", help="six-point check: is this ready to quote?")
    p.add_argument("engagement", **eng)
    p.set_defaults(func=cmd_triage)

    p = sub.add_parser("proposal", help="write proposal.md for the client")
    p.add_argument("engagement", **eng)
    p.add_argument("-o", "--output", help="file to write, or - for stdout")
    p.set_defaults(func=cmd_proposal)

    p = sub.add_parser("change", help="turn a new request into a priced change order")
    p.add_argument("request", help="the client's request, in their words")
    p.add_argument("--hours", type=float, required=True, help="your estimate in hours")
    p.add_argument("-e", "--engagement", default="engagement.toml")
    p.set_defaults(func=cmd_change)

    p = sub.add_parser("accept", help="run the acceptance checks and save the evidence")
    p.add_argument("engagement", **eng)
    p.add_argument("--case", action="append", help="run only this case id (repeatable)")
    p.add_argument("-o", "--output", help="folder for the report")
    p.add_argument("-q", "--quiet", action="store_true")
    p.set_defaults(func=cmd_accept)

    p = sub.add_parser("handover", help="build the handover pack from an n8n export")
    p.add_argument("engagement", **eng)
    p.add_argument("-w", "--workflow", help="n8n workflow export (default: [handover] workflow)")
    p.add_argument("-o", "--output", help="folder for the pack (default: handover/)")
    p.add_argument("--ai", choices=["mock", "ollama", "openai"], help="draft the summary with a model")
    p.add_argument("--model", help="model name for --ai")
    p.add_argument("--show-ai-payload", action="store_true", help="print exactly what is sent to the model")
    p.set_defaults(func=cmd_handover)

    p = sub.add_parser("redact", help="hide secrets in an n8n export before sharing it")
    p.add_argument("workflow")
    p.add_argument("-o", "--output")
    p.add_argument("--keep-pinned", action="store_true", help="keep pinned test data")
    p.set_defaults(func=cmd_redact)
    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (EngagementError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
