"""Nessun test può spendere o uscire in rete: chiavi tolte, connessioni bloccate."""

import json
import os
import socket
from collections.abc import AsyncIterator, Callable
from pathlib import Path
from typing import Any

import httpx
import pytest

from app.avvio import Sistema, costruisci
from app.config import RADICE, Config
from app.finto.copione import rispondi
from app.finto.fonti import FontiFinte
from app.llm.trasporti import Domanda, TrasportoFinto
from app.modelli import Requisito

for _nome in list(os.environ):
    if _nome.endswith(("_API_KEY", "_AUTH_TOKEN", "_PASSWORD")):
        del os.environ[_nome]

ESEMPIO = (RADICE / "esempi/cfd_turbomachinery.md").read_text("utf-8")
TITOLO, TESTO = ESEMPIO.split("\n", 1)


@pytest.fixture(autouse=True)
def senza_rete(monkeypatch: pytest.MonkeyPatch) -> None:
    vera = socket.socket.connect

    def bloccata(self: socket.socket, indirizzo: Any) -> Any:
        if self.family in (socket.AF_INET, socket.AF_INET6):
            raise AssertionError(f"un test ha provato a uscire in rete: {indirizzo}")
        return vera(self, indirizzo)

    monkeypatch.setattr(socket.socket, "connect", bloccata)


async def subito(_: float) -> None:
    return None


class Mondo:
    """Il prodotto intero con modelli e fonti finti."""

    def __init__(self, sistema: Sistema, modelli: TrasportoFinto, fonti: FontiFinte) -> None:
        self.sistema, self.modelli, self.fonti = sistema, modelli, fonti
        self.s = sistema.strumenti
        self.db = sistema.strumenti.db
        self.esecutore = sistema.esecutore

    async def nuova(self, modo: str = "completa", testo: str = TESTO) -> str:
        rid = await self.esecutore.nuova(TITOLO.strip("# "), testo, modo)
        await self.esecutore.aspetta(rid)
        return rid

    async def conferma(self, rid: str) -> None:
        assert await self.esecutore.conferma(rid, await self.db.leggi(Requisito, rid))
        await self.esecutore.aspetta(rid)

    async def ricerca(self, modo: str = "completa") -> str:
        rid = await self.nuova(modo)
        await self.conferma(rid)
        return rid

    async def dossier(self, rid: str) -> dict[str, Any]:
        r = await self.db.riga("SELECT dati FROM dossier WHERE ricerca_id=?", rid)
        assert r is not None, "il dossier non c'è"
        return json.loads(r["dati"])

    async def stato(self, rid: str) -> str:
        r = await self.db.ricerca(rid)
        assert r is not None
        return r["stato"]

    def chiamate(self, agente: str) -> list[Domanda]:
        return [d for d in self.modelli.chiamate if d.agente == agente]


@pytest.fixture
async def crea(tmp_path: Path) -> AsyncIterator[Callable[..., Any]]:
    aperti: list[Sistema] = []

    async def fabbrica(
        copione: Callable[[Domanda], Any] = rispondi, guaste: tuple[str, ...] = (),
        cartella: str = "dati", opere: Any = None, **limiti: Any,
    ) -> Mondo:
        config = Config(dati=tmp_path / cartella, senza_password=True)
        for percorso, valore in limiti.items():
            dove = config.limiti
            *su, ultimo = percorso.split("__")
            for pezzo in su:
                dove = dove[pezzo]
            dove[ultimo] = valore
        modelli, fonti = TrasportoFinto(copione), FontiFinte(guaste, opere)
        sistema = await costruisci(
            config, modelli=modelli, http=httpx.MockTransport(fonti), dormi=subito
        )
        aperti.append(sistema)
        return Mondo(sistema, modelli, fonti)

    yield fabbrica
    for s in aperti:
        await s.chiudi()
