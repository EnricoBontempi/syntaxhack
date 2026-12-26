"""Mette insieme i pezzi secondo la configurazione."""

from dataclasses import dataclass
from typing import Any

import httpx

from app.agenti.base import Strumenti
from app.budget.registro import Registro
from app.config import Config
from app.db import Database
from app.fonti.http import ClienteFonti
from app.fonti.openalex import OpenAlex
from app.grafo.esecutore import Esecutore
from app.llm.client import MASSIMO_INSIEME, ClienteModelli
from app.llm.trasporti import Trasporto, TrasportoAnthropic, TrasportoCoda, TrasportoFinto

# In coda rispondono molti agenti esterni insieme: nessun limite di frequenza da rispettare.
INSIEME_IN_CODA = 60


@dataclass
class Sistema:
    config: Config
    strumenti: Strumenti
    esecutore: Esecutore

    async def chiudi(self) -> None:
        await self.esecutore.chiudi()
        await self.strumenti.fonti.chiudi()
        await self.strumenti.db.chiudi()


def trasporto_modelli(config: Config) -> Trasporto:
    if config.llm_modo == "vivo":
        return TrasportoAnthropic(config.chiave_anthropic, config.url_anthropic)
    if config.llm_modo == "coda":
        return TrasportoCoda(config.dati / "coda")
    from app.finto.copione import rispondi

    return TrasportoFinto(rispondi)


async def costruisci(
    config: Config,
    *,
    modelli: Trasporto | None = None,
    http: httpx.AsyncBaseTransport | None = None,
    dormi: Any = None,
) -> Sistema:
    config.dati.mkdir(parents=True, exist_ok=True)
    db = await Database.apri(config.dati / "talent.db")
    registro = Registro(db, config)
    altri = {"dormi": dormi} if dormi else {}
    if config.fonti_modo == "finto" and http is None:
        from app.finto.fonti import trasporto

        http, altri = trasporto(), {"dormi": _subito}
    fonti = ClienteFonti(
        db, registro, modo=config.fonti_modo, cassette=config.dati / "cassette",
        chiave_openalex=config.chiave_openalex, trasporto=http, **altri,
    )
    cliente = ClienteModelli(
        db, registro, config, modelli or trasporto_modelli(config),
        insieme=INSIEME_IN_CODA if config.llm_modo == "coda" else MASSIMO_INSIEME,
        **({"dormi": dormi} if dormi else {}),
    )
    s = Strumenti(db, registro, config, cliente, fonti, OpenAlex(fonti, config.prezzi))
    return Sistema(config, s, await Esecutore.apri(s, config.dati / "checkpoints.db"))


async def _subito(_: float) -> None:
    """Con le fonti finte non c'è nessun limite di frequenza da rispettare."""
