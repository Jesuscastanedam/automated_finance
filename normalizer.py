"""
Normaliza eventos crudos de pytr al schema unificado de la Sheet:

    fecha | banco | tipo | descripcion | monto | moneda | categoria | id_transaccion

Categorización: diccionario simple de palabras clave sobre la descripción.
Ampliable sin tocar el resto del pipeline.
"""

from __future__ import annotations

from typing import Any, Iterable

BANCO = "Trade Republic"

# Mapeo eventType (pytr) -> categoría base.
# Si un evento no matchea aquí, caemos al diccionario de palabras clave.
EVENT_TYPE_CATEGORY = {
    "INCOMING_TRANSFER": "Transferencia",
    "INCOMING_TRANSFER_DELEGATION": "Transferencia",
    "PAYMENT_INBOUND_SEPA_DIRECT_DEBIT": "Transferencia",
    "PAYMENT_INBOUND_GOOGLE_PAY": "Transferencia",
    "OUTGOING_TRANSFER": "Transferencia",
    "OUTGOING_TRANSFER_DELEGATION": "Transferencia",
    "INTEREST_PAYOUT": "Intereses",
    "INTEREST_PAYOUT_CREATED": "Intereses",
    "CREDIT": "Dividendo",
    "ssp_corporate_action_invoice_cash": "Dividendo",
    "ORDER_EXECUTED": "Inversión",
    "TRADE_INVOICE": "Inversión",
    "trading_trade_executed": "Inversión",
    "SAVINGS_PLAN_EXECUTED": "Inversión",
    "trading_savingsplan_executed": "Inversión",
    "benefits_saveback_execution": "Saveback",
    "benefits_spare_change_execution": "RoundUp",
    "TAX_REFUND": "Impuestos",
    "TAX_CORRECTION": "Impuestos",
}

# Palabras clave -> categoría. Match case-insensitive sobre la descripción.
KEYWORD_CATEGORY = [
    ("supermerc", "Alimentación"),
    ("mercadona", "Alimentación"),
    ("carrefour", "Alimentación"),
    ("lidl", "Alimentación"),
    ("amazon", "Compras"),
    ("aliexpress", "Compras"),
    ("netflix", "Suscripciones"),
    ("spotify", "Suscripciones"),
    ("hbo", "Suscripciones"),
    ("uber", "Transporte"),
    ("cabify", "Transporte"),
    ("renfe", "Transporte"),
    ("repsol", "Transporte"),
    ("cepsa", "Transporte"),
    ("iberdrola", "Hogar"),
    ("endesa", "Hogar"),
    ("movistar", "Hogar"),
    ("vodafone", "Hogar"),
    ("alquiler", "Hogar"),
    ("dividendo", "Dividendo"),
    ("interés", "Intereses"),
    ("interes", "Intereses"),
]


def _categorize(event_type: str | None, descripcion: str) -> str:
    if event_type and event_type in EVENT_TYPE_CATEGORY:
        return EVENT_TYPE_CATEGORY[event_type]
    desc_lower = descripcion.lower()
    for kw, cat in KEYWORD_CATEGORY:
        if kw in desc_lower:
            return cat
    return "Sin categorizar"


def _amount(event: dict[str, Any]) -> tuple[float | None, str]:
    amount = event.get("amount") or {}
    value = amount.get("value")
    currency = amount.get("currency") or "EUR"
    return (float(value) if value is not None else None, currency)


def _description(event: dict[str, Any]) -> str:
    title = event.get("title") or ""
    subtitle = event.get("subtitle") or ""
    return f"{title} — {subtitle}".strip(" —") or event.get("eventType", "")


def normalize(events: Iterable[dict[str, Any]]) -> list[list[Any]]:
    """
    Convierte los eventos pytr en filas listas para la Sheet (en el orden de
    SHEET_HEADER de config.py). Filtra eventos sin importe (notificaciones,
    documentos, etc.).
    """
    rows: list[list[Any]] = []
    for ev in events:
        monto, moneda = _amount(ev)
        if monto is None or monto == 0:
            continue

        descripcion = _description(ev)
        event_type = ev.get("eventType")
        categoria = _categorize(event_type, descripcion)
        tipo = "ingreso" if monto > 0 else "gasto"
        fecha = (ev.get("timestamp") or "")[:10]
        id_tx = ev.get("id") or f"{event_type}:{ev.get('timestamp')}:{monto}"

        rows.append(
            [fecha, BANCO, tipo, descripcion, monto, moneda, categoria, id_tx]
        )
    return rows
