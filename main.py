"""
Orquestador del pipeline: Trade Republic -> normalización -> Google Sheets.

Uso:
    python -m finances.main            (desde la carpeta padre)
    python main.py                     (desde finances/)

Prerequisitos:
- `.env` configurado (ver .env.example)
- `pip install -r requirements.txt`
- Google Sheet compartida con la Service Account

Idempotencia: re-ejecutar no duplica filas — el dedupe se hace por
`id_transaccion` en sheets.append_rows_dedup.
"""

from __future__ import annotations

import sys
from pathlib import Path

from . import config
from .normalizer import normalize
from .sheets import append_rows_dedup
from .sources import trade_republic


def run() -> int:
    print("→ Descargando timeline de Trade Republic...")
    work_dir = Path(config.ROOT) / ".pytr_work"
    events = trade_republic.fetch_events(config.TR_PHONE, config.TR_PIN, work_dir)
    print(f"   {len(events)} eventos recibidos")

    rows = normalize(events)
    print(f"→ {len(rows)} filas normalizadas (con importe)")

    inserted = append_rows_dedup(
        rows,
        sa_json_path=config.GOOGLE_SA_JSON,
        sheet_id=config.SHEET_ID,
        tab=config.SHEET_TAB,
        header=config.SHEET_HEADER,
    )
    print(f"✓ {inserted} filas nuevas insertadas en '{config.SHEET_TAB}'")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(run())
    except RuntimeError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
