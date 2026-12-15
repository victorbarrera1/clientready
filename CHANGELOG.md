# Changelog

All notable changes to this project are written here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Fixed

- `change` prints the total with the currency format (`$1.500.000 CLP`) instead of scientific notation for large amounts.
- Amounts with decimals in CLP, COP and ARS use a decimal comma (`$62.502,50 CLP`).
- `accept --case` with an unknown case id now stops with an error, instead of saving an empty report marked as passed over the last one.

## [0.1.0] - 2026-12-15

### Added

- `engagement.toml`: one file for scope, price, acceptance cases and handover notes, with validation that lists every problem at once.
- `triage`: six green/amber/red scope checks and what to quote first.
- `proposal`: client proposal in Markdown, in English or Spanish.
- `change`: priced change orders that say when a request was listed as not included.
- `accept`: acceptance checks against an n8n webhook or a local command, repeated runs with a minimum pass rate, and a report tied to the workflow fingerprint.
- `handover`: handover pack from an n8n export with accounts, AI usage register, runbook, safe re-runs, acceptance evidence and readiness checks.
- `redact`: hides API keys, tokens, secret headers and Slack/Discord webhook URLs in exports.
- Optional AI summary with Ollama or any OpenAI-compatible server, using your own key.
- Example project (dental clinic lead triage) that runs offline.

[Unreleased]: https://github.com/victorbarrera1/clientready/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/victorbarrera1/clientready/releases/tag/v0.1.0
