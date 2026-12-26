"""Il server: API, eventi dal vivo e interfaccia, in un solo processo."""

import asyncio
import logging
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request, Response

from app.api import accesso, dettagli, eventi, ricerche
from app.api.link import ControlloLink
from app.avvio import Sistema, costruisci
from app.config import RADICE, Config
from app.privacy import cancella_vecchi

log = logging.getLogger("talent_dossier")
UN_GIORNO = 24 * 3600


async def _pulizia(s: Sistema) -> None:
    """All'avvio e ogni 24 ore: via ciò che ha più di 90 giorni (A15)."""
    while True:
        try:
            tolte = await cancella_vecchi(s.strumenti.db, s.config.dati)
            await s.strumenti.fonti.cancella_scadute()
            log.info("pulizia: %d ricerche scadute cancellate", tolte)
        except Exception as errore:
            log.error("pulizia non riuscita: %s", type(errore).__name__)
        await asyncio.sleep(UN_GIORNO)


def crea_app(
    config: Config | None = None, costruttore: Callable[[Config], Any] = costruisci
) -> FastAPI:
    config = config or Config.da_ambiente()
    config.controlla()

    @asynccontextmanager
    async def vita(app: FastAPI) -> AsyncIterator[None]:
        logging.basicConfig(level=logging.INFO)
        logging.getLogger("httpx").setLevel(logging.WARNING)  # gli indirizzi possono avere nomi
        s = await costruttore(config)
        app.state.sistema, app.state.freno = s, accesso.Freno()
        app.state.link = ControlloLink()
        await s.esecutore.riprendi_tutte()
        pulizia = asyncio.create_task(_pulizia(s))
        try:
            yield
        finally:
            pulizia.cancel()
            await app.state.link.chiudi()
            await s.chiudi()

    app = FastAPI(title="Talent Dossier", lifespan=vita, docs_url=None, redoc_url=None,
                  openapi_url=None)

    @app.middleware("http")
    async def intestazioni(request: Request, segui: Callable[[Request], Any]) -> Response:
        r: Response = await segui(request)
        r.headers["X-Robots-Tag"] = "noindex, nofollow"
        r.headers["X-Content-Type-Options"] = "nosniff"
        r.headers["Referrer-Policy"] = "no-referrer"
        r.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
            "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        )
        if request.url.path.startswith("/api/") and "cache-control" not in r.headers:
            r.headers["Cache-Control"] = "no-store"
        return r

    @app.get("/salute")
    async def salute(request: Request) -> dict[str, str]:
        await request.app.state.sistema.strumenti.db.riga("SELECT 1")
        return {"stato": "ok"}

    @app.get("/api/rimozione")
    async def rimozione() -> dict[str, str]:
        return {"contatto": config.contatto_rimozione}

    app.include_router(accesso.rotte)
    app.include_router(ricerche.rotte)
    app.include_router(eventi.rotte)
    app.include_router(dettagli.rotte)
    interfaccia = RADICE / "web" / "dist"
    if interfaccia.is_dir():
        app.frontend("/", directory=interfaccia, fallback="index.html")
    return app
