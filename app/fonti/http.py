# Derivato da Lazarus (src/lazarus/sources/http.py, cache.py, cassettes.py), licenza MIT:
# vedi LICENZE_TERZI.md
"""Letture dalle fonti: limiti di frequenza, riprove, cache, registrazioni, costo.

Ogni lettura finisce con dati e data di lettura, oppure con un ErroreFonte. Mai in silenzio.
"""

import asyncio
import contextlib
import json
import random
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Literal

import httpx

from app.budget.registro import Registro, Rifiuto
from app.config import ModoFonti
from app.db import Database, adesso
from app.ids import impronta, json_canonico
from app.modelli import Agente

DA_RIPROVARE = {429, 500, 502, 503, 504}
ATTESA_MASSIMA = 60.0
GIORNI_CACHE = 7
# (richieste al secondo, richieste insieme, tentativi)
LIMITI: dict[str, tuple[float, int, int]] = {
    "openalex": (5.0, 4, 4),
    "openalex_significato": (1.0, 1, 4),
    "hal": (2.0, 2, 4),
    "theses_fr": (1.0, 1, 3),
    "arxiv": (0.33, 1, 3),
}


class ErroreFonte(Exception):
    """La fonte non ha risposto come doveva, dopo le riprove."""

    def __init__(self, messaggio: str = "", costo_ignoto: bool = False) -> None:
        super().__init__(messaggio)
        self.costo_ignoto = costo_ignoto


class NonCercato(Exception):
    """La richiesta non è partita: budget o fermata."""


@dataclass(frozen=True)
class Lettura:
    dati: Any
    letta: str
    da_cache: bool


@dataclass(frozen=True)
class Chi:
    """Per conto di chi si legge: serve al registro della spesa."""

    ricerca_id: str
    agente: Agente
    fase: Literal["iniziale", "dopo"] = "iniziale"
    persona_id: str | None = None


class Frequenza:
    """Distanzia le richieste di almeno 1/ritmo secondi."""

    def __init__(self, ritmo: float, dormi: Callable[[float], Awaitable[None]]) -> None:
        self._passo, self._dormi = 1.0 / ritmo, dormi
        self._prossima = 0.0
        self._lock = asyncio.Lock()

    async def aspetta(self) -> None:
        async with self._lock:
            adesso_ = time.monotonic()
            inizio = max(adesso_, self._prossima)
            self._prossima = inizio + self._passo
        if inizio > adesso_:
            await self._dormi(inizio - adesso_)


def _ms(inizio: float) -> int:
    return round((time.monotonic() - inizio) * 1000)


def _motivo(fonte: str, errore: ErroreFonte) -> str:
    return str(errore).removeprefix(f"{fonte}: ")


def _quanti(dati: Any) -> int | None:
    """Quante schede contiene la risposta, se è un elenco."""
    if not isinstance(dati, dict):
        return None
    interna = dati.get("response")
    dentro = interna if isinstance(interna, dict) else dati
    possibili = (dentro.get(k) for k in ("results", "docs", "theses"))
    elenco = next((v for v in possibili if isinstance(v, list)), None)
    return None if elenco is None else len(elenco)


class ClienteFonti:
    def __init__(
        self,
        db: Database,
        registro: Registro,
        *,
        modo: ModoFonti = "vivo",
        cassette: Path | None = None,
        chiave_openalex: str = "",
        trasporto: httpx.AsyncBaseTransport | None = None,
        dormi: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self.db, self.registro, self.modo = db, registro, modo
        self.chiave_openalex = chiave_openalex
        self._cassette = cassette
        self._dormi = dormi
        self._http = httpx.AsyncClient(
            transport=trasporto,
            timeout=45.0,
            follow_redirects=True,
            headers={"User-Agent": "talent-dossier/0.1"},
        )
        self._frequenze = {f: Frequenza(ritmo, dormi) for f, (ritmo, _, _) in LIMITI.items()}
        self._in_volo: dict[str, asyncio.Lock] = {}  # la stessa lettura si paga una volta sola
        self._insieme = {f: asyncio.Semaphore(n) for f, (_, n, _) in LIMITI.items()}

    async def chiudi(self) -> None:
        await self._http.aclose()

    async def leggi(
        self,
        chi: Chi,
        fonte: str,
        url: str,
        parametri: dict[str, str] | None = None,
        *,
        costo: float = 0.0,
        formato: Literal["json", "testo"] = "json",
        limite: str | None = None,
    ) -> Lettura:
        # La chiave API non è tra i parametri: non può finire in cache, log o registrazioni.
        chiave = impronta(json_canonico([url, sorted((parametri or {}).items())]))
        async with self._in_volo.setdefault(chiave, asyncio.Lock()):
            return await self._leggi(
                chi, fonte, url, parametri, costo, formato, limite or fonte, chiave
            )

    async def _leggi(
        self, chi: Chi, fonte: str, url: str, parametri: dict[str, str] | None, costo: float,
        formato: str, limite: str, chiave: str,
    ) -> Lettura:
        if self.modo != "finto" and (trovata := await self._da_cache(chiave)):
            await self._racconta(chi, fonte, "ok", cache=True, risultati=_quanti(trovata.dati))
            return trovata
        if self.modo == "ripeti":
            try:
                registrata = self._da_cassetta(fonte, chiave)
            except ErroreFonte as errore:
                await self._racconta(chi, fonte, "errore", motivo=_motivo(fonte, errore))
                raise
            await self._racconta(chi, fonte, "ok", cache=True, risultati=_quanti(registrata.dati))
            return registrata
        voce = await self.registro.chiave_libera(f"fonte/{chi.ricerca_id}/{chi.agente}/{chiave}")
        esito = await self.registro.prenota(
            chi.ricerca_id, chi.agente, costo, voce, voce="fonte", fase=chi.fase,
            persona_id=chi.persona_id,
        )
        if isinstance(esito, Rifiuto):
            await self._racconta(chi, fonte, "non_cercato", motivo=esito.motivo)
            raise NonCercato(esito.motivo)
        inizio = time.monotonic()
        try:
            dati = await self._scarica(chi, fonte, url, parametri, formato, limite)
        except ErroreFonte as errore:
            # Senza una risposta chiara non si sa se la lettura è stata pagata.
            if errore.costo_ignoto and costo:
                await self.registro.chiudi_sconosciuta(voce)
            else:
                await self.registro.rilascia(voce)
            await self._racconta(
                chi, fonte, "errore", motivo=_motivo(fonte, errore), ms=_ms(inizio)
            )
            raise
        except BaseException:
            if fonte == "openalex":  # le altre fonti sono gratuite: il costo si conosce, è zero
                await self.registro.chiudi_sconosciuta(voce)
            else:
                await self.registro.chiudi(voce, 0.0)
            await self._racconta(chi, fonte, "errore", motivo="tempo scaduto", ms=_ms(inizio))
            raise
        await self.registro.chiudi(voce, self._costo_vero(dati, costo))
        letta = adesso()
        if self.modo != "finto":
            await self.db.esegui(
                "INSERT OR REPLACE INTO cache_http VALUES(?,?,?,?)",
                chiave, fonte, json.dumps(dati, ensure_ascii=False), letta,
            )
        if self.modo == "registra":
            self._registra(fonte, chiave, dati, letta)
        await self._racconta(chi, fonte, "ok", ms=_ms(inizio), risultati=_quanti(dati))
        return Lettura(dati, letta, False)

    async def _racconta(
        self, chi: Chi, fonte: str, stato: str, *, motivo: str = "", ms: int | None = None,
        cache: bool = False, risultati: int | None = None,
    ) -> None:
        """Una lettura conclusa, per chi osserva. Mai l'indirizzo: può contenere nomi."""
        await self.db.evento(
            chi.ricerca_id, "consulta", archivio=fonte, agente=chi.agente, persona=chi.persona_id,
            stato=stato, motivo=motivo, ms=ms, cache=cache, risultati=risultati,
        )

    @staticmethod
    def _costo_vero(dati: Any, previsto: float) -> float:
        if isinstance(dati, dict) and isinstance(dati.get("meta"), dict):
            vero = dati["meta"].get("cost_usd")
            if isinstance(vero, (int, float)):
                return float(vero)
        return previsto

    async def _scarica(
        self, chi: Chi, fonte: str, url: str, parametri: dict[str, str] | None, formato: str,
        limite: str,
    ) -> Any:
        intestazioni, segreti = self._autorizza(fonte, url)
        tentativi = LIMITI[limite][2]
        motivo, ignoto = "", False
        for n in range(1, tentativi + 1):
            attesa = min(2.0**n, 20.0) * random.uniform(0.5, 1.0)
            async with self._insieme[limite]:
                await self._frequenze[limite].aspetta()
                try:
                    r = await self._http.get(
                        url, params={**(parametri or {}), **segreti}, headers=intestazioni
                    )
                except httpx.HTTPError as errore:
                    # Solo il tipo: il messaggio potrebbe contenere l'indirizzo con la chiave.
                    motivo = type(errore).__name__
                    ignoto = ignoto or not isinstance(errore, httpx.ConnectError)
                    r = None
            if r is not None:
                if r.status_code == 200:
                    if formato == "testo":
                        return r.text
                    try:
                        return r.json()
                    except ValueError:
                        motivo, ignoto = "risposta illeggibile", True
                else:
                    motivo = f"HTTP {r.status_code}"
                    ignoto = ignoto or r.status_code >= 500
                    if r.status_code == 429 and "daily_budget" in r.text:
                        raise ErroreFonte(f"{fonte}: quota giornaliera finita")
                    if r.status_code not in DA_RIPROVARE:
                        break
                    with contextlib.suppress(KeyError, ValueError):
                        attesa = min(float(r.headers["Retry-After"]), ATTESA_MASSIMA)
            if n < tentativi:
                await self.db.evento(
                    chi.ricerca_id, "riprova", agente=chi.agente, persona=chi.persona_id,
                    archivio=fonte, motivo=motivo, attesa=round(attesa, 1),
                )
                await self._dormi(attesa)
        raise ErroreFonte(f"{fonte}: {motivo}", costo_ignoto=ignoto)

    def _autorizza(self, fonte: str, url: str) -> tuple[dict[str, str], dict[str, str]]:
        if fonte != "openalex" or not self.chiave_openalex:
            return {}, {}
        if url.startswith("https://content.openalex.org/"):
            return {}, {"api_key": self.chiave_openalex}
        return {"Authorization": f"Bearer {self.chiave_openalex}"}, {}

    async def _da_cache(self, chiave: str) -> Lettura | None:
        limite = (datetime.now(UTC) - timedelta(days=GIORNI_CACHE)).isoformat(timespec="seconds")
        r = await self.db.riga(
            "SELECT dati, letta FROM cache_http WHERE chiave=? AND letta>=?", chiave, limite
        )
        return Lettura(json.loads(r["dati"]), r["letta"], True) if r else None

    async def cancella_scadute(self) -> int:
        limite = (datetime.now(UTC) - timedelta(days=GIORNI_CACHE)).isoformat(timespec="seconds")
        return await self.db.esegui("DELETE FROM cache_http WHERE letta<?", limite)

    def _file(self, fonte: str, chiave: str) -> Path:
        if self._cassette is None:
            raise ErroreFonte("manca la cartella delle registrazioni")
        return self._cassette / fonte / f"{chiave}.json"

    def _registra(self, fonte: str, chiave: str, dati: Any, letta: str) -> None:
        file = self._file(fonte, chiave)
        file.parent.mkdir(parents=True, exist_ok=True)
        bozza = file.with_suffix(".tmp")
        bozza.write_text(
            json.dumps({"letta": letta, "dati": dati}, ensure_ascii=False), encoding="utf-8"
        )
        bozza.replace(file)

    def _da_cassetta(self, fonte: str, chiave: str) -> Lettura:
        file = self._file(fonte, chiave)
        if not file.exists():
            raise ErroreFonte(f"{fonte}: richiesta mai registrata")
        r = json.loads(file.read_text(encoding="utf-8"))
        return Lettura(r["dati"], r["letta"], True)
