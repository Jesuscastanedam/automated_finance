"""
Conector con Trade Republic via la librería no oficial `pytr`.

Setup:
- pytr usa la API WebSocket interna de TR. Cambia con frecuencia; si algo deja
  de funcionar, revisar https://github.com/pytr-org/pytr
- Credenciales (TR_PHONE, TR_PIN) viven en .env
- En el primer login pytr pide el código 2FA por la app móvil (input por consola).
  Tras eso guarda cookies en ~/.pytr para reutilizar la sesión.

Devuelve la lista cruda de eventos del timeline; la normalización al schema de
la Sheet se hace en `normalizer.py`.
"""

from __future__ import annotations

import asyncio
from typing import Any

from pytr.account import login
from pytr.timeline import Timeline


class _CollectingTimeline(Timeline):
    """Subclase que captura los eventos en memoria sin escribir a disco."""

    async def run(self) -> list[dict[str, Any]]:
        # tl_loop pone los eventos procesados en self.events
        await self.tl_loop()
        return list(self.events)


async def _fetch_async(phone: str, pin: str, output_path) -> list[dict[str, Any]]:
    tr = login(phone_no=phone, pin=pin, store_credentials=True)
    tl = _CollectingTimeline(
        tr,
        output_path=output_path,
        store_event_database=False,
        scan_for_duplicates=False,
        dump_raw_data=False,
    )
    return await tl.run()


def fetch_events(phone: str, pin: str, work_dir) -> list[dict[str, Any]]:
    """
    Punto de entrada síncrono. `work_dir` es un Path donde Timeline puede
    crear archivos auxiliares (logs, cache); se crea si no existe.
    """
    work_dir.mkdir(parents=True, exist_ok=True)
    try:
        return asyncio.run(_fetch_async(phone, pin, work_dir))
    except RuntimeError as e:
        # Mensajes claros para los modos de fallo más comunes
        msg = str(e).lower()
        if "login" in msg or "auth" in msg or "credentials" in msg:
            raise RuntimeError(
                "Fallo de autenticación con Trade Republic. "
                "Verifica TR_PHONE y TR_PIN en .env, y borra ~/.pytr si quieres reiniciar la sesión."
            ) from e
        raise
