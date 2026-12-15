"""Client-facing text in English and Spanish."""

from __future__ import annotations

STRINGS: dict[str, dict[str, str]] = {
    # proposal
    "proposal_title": {"en": "Proposal: {name}", "es": "Propuesta: {name}"},
    "prepared_for": {"en": "Prepared for", "es": "Preparada para"},
    "prepared_by": {"en": "Prepared by", "es": "Preparada por"},
    "date": {"en": "Date", "es": "Fecha"},
    "valid_until": {"en": "Valid until", "es": "Válida hasta"},
    "outcome": {"en": "The outcome", "es": "El resultado"},
    "included": {"en": "What's included", "es": "Qué incluye"},
    "not_included": {"en": "Not included", "es": "Qué no incluye"},
    "not_included_note": {
        "en": "Anything not listed above is a change and is quoted separately.",
        "es": "Todo lo que no aparece arriba es un cambio y se cotiza aparte.",
    },
    "data": {"en": "Data", "es": "Datos"},
    "data_used": {"en": "Data the automation will use", "es": "Datos que usará la automatización"},
    "data_excluded": {"en": "Data it will never use", "es": "Datos que nunca usará"},
    "human_approval": {"en": "Where a person stays in charge", "es": "Dónde decide una persona"},
    "done_when": {"en": "How we'll know it's done", "es": "Cómo sabremos que está listo"},
    "done_when_intro": {
        "en": "The work is accepted when these checks pass with your own example data. You can re-run them at any time.",
        "es": "El trabajo se acepta cuando estas pruebas pasan con datos de ejemplo suyos. Puede volver a correrlas cuando quiera.",
    },
    "check": {"en": "Check", "es": "Prueba"},
    "expected": {"en": "Expected result", "es": "Resultado esperado"},
    "plan_price": {"en": "Plan and price", "es": "Plan y precio"},
    "milestone": {"en": "Milestone", "es": "Etapa"},
    "weeks": {"en": "Weeks", "es": "Semanas"},
    "price": {"en": "Price", "es": "Precio"},
    "total": {"en": "Total", "es": "Total"},
    "support": {"en": "Ongoing support", "es": "Soporte mensual"},
    "per_month": {"en": "{amount} per month", "es": "{amount} al mes"},
    "response_time": {"en": "Response time", "es": "Tiempo de respuesta"},
    "changes": {"en": "Changes", "es": "Cambios"},
    "changes_text": {
        "en": "New requests get a short written change order with the price before any work starts. Rate: {rate} per hour.",
        "es": "Cada pedido nuevo recibe una orden de cambio escrita con su precio antes de empezar. Valor hora: {rate}.",
    },
    "rollback": {"en": "If something goes wrong", "es": "Si algo falla"},
    "signoff": {"en": "Sign-off", "es": "Aprobación"},
    "signoff_client": {"en": "Client", "es": "Cliente"},
    "signoff_provider": {"en": "Provider", "es": "Proveedor"},
    "signature_line": {"en": "Name, signature and date", "es": "Nombre, firma y fecha"},
    # change orders
    "change_title": {"en": "Change order {id}: {project}", "es": "Orden de cambio {id}: {project}"},
    "request": {"en": "Request", "es": "Pedido"},
    "assessment": {"en": "Assessment", "es": "Evaluación"},
    "cls_out": {
        "en": "Listed as not included in the proposal ({match}).",
        "es": "Aparece como no incluido en la propuesta ({match}).",
    },
    "cls_in": {
        "en": "May already be included ({match}). Check the proposal before charging.",
        "es": "Puede que ya esté incluido ({match}). Revise la propuesta antes de cobrar.",
    },
    "cls_new": {"en": "New request, not covered by the proposal.", "es": "Pedido nuevo, no cubierto por la propuesta."},
    "estimate": {"en": "Estimate", "es": "Estimación"},
    "hours": {"en": "Hours", "es": "Horas"},
    "rate": {"en": "Rate", "es": "Valor hora"},
    "impact": {"en": "Impact", "es": "Impacto"},
    "impact_text": {
        "en": "Adds or changes acceptance checks. Delivery moves by about {days} working day(s).",
        "es": "Agrega o cambia pruebas de aceptación. La entrega se mueve unos {days} día(s) hábiles.",
    },
    "decision": {"en": "Decision", "es": "Decisión"},
    "approve": {"en": "Approved", "es": "Aprobado"},
    "decline": {"en": "Declined", "es": "Rechazado"},
    # acceptance
    "accept_title": {"en": "Acceptance report: {name}", "es": "Informe de aceptación: {name}"},
    "ran_at": {"en": "Ran at", "es": "Fecha de ejecución"},
    "workflow_fingerprint": {"en": "Workflow fingerprint", "es": "Huella del flujo"},
    "result": {"en": "Result", "es": "Resultado"},
    "passed": {"en": "passed", "es": "pasó"},
    "failed": {"en": "failed", "es": "falló"},
    "runs_passed": {"en": "Runs passed", "es": "Corridas que pasaron"},
    "summary_line": {
        "en": "{ok} of {total} checks passed.",
        "es": "{ok} de {total} pruebas pasaron.",
    },
    "details": {"en": "Details", "es": "Detalle"},
    "input": {"en": "Input", "es": "Entrada"},
    "output": {"en": "Last output", "es": "Última salida"},
    "problems": {"en": "Problems", "es": "Problemas"},
    # handover
    "handover_title": {"en": "Handover: {name}", "es": "Entrega: {name}"},
    "what_it_does": {"en": "What it does", "es": "Qué hace"},
    "ai_draft_note": {
        "en": "Draft written with AI ({model}). Check it before sending.",
        "es": "Borrador escrito con IA ({model}). Revíselo antes de enviarlo.",
    },
    "how_it_runs": {"en": "How it runs", "es": "Cómo funciona"},
    "starts_when": {"en": "It starts when", "es": "Empieza cuando"},
    "steps": {"en": "Steps", "es": "Pasos"},
    "accounts": {"en": "Accounts to hand over", "es": "Cuentas que se entregan"},
    "accounts_intro": {
        "en": "Names only. Passwords and keys are never written in this document. The client should own every account below.",
        "es": "Solo nombres. Este documento nunca incluye claves. El cliente debe ser dueño de cada cuenta de esta lista.",
    },
    "account": {"en": "Account", "es": "Cuenta"},
    "name_in_tool": {"en": "Name in n8n", "es": "Nombre en n8n"},
    "used_by": {"en": "Used by", "es": "La usa"},
    "ai_register": {"en": "AI usage register", "es": "Registro de uso de IA"},
    "ai_register_intro": {
        "en": "Every step that sends data to an AI model, and which fields it sends.",
        "es": "Cada paso que envía datos a un modelo de IA, y qué campos envía.",
    },
    "step": {"en": "Step", "es": "Paso"},
    "provider": {"en": "Provider", "es": "Proveedor"},
    "model": {"en": "Model", "es": "Modelo"},
    "fields_sent": {"en": "Fields sent", "es": "Campos enviados"},
    "personal_data": {"en": "May be personal data", "es": "Pueden ser datos personales"},
    "no_ai": {"en": "No step sends data to an AI model.", "es": "Ningún paso envía datos a un modelo de IA."},
    "safe_changes": {"en": "What you can change", "es": "Qué puede cambiar"},
    "safe_to_edit": {"en": "Safe to edit", "es": "Se puede editar"},
    "do_not_touch": {"en": "Do not touch (ask first)", "es": "No tocar (pregunte antes)"},
    "when_fails": {"en": "When something goes wrong", "es": "Cuando algo falla"},
    "alerts_on": {
        "en": "Failed runs trigger the error workflow '{name}', so someone is told.",
        "es": "Las corridas fallidas activan el flujo de error '{name}', así alguien se entera.",
    },
    "alerts_off": {
        "en": "No error workflow is set: a failed run tells nobody. Check the executions list in n8n.",
        "es": "No hay flujo de error: una corrida fallida no avisa a nadie. Revise la lista de ejecuciones en n8n.",
    },
    "runbook_1": {
        "en": "Open the executions list in n8n and find the failed run.",
        "es": "Abra la lista de ejecuciones en n8n y busque la corrida fallida.",
    },
    "runbook_2": {
        "en": "Read the red step's error. Expired accounts are the most common cause: reconnect them under Credentials.",
        "es": "Lea el error del paso en rojo. Lo más común es una cuenta vencida: vuelva a conectarla en Credentials.",
    },
    "runbook_3": {
        "en": "If you can't fix it, turn the workflow off and contact support.",
        "es": "Si no puede arreglarlo, apague el flujo y contacte a soporte.",
    },
    "rerun": {"en": "Re-running safely", "es": "Volver a correr sin duplicar"},
    "rerun_effects": {
        "en": "Re-running a run repeats these steps, which act outside n8n:",
        "es": "Volver a correr una ejecución repite estos pasos, que actúan fuera de n8n:",
    },
    "rerun_none": {
        "en": "No step acts outside n8n, so re-running is safe.",
        "es": "Ningún paso actúa fuera de n8n, así que volver a correr es seguro.",
    },
    "rerun_tip": {
        "en": "Before re-running, check that the first attempt did not already do them.",
        "es": "Antes de volver a correr, revise que el primer intento no los haya hecho ya.",
    },
    "contacts": {"en": "Contacts", "es": "Contactos"},
    "support_until": {"en": "Support included until", "es": "Soporte incluido hasta"},
    "evidence": {"en": "Acceptance evidence", "es": "Evidencia de aceptación"},
    "evidence_none": {
        "en": "No acceptance report found. Run 'clientready accept' before handing over.",
        "es": "No hay informe de aceptación. Corra 'clientready accept' antes de entregar.",
    },
    "evidence_match": {
        "en": "The workflow is the same one that passed acceptance.",
        "es": "El flujo es el mismo que pasó la aceptación.",
    },
    "evidence_mismatch": {
        "en": "The workflow changed after acceptance. Run the checks again.",
        "es": "El flujo cambió después de la aceptación. Vuelva a correr las pruebas.",
    },
    "readiness": {"en": "Readiness checks", "es": "Revisión antes de entregar"},
    "readiness_ok": {"en": "No problems found.", "es": "No se encontraron problemas."},
    "files": {"en": "Files in this handover", "es": "Archivos de esta entrega"},
}


def t(language: str, key: str, **values: object) -> str:
    entry = STRINGS[key]
    text = entry.get(language) or entry["en"]
    return text.format(**values) if values else text


def money(amount: float, currency: str) -> str:
    if float(amount).is_integer():
        number = f"{int(amount):,}"
    else:
        number = f"{amount:,.2f}"
    if currency in ("CLP", "COP", "ARS"):
        number = number.replace(",", "_").replace(".", ",").replace("_", ".")
        return f"${number} {currency}"
    return f"{number} {currency}"
