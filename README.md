# clientready

**From "can you automate this?" to a signed-off handover, in one file.**
`clientready` is a small CLI for people who build AI automations for clients (n8n, scripts, webhooks). It turns one `engagement.toml` into a proposal with a clear definition of done, priced change orders, acceptance checks that run against the real workflow, and a handover pack the client can actually use.

[![tests](https://github.com/victorbarrera1/clientready/actions/workflows/tests.yml/badge.svg)](https://github.com/victorbarrera1/clientready/actions/workflows/tests.yml)
[![license MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![python](https://img.shields.io/badge/python-3.11%2B-blue)
![dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)

![clientready in the terminal](docs/demo.gif)

```bash
uvx --from git+https://github.com/victorbarrera1/clientready clientready init --example
```

No account, no server, no API key. Everything runs on your machine.

> *Resumen en español más abajo.*

## Why

Building the automation is the easy part. Beginners lose money around it:

- **Vague scope.** "Add AI to our inbox" gets quoted as a build, the client expected magic, and nobody can say when it's done.
- **Free extras.** "Can it also send it on WhatsApp?" turns into unpaid weekends.
- **No proof it works.** The final invoice waits while the client "tests it a bit more".
- **Messy handover.** Months later: "it stopped working". Nobody knows which accounts it uses, what is safe to change, or what happens when a run fails. People in the n8n community call the handover [the place where things go wrong](https://community.n8n.io/t/how-do-you-hand-over-n8n-workflows-to-clients-heres-the-format-im-working-on/322030).

`clientready` makes each of those a command, so the professional way is also the fast way. It is the paperwork side of the job; your workflow stays in n8n (or wherever you build it).

## What it does

| Command | What you get | Who it helps |
|---|---|---|
| `clientready triage` | Six green/amber/red checks: measurable outcome, data boundary, human approval, real examples, runnable acceptance, rollback. Tells you what to quote first. | You, before you promise anything |
| `clientready proposal` | `proposal.md`: outcome, included / not included, data used and never used, acceptance checks as the definition of done, milestones and total, monthly support, change policy, sign-off. | The client |
| `clientready change "<request>" --hours 6` | `changes/CR-001.md`: the request in their words, whether the proposal listed it as **not included**, the price at your rate, impact and an approve/decline box. | Your margin |
| `clientready accept` | Runs every acceptance case against your n8n webhook (or a local command), N times each because AI answers vary, and saves `acceptance-report.md` + `.json` with a fingerprint of the exact workflow version. | The final invoice |
| `clientready handover` | A `handover/` folder: `HANDOVER.md`, a cleaned `workflow.json` (secrets and pinned data removed), the acceptance report and the proposal. | The client, and your support retainer |
| `clientready redact workflow.json` | Hides API keys, bearer tokens, Slack/Discord webhook URLs and secret headers before you share an export. | Everyone |

### The handover pack

`HANDOVER.md` is written from the n8n export plus your notes, in English or Spanish:

- **How it runs**: the trigger and the steps in order, in plain words.
- **Accounts to hand over**: every credential by name and which step uses it. Never the secret itself.
- **AI usage register**: each step that sends data to a model, the provider, the model, and the exact fields sent (`body.name`, `body.message`...), with the ones that look like personal data flagged.
- **What you can change** and **what not to touch**, from your notes.
- **When something goes wrong**: whether failures alert anyone, a three-step runbook, the rollback, contacts and support end date.
- **Re-running safely**: the steps that act outside n8n (send, append, post) so nobody duplicates them.
- **Acceptance evidence**: the last result, and a warning if the workflow changed after it passed.
- **Readiness checks**: no error workflow, open webhook, secrets typed into fields, pinned test data, disabled steps, AI output with no check.

Optional: `--ai ollama` or `--ai openai` drafts the "What it does" summary with your own model, labelled as an AI draft. Only step names and the agreed outcome are sent; `--show-ai-payload` prints exactly what goes out.

## Install

Python 3.11 or newer.

```bash
# run without installing (needs uv)
uvx --from git+https://github.com/victorbarrera1/clientready clientready --help

# or install the command
pipx install git+https://github.com/victorbarrera1/clientready
```

## Usage

```bash
mkdir acme-invoices && cd acme-invoices
clientready init --name "Invoice filing" --client "Acme Ltd"   # blank engagement.toml
# ...fill it in during the first call...
clientready triage
clientready proposal                     # -> proposal.md (send it, get it signed)
clientready change "Also file receipts from WhatsApp" --hours 4
export CLIENTREADY_WEBHOOK_URL=https://your-n8n/webhook/acme-invoices
clientready accept                       # -> acceptance-report.md
clientready handover --workflow "Invoice filing.json"
```

Try everything offline first with the example project, a dental clinic that wants web leads sorted and answered:

```bash
clientready init demo --example && cd demo
clientready triage && clientready proposal && clientready accept && clientready handover
```

The example uses `fake_workflow.py`, a simulated workflow, so the acceptance checks run with no n8n and no model.

## Configuration

One file, `engagement.toml`. The example in [`clientready/examples/lead_triage/engagement.toml`](clientready/examples/lead_triage/engagement.toml) shows every field. The important parts:

```toml
[project]
name = "Lead triage assistant"
client = "Sonrisa Dental Clinic"
language = "en"          # "en" or "es" for every client document
currency = "USD"         # CLP, COP and ARS use $1.234.567 style

[scope]
outcome = "Every new website lead is labeled hot, warm or cold within 5 minutes."
out_of_scope = ["WhatsApp or SMS messages"]
human_approval = "Reception reviews every draft and presses Send."
rollback = "Turn the workflow off; leads keep arriving in the inbox."

[acceptance]
runner = "http"                       # or "command", plus command = ["{python}", "script.py"]
url_env = "CLIENTREADY_WEBHOOK_URL"   # the URL stays out of the file
header_env = { "X-Api-Key" = "CLIENTREADY_WEBHOOK_KEY" }
runs = 3                              # run each case 3 times
min_pass_rate = 1.0                   # e.g. 0.67 to allow one miss in three

[[acceptance.cases]]
id = "hot-booking"
input = { name = "Ana", email = "ana@example.com", message = "Can I book Thursday?" }
expect = { label = "hot", draft_created = true }   # subset match; "re:^Hi" for a regex
not_contains = ["$"]                                # it must never quote a price

[handover]
workflow = "workflow.json"   # n8n: workflow menu > Download
safe_to_edit = ["Wording of the reply in 'Draft reply'"]
do_not_touch = ["'Classify lead' prompt"]
```

Exit codes: `triage` returns 2 when any point is red; `accept` returns 1 when a case fails. Both work in CI.

### AI summary

| Flag | Needs |
|---|---|
| `--ai ollama` | Ollama running locally (`OLLAMA_HOST`, `OLLAMA_MODEL`, default `llama3.1:8b`) |
| `--ai openai` | `OPENAI_API_KEY`; any OpenAI-compatible server through `OPENAI_BASE_URL` (Groq, OpenRouter, LM Studio...) |
| `--ai mock` | Nothing. A fixed text, for tests and demos |

## Limits

- Workflow analysis reads **n8n** exports. Make and Zapier are on the roadmap; the proposal, change, acceptance and handover notes work for anything with a webhook or a command.
- Step descriptions in the handover are generated in English; headings and fixed text follow `language`.
- This is not legal advice. The proposal and change orders are plain documents; add your own contract terms where you work.
- Triage is a set of heuristics to start a conversation, not a verdict on the client.

## Contributing

Issues and pull requests are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md): small commits, tests for every change, and no network in tests. Good first issues: Make.com blueprint support, an HTML/PDF export of the documents, more languages.

## Credits

The six triage points follow the [scope triage checklist](https://dev.to/mindtrovert_labs_4be5feba/a-six-point-scope-triage-checklist-for-ai-automation-agencies-6cf) published on DEV. The handover sections grew from the community thread linked above.

## License

[MIT](LICENSE) © Víctor Barrera

---

## Resumen en español

`clientready` es una herramienta de línea de comandos para quien vende automatizaciones con IA (n8n, scripts, webhooks). Con un solo archivo `engagement.toml` genera: la revisión de si el proyecto está listo para cotizar, la propuesta con qué incluye y qué no, órdenes de cambio con precio para los pedidos extra, pruebas de aceptación que se corren contra el flujo real (varias veces, porque la IA no responde siempre igual) y una carpeta de entrega con las cuentas, el registro de uso de IA, qué se puede tocar y qué hacer cuando falla. Los documentos para el cliente salen en inglés o en español (`language = "es"`), y los montos en pesos chilenos se escriben como `$1.500.000 CLP`.

Pruébalo sin instalar nada más que [uv](https://docs.astral.sh/uv/):

```bash
uvx --from git+https://github.com/victorbarrera1/clientready clientready init demo --example
```
