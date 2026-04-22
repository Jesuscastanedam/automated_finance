"""
Cliente de Google Sheets con gspread + Service Account.

Setup:
1. Crear un proyecto en Google Cloud Console, habilitar Google Sheets API y
   Google Drive API.
2. Crear una Service Account, generar una clave JSON y descargarla. Guardar la
   ruta absoluta en GOOGLE_SA_JSON dentro de .env.
3. Compartir el spreadsheet destino con el email `client_email` del JSON
   (permiso Editor).
4. Poner el ID del spreadsheet en SHEET_ID (el trozo del URL entre /d/ y /edit).

La función `append_rows_dedup` es idempotente: lee la columna `id_transaccion`
existente y sólo inserta filas cuyo id no esté ya presente.
"""

from __future__ import annotations

from typing import Iterable, Sequence

import gspread
from google.oauth2.service_account import Credentials

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


def _open_tab(sa_json_path: str, sheet_id: str, tab: str, header: Sequence[str]):
    creds = Credentials.from_service_account_file(sa_json_path, scopes=SCOPES)
    client = gspread.authorize(creds)
    ss = client.open_by_key(sheet_id)
    try:
        ws = ss.worksheet(tab)
    except gspread.WorksheetNotFound:
        ws = ss.add_worksheet(title=tab, rows=1000, cols=max(10, len(header)))
        ws.append_row(list(header), value_input_option="USER_ENTERED")
        return ws

    # Asegura la fila de cabecera si la pestaña está vacía
    first_row = ws.row_values(1)
    if not first_row:
        ws.append_row(list(header), value_input_option="USER_ENTERED")
    return ws


def append_rows_dedup(
    rows: Iterable[Sequence],
    sa_json_path: str,
    sheet_id: str,
    tab: str,
    header: Sequence[str],
    id_column: str = "id_transaccion",
) -> int:
    """
    Inserta `rows` saltando aquellas cuyo id_transaccion ya esté en la Sheet.
    Devuelve el número de filas realmente insertadas.
    """
    rows = list(rows)
    if not rows:
        return 0

    ws = _open_tab(sa_json_path, sheet_id, tab, header)

    id_idx = list(header).index(id_column)
    try:
        existing_col = ws.col_values(id_idx + 1)[1:]  # salta cabecera
    except gspread.exceptions.APIError:
        existing_col = []
    existing_ids = set(existing_col)

    new_rows = [list(r) for r in rows if str(r[id_idx]) not in existing_ids]
    if not new_rows:
        return 0

    ws.append_rows(new_rows, value_input_option="USER_ENTERED")
    return len(new_rows)
