"""Avanzamento dal vivo. Gli eventi sono righe di tabella: dopo una riconnessione si riparte
dall'ultimo ricevuto, senza buchi."""

import asyncio
import json
from collections.abc import AsyncIterable
from typing import Annotated

from fastapi import APIRouter, Header, Query
from fastapi.sse import EventSourceResponse, ServerSentEvent

from app.api.accesso import Accesso
from app.api.ricerche import Uso, trova
from app.grafo.esecutore import CONCLUSE

rotte = APIRouter()
PAUSA = 0.5


@rotte.get("/api/ricerche/{ricerca_id}/eventi", response_class=EventSourceResponse)
async def eventi(
    ricerca_id: str,
    ruolo: Accesso,
    s: Uso,
    last_event_id: Annotated[int | None, Header()] = None,
    dopo: Annotated[int, Query(ge=0)] = 0,
) -> AsyncIterable[ServerSentEvent]:
    await trova(s, ricerca_id, ruolo)
    ultimo = last_event_id if last_event_id is not None else dopo
    while True:
        ricerca = await s.strumenti.db.ricerca(ricerca_id)
        righe = await s.strumenti.db.righe(
            "SELECT * FROM eventi WHERE ricerca_id=? AND id>? ORDER BY id LIMIT 200",
            ricerca_id, ultimo,
        )
        for r in righe:
            ultimo = r["id"]
            yield ServerSentEvent(
                id=str(r["id"]),
                data={"tipo": r["tipo"], "quando": r["quando"], **json.loads(r["dati"])},
            )
        if not righe:
            # Lo stato si legge prima degli eventi: se è concluso, non ne arrivano altri.
            if ricerca is None or ricerca["stato"] in CONCLUSE:
                yield ServerSentEvent(event="fine", data={})
                return
            await asyncio.sleep(PAUSA)
