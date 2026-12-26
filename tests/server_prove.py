"""Il server vero per le prove nel browser, con guasti a comando. Non fa parte del prodotto:
si avvia solo con `uvicorn --factory tests.server_prove:crea`."""

import asyncio
from typing import Any

import httpx
from fastapi import FastAPI

from app.avvio import Sistema, costruisci
from app.config import Config
from app.finto.fonti import FontiFinte
from app.finto.vetrina import recita
from app.llm.trasporti import Domanda, TrasportoFinto
from app.main import crea_app

SCENARI: dict[str, set[str]] = {
    "normale": set(), "lento": set(), "nessuno": set(), "guasto": set(),
    "senza_paper": {"openalex_paper"}, "senza_fonti": {"openalex", "hal", "theses_fr"},
}


def crea() -> FastAPI:
    fonti, ora = FontiFinte(), {"scenario": "normale"}

    async def copione(d: Domanda) -> Any:
        if ora["scenario"] == "lento":
            await asyncio.sleep(1.2)
        if ora["scenario"] == "guasto" and d.agente == "scrematura":
            raise RuntimeError("guasto di prova")
        r = recita(d)
        if ora["scenario"] == "nessuno" and d.agente == "competenza":
            for x in r.get("esiti", []):
                x.update(esito="non_trovato", prove=[], motivo="No public evidence shows it.")
            if "revisioni" in r:
                r["revisioni"] = []
        return r

    async def costruttore(c: Config) -> Sistema:
        async def subito(_: float) -> None:
            return None

        return await costruisci(
            c, modelli=TrasportoFinto(copione), http=httpx.MockTransport(fonti), dormi=subito
        )

    app = crea_app(None, costruttore)

    async def cambia(nome: str) -> dict[str, str]:
        fonti.guaste = SCENARI[nome]
        ora["scenario"] = nome
        return {"scenario": nome}

    app.add_api_route("/api/prove/{nome}", cambia, methods=["POST"])
    # L'interfaccia risponde a ogni indirizzo: la via di prova deve venire prima.
    app.router.routes.insert(0, app.router.routes.pop())
    return app
