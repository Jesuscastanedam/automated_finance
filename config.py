"""
Carga variables de entorno desde .env y expone constantes del proyecto.

Setup:
1. Copiar .env.example a .env
2. Rellenar TR_PHONE, TR_PIN, GOOGLE_SA_JSON, SHEET_ID, SHEET_TAB
3. El .env NUNCA se sube al repo (ver .gitignore)
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")


def _required(key: str) -> str:
    val = os.getenv(key)
    if not val:
        raise RuntimeError(f"Falta variable de entorno requerida: {key} (revisa .env)")
    return val


TR_PHONE: str = _required("TR_PHONE")
TR_PIN: str = _required("TR_PIN")

GOOGLE_SA_JSON: str = _required("GOOGLE_SA_JSON")
SHEET_ID: str = _required("SHEET_ID")
SHEET_TAB: str = os.getenv("SHEET_TAB", "Movimientos")

SHEET_HEADER = [
    "fecha",
    "banco",
    "tipo",
    "descripcion",
    "monto",
    "moneda",
    "categoria",
    "id_transaccion",
]
