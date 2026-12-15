"""Read an n8n workflow export and describe it for a client handover."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from clientready.redact import redact

AI_PROVIDERS = {
    "openai": "OpenAI",
    "anthropic": "Anthropic",
    "googlegemini": "Google Gemini",
    "googlevertex": "Google Vertex AI",
    "gemini": "Google Gemini",
    "mistral": "Mistral",
    "ollama": "Ollama (local)",
    "groq": "Groq",
    "deepseek": "DeepSeek",
    "openrouter": "OpenRouter",
    "azureopenai": "Azure OpenAI",
    "bedrock": "AWS Bedrock",
    "cohere": "Cohere",
    "xai": "xAI",
}
AI_HOSTS = {
    "api.openai.com": "OpenAI",
    "api.anthropic.com": "Anthropic",
    "generativelanguage.googleapis.com": "Google Gemini",
    "api.mistral.ai": "Mistral",
    "api.groq.com": "Groq",
    "api.deepseek.com": "DeepSeek",
    "openrouter.ai": "OpenRouter",
    "api.x.ai": "xAI",
}
AI_ROOT_TYPES = (
    "agent",
    "chainllm",
    "textclassifier",
    "informationextractor",
    "sentimentanalysis",
    "summarizationchain",
    "chainretrievalqa",
)
READ_OPERATIONS = {"get", "getall", "read", "search", "lookup", "list", "download", "getmany"}
ACTING_APPS = {
    "gmail", "emailsend", "slack", "telegram", "whatsapp", "twilio", "googlesheets", "airtable",
    "notion", "hubspot", "pipedrive", "googledrive", "googlecalendar", "microsoftoutlook",
    "microsoftteams", "discord", "trello", "asana", "clickup", "mailchimp", "stripe", "shopify",
    "postgres", "mysql", "supabase", "baserow", "nocodb", "jira", "salesforce", "zendesk",
}
FIELD_PATTERNS = [
    re.compile(r"\$json\.([A-Za-z_][\w.]*\w)"),
    re.compile(r"\$json\[\s*[\"']([^\"']+)[\"']\s*\]"),
    re.compile(r"\.item\.json\.([A-Za-z_][\w.]*\w)"),
]
PERSONAL = re.compile(
    r"(?i)(e?mail|correo|phone|tel[eé]fono|mobile|celular|whatsapp|name|nombre|apellido|address|"
    r"direcci|rut|dni|ssn|passport|pasaporte|birth|nacimiento|age|edad|ip)"
)
FREE_TEXT = re.compile(r"(?i)(message|mensaje|body|text|texto|comment|coment|notes|notas|description|descripci)")


def humanize(type_name: str) -> str:
    last = type_name.split(".")[-1]
    last = re.sub(r"Trigger$", "", last) or last
    words = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", last).split()
    fixes = {"Ai": "AI", "Llm": "LLM", "Http": "HTTP", "Api": "API", "Ia": "IA", "Lm": "LM", "Oauth2": "OAuth2"}
    return " ".join(fixes.get(w.capitalize(), w.capitalize()) for w in words) or type_name


def credential_label(cred_type: str) -> str:
    oauth = "oauth" in cred_type.lower()
    base = re.sub(r"(?i)(OAuth2Api|OAuth2|OAuthApi|OAuth|Api)$", "", cred_type) or cred_type
    label = humanize(base).replace("Open AI", "OpenAI")
    return f"{label} (OAuth)" if oauth else label


def _app(type_name: str) -> str:
    return type_name.split(".")[-1].lower().replace("trigger", "")


def _strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for item in value.values() for s in _strings(item)]
    if isinstance(value, list):
        return [s for item in value for s in _strings(item)]
    return []


def _param(node: dict, *keys: str) -> Any:
    params = node.get("parameters", {}) or {}
    for key in keys:
        if key in params:
            value = params[key]
            if isinstance(value, dict) and "value" in value:
                return value["value"]
            return value
    return None


@dataclass
class AIUse:
    step: str
    provider: str
    model: str
    fields: list[str]
    personal: list[str]


@dataclass
class Finding:
    id: str
    severity: str
    message: str


@dataclass
class Workflow:
    name: str
    nodes: list[dict]
    connections: dict
    settings: dict
    triggers: list[dict] = field(default_factory=list)
    steps: list[dict] = field(default_factory=list)
    credentials: list[dict] = field(default_factory=list)
    ai: list[AIUse] = field(default_factory=list)
    acting: list[dict] = field(default_factory=list)
    hosts: list[str] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)


def describe_trigger(node: dict) -> str:
    app = _app(node["type"])
    if app == "webhook":
        method = _param(node, "httpMethod") or "GET"
        return f"a {method} request arrives at the webhook path '/{_param(node, 'path') or ''}'"
    if app in ("schedule", "cron"):
        rule = _param(node, "rule")
        parts = []
        for interval in (rule or {}).get("interval", []) if isinstance(rule, dict) else []:
            field_name = interval.get("field", "")
            every = interval.get(f"{field_name}Interval", interval.get("minutesInterval", ""))
            hour = interval.get("triggerAtHour")
            text = f"every {every} {field_name}".replace("  ", " ").strip() if every else f"every {field_name}"
            if hour is not None:
                text += f" at {int(hour):02d}:00"
            parts.append(text)
        return "on a schedule" + (f" ({', '.join(parts)})" if parts else "")
    if app == "manual":
        return "someone clicks 'Execute workflow' in n8n"
    if app == "form":
        return "someone submits the n8n form"
    if app == "errortrigger" or app == "error":
        return "another workflow fails"
    return f"{humanize(node['type'])} reports a new event"


def describe_step(node: dict) -> str:
    app = _app(node["type"])
    operation = _param(node, "operation")
    resource = _param(node, "resource")
    label = humanize(node["type"])
    if app == "httprequest":
        url = str(_param(node, "url") or "")
        host = urlparse(url).netloc if url.startswith("http") else "a web address"
        method = _param(node, "method") or "GET"
        return f"{method} request to {host}"
    if app in ("if", "switch", "filter"):
        return "Decides which path each item takes"
    if app in ("set", "code", "function", "merge", "itemlists", "splitout", "aggregate"):
        return "Prepares the data"
    if app == "respondtowebhook":
        return "Answers the webhook caller"
    if "langchain" in node["type"]:
        return f"AI step ({label})"
    if operation:
        what = f"{operation} {resource}" if resource else str(operation)
        return f"{label}: {what}"
    return label


def _is_ai_root(node: dict) -> bool:
    app = _app(node["type"])
    if "langchain" in node["type"] and app in AI_ROOT_TYPES:
        return True
    return app == "openai" or app in ("anthropic", "googlegemini", "mistralai")


def _provider_of(type_name: str) -> str:
    app = _app(type_name).replace("lmchat", "").replace("lm", "").replace("embeddings", "")
    for key, provider in AI_PROVIDERS.items():
        if app.startswith(key) or key in app:
            return provider
    return humanize(type_name)


def _fields(node: dict) -> list[str]:
    found: list[str] = []
    for text in _strings(node.get("parameters", {})):
        for pattern in FIELD_PATTERNS:
            for name in pattern.findall(text):
                if name not in found:
                    found.append(name)
    return found


def _order(nodes: dict[str, dict], connections: dict, triggers: list[dict]) -> list[dict]:
    seen: list[str] = []
    queue = [n["name"] for n in triggers]
    while queue:
        name = queue.pop(0)
        if name in seen or name not in nodes:
            continue
        seen.append(name)
        for branch in connections.get(name, {}).get("main", []) or []:
            for link in branch or []:
                queue.append(link["node"])
    return [nodes[name] for name in seen if nodes[name] not in triggers]


def analyze(data: dict) -> Workflow:
    nodes_list = [n for n in data.get("nodes", []) if isinstance(n, dict) and "type" in n]
    nodes = {n["name"]: n for n in nodes_list}
    connections = data.get("connections", {}) or {}
    settings = data.get("settings", {}) or {}
    wf = Workflow(data.get("name", "Untitled workflow"), nodes_list, connections, settings)

    wf.triggers = [
        n for n in nodes_list
        if n["type"].lower().endswith("trigger") or _app(n["type"]) in ("webhook", "form")
    ]
    wf.steps = _order(nodes, connections, wf.triggers)

    creds: dict[tuple[str, str], dict] = {}
    for node in nodes_list:
        for cred_type, cred in (node.get("credentials") or {}).items():
            name = cred.get("name", "") if isinstance(cred, dict) else str(cred)
            entry = creds.setdefault((cred_type, name), {"type": cred_type, "label": credential_label(cred_type), "name": name, "used_by": []})
            entry["used_by"].append(node["name"])
    wf.credentials = list(creds.values())

    # language-model sub-nodes point at the AI node they serve
    models_for: dict[str, list[dict]] = {}
    for source, outputs in connections.items():
        for kind, branches in (outputs or {}).items():
            if kind != "ai_languageModel":
                continue
            for branch in branches or []:
                for link in branch or []:
                    if source in nodes:
                        models_for.setdefault(link["node"], []).append(nodes[source])

    for node in nodes_list:
        provider = model = ""
        if _is_ai_root(node):
            subs = models_for.get(node["name"], [])
            if subs:
                provider = ", ".join(_provider_of(s["type"]) for s in subs)
                model = ", ".join(str(_param(s, "model", "modelName") or "") for s in subs).strip(", ")
            else:
                provider = _provider_of(node["type"])
                model = str(_param(node, "model", "modelId") or "")
        elif _app(node["type"]) == "httprequest":
            host = urlparse(str(_param(node, "url") or "")).netloc
            if host in AI_HOSTS or host.startswith("localhost:11434"):
                provider = AI_HOSTS.get(host, "Ollama (local)")
        if provider:
            fields = _fields(node)
            personal = [f for f in fields if PERSONAL.search(f.split(".")[-1]) or FREE_TEXT.search(f.split(".")[-1])]
            wf.ai.append(AIUse(node["name"], provider, model or "-", fields, personal))

    ai_steps = {a.step for a in wf.ai}
    for node in nodes_list:
        if node.get("disabled") or node["name"] in ai_steps or node in wf.triggers:
            continue
        app = _app(node["type"])
        if app == "httprequest":
            method = str(_param(node, "method") or "GET").upper()
            url = str(_param(node, "url") or "")
            host = urlparse(url).netloc
            if host and host not in wf.hosts:
                wf.hosts.append(host)
            if method in ("POST", "PUT", "PATCH", "DELETE"):
                wf.acting.append(node)
        elif app in ACTING_APPS:
            operation = str(_param(node, "operation") or "").lower()
            if operation not in READ_OPERATIONS:
                wf.acting.append(node)

    wf.findings = readiness(wf, data)
    return wf


def readiness(wf: Workflow, data: dict) -> list[Finding]:
    found = []
    if not wf.settings.get("errorWorkflow"):
        found.append(Finding("no-error-workflow", "high", "No error workflow: a failed run tells nobody."))
    for node in wf.triggers:
        if _app(node["type"]) == "webhook" and (_param(node, "authentication") or "none") == "none":
            found.append(Finding("open-webhook", "high", f"Webhook '{node['name']}' accepts calls from anyone (no authentication)."))
        if _app(node["type"]) in ("schedule", "cron") and not wf.settings.get("timezone"):
            found.append(Finding("no-timezone", "medium", "Schedule uses the server's time zone. Set one in workflow settings."))
    _, secrets = redact({n["name"]: n.get("parameters", {}) for n in wf.nodes})
    if secrets:
        found.append(Finding("hardcoded-secret", "high", f"{secrets} secret(s) typed into node fields; move them to Credentials."))
    if data.get("pinData"):
        found.append(Finding("pinned-data", "medium", "Pinned test data is saved in the export and may hold real customer data."))
    disabled = [n["name"] for n in wf.nodes if n.get("disabled")]
    if disabled:
        found.append(Finding("disabled-nodes", "low", f"Disabled step(s) left in the workflow: {', '.join(disabled)}."))
    if wf.ai and not any(_app(n["type"]) in ("if", "switch", "filter") for n in wf.nodes):
        found.append(Finding("ai-unchecked", "medium", "AI output goes on without any check (no IF, Switch or Filter step)."))
    return found


def load(path: str | Path) -> Workflow:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, list):  # n8n CLI exports a list
        data = data[0] if data else {}
    if not isinstance(data, dict) or "nodes" not in data:
        raise ValueError(f"{path} doesn't look like an n8n workflow export (no 'nodes')")
    return analyze(data)
