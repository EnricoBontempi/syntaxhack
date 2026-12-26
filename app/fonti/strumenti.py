"""`esegui()`: richieste alle fonti in parallelo. Ogni eccezione diventa uno stato."""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any, Literal

from app.fonti.http import ErroreFonte, NonCercato

TEMPO_MASSIMO = 240.0  # comprende le riprove e l'attesa del turno


@dataclass(frozen=True)
class Compito:
    id: str
    lavoro: Callable[[], Awaitable[Any]]
    tempo: float | None = None  # più corto per le fonti che non devono far aspettare le altre


@dataclass(frozen=True)
class Esito:
    id: str
    stato: Literal["ok", "errore", "non_cercato"]
    valore: Any = None
    motivo: str = ""


async def _uno(compito: Compito, tempo: float) -> Esito:
    try:
        async with asyncio.timeout(compito.tempo or tempo):
            return Esito(compito.id, "ok", await compito.lavoro())
    except NonCercato as errore:
        return Esito(compito.id, "non_cercato", motivo=str(errore))
    except TimeoutError:
        return Esito(compito.id, "errore", motivo="tempo scaduto")
    except ErroreFonte as errore:
        return Esito(compito.id, "errore", motivo=str(errore))
    except (KeyError, TypeError, ValueError, AttributeError) as errore:
        return Esito(compito.id, "errore", motivo=f"dati inattesi ({type(errore).__name__})")


async def esegui(compiti: list[Compito], tempo: float = TEMPO_MASSIMO) -> list[Esito]:
    """Risultati in ordine di id. Due compiti con lo stesso id si eseguono una volta sola."""
    unici = {c.id: c for c in compiti}
    return list(await asyncio.gather(*(_uno(unici[i], tempo) for i in sorted(unici))))
