"""Optional plain-language summary written by a model you choose.

Only a short description of the workflow is sent: step names, their kind and
the outcome. Node settings, pinned data and credentials never leave your
machine. Default is no AI at all.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from clientready.n8n import Workflow, describe_step, describe_trigger


class AIError(RuntimeError):
    pass


def payload(workflow: Workflow, outcome: str, language: str) -> str:
    lang = "Spanish" if language == "es" else "English"
    lines = [
        f"Write 3 or 4 short sentences in {lang} for a non-technical business owner.",
        "Explain what this automation does for them, step by step, in plain words.",
        "Do not invent steps, numbers or guarantees. No markdown.",
        "",
        f"Goal agreed with the client: {outcome or '(not given)'}",
        "Starts when: " + "; ".join(describe_trigger(t) for t in workflow.triggers),
        "Steps:",
    ]
    lines += [f"- {s['name']}: {describe_step(s)}" for s in workflow.steps]
    if workflow.ai:
        lines.append("AI is used in: " + ", ".join(f"{a.step} ({a.provider})" for a in workflow.ai))
    return "\n".join(lines)


def _post(url: str, body: dict, headers: dict[str, str], timeout: float) -> dict:
    request = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json", **headers}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        raise AIError(f"could not get a summary: {exc}") from exc


def summarize(provider: str, prompt: str, model: str | None = None, timeout: float = 120) -> tuple[str, str]:
    """Return (text, model label)."""
    if provider == "mock":
        goal = next((l.split(": ", 1)[1] for l in prompt.splitlines() if l.startswith("Goal agreed")), "")
        return (f"(Simulated summary for tests.) {goal}", "mock")
    if provider == "ollama":
        model = model or os.environ.get("OLLAMA_MODEL", "llama3.1:8b")
        host = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
        data = _post(f"{host}/api/generate", {"model": model, "prompt": prompt, "stream": False}, {}, timeout)
        return str(data.get("response", "")).strip(), f"Ollama {model}"
    if provider == "openai":
        key = os.environ.get("OPENAI_API_KEY")
        if not key:
            raise AIError("set OPENAI_API_KEY (works with any OpenAI-compatible server via OPENAI_BASE_URL)")
        base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        model = model or os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
        data = _post(
            f"{base}/chat/completions",
            {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.2},
            {"Authorization": f"Bearer {key}"},
            timeout,
        )
        try:
            return data["choices"][0]["message"]["content"].strip(), model
        except (KeyError, IndexError, TypeError) as exc:
            raise AIError("unexpected answer from the model server") from exc
    raise AIError(f"unknown AI provider '{provider}' (use mock, ollama or openai)")
