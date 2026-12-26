"""Esegue le ricerche: massimo due insieme, riprese dopo un'interruzione, mai ripagate."""

import asyncio
import json
import logging
from pathlib import Path
from typing import Any

import aiosqlite
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.types import Command

from app import dossier
from app.agenti.base import Strumenti
from app.db import adesso
from app.grafo.ricerca import grafo_ricerca
from app.ids import id_ricerca
from app.modelli import Requisito

log = logging.getLogger("talent_dossier.esecutore")
INSIEME, RIPROVE = 2, 2
IN_CORSO = ("requisiti", "in_corso")
CONCLUSE = ("finita", "non_partita", "senza_fonti", "annullata", "guasta")


class ServiziAssenti(Exception):
    """Su questo server mancano modelli o fonti veri: non si ripiega su risposte inventate."""


class GiaInCorso(Exception):
    """La stessa ricerca sta già lavorando: non se ne avvia una seconda per sbaglio."""

    def __init__(self, ricerca_id: str) -> None:
        super().__init__(ricerca_id)
        self.ricerca_id = ricerca_id


class Esecutore:
    """`demo`: strumenti finti accanto a quelli veri. Ogni ricerca usa sempre i suoi: una vera
    non può proseguire con risposte inventate, né il contrario."""

    def __init__(
        self, s: Strumenti, conn: aiosqlite.Connection, demo: Strumenti | None = None
    ) -> None:
        self.s, self._conn = s, conn
        self.demo = s if s.config.llm_modo == "finto" else demo
        self._memoria = AsyncSqliteSaver(
            conn, serde=JsonPlusSerializer(allowed_msgpack_modules=[])
        )
        self.grafo = grafo_ricerca(s, self._memoria)
        self._grafo_demo = (
            self.grafo if self.demo is s
            else grafo_ricerca(self.demo, self._memoria) if self.demo else None
        )
        self._posti = asyncio.Semaphore(INSIEME)
        self._attivita: dict[str, asyncio.Task[None]] = {}

    @classmethod
    async def apri(
        cls, s: Strumenti, file: Path, demo: Strumenti | None = None
    ) -> "Esecutore":
        conn = await aiosqlite.connect(file)
        await conn.execute("PRAGMA busy_timeout=5000")
        esecutore = cls(s, conn, demo)
        await esecutore._memoria.setup()
        return esecutore

    async def chiudi(self) -> None:
        """Le ricerche in corso si interrompono: all'avvio ripartono dall'ultimo passo concluso."""
        attive = [t for t in self._attivita.values() if not t.done()]
        for t in attive:
            t.cancel()
        await asyncio.gather(*attive, return_exceptions=True)
        await self._conn.close()

    def strumenti_per(self, finta: bool) -> Strumenti | None:
        """Vuoto se questo server non ha ciò che serve a quel tipo di ricerca."""
        if finta:
            return self.demo
        return None if self.s.config.llm_modo == "finto" else self.s

    # --- comandi --------------------------------------------------------------------------------

    async def nuova(
        self, titolo: str, testo: str, modo: str, *, finta: bool | None = None, chiave: str = "",
        ripeti: bool = True,
    ) -> str:
        """`chiave`: lo stesso invio ripetuto restituisce la stessa ricerca. Senza `ripeti`, una
        ricerca uguale ancora al lavoro solleva GiaInCorso."""
        if finta is None:
            finta = self.s.config.llm_modo == "finto"
        strumenti = self.strumenti_per(finta)
        if strumenti is None:
            raise ServiziAssenti
        fonti = "" if finta else strumenti.config.fonti_modo
        ricerca_id = id_ricerca()
        async with self.s.db.transazione() as conn:
            if chiave:
                async with conn.execute(
                    "SELECT ricerca_id FROM avvii WHERE chiave=?", (chiave,)
                ) as c:
                    if vecchia := await c.fetchone():
                        return vecchia[0]
            if not ripeti:
                async with conn.execute(
                    "SELECT id FROM ricerche WHERE titolo=? AND testo=? AND modo=? AND fermata=0 "
                    "AND stato IN (?,?) AND COALESCE(json_extract(dati,'$.finta'),0)=?",
                    (titolo, testo, modo, *IN_CORSO, int(finta)),
                ) as c:
                    if uguale := await c.fetchone():
                        raise GiaInCorso(uguale[0])
            await conn.execute(
                "INSERT INTO ricerche(id,creata,stato,modo,titolo,testo,dati) "
                "VALUES(?,?,?,?,?,?,?)",
                (ricerca_id, adesso(), "requisiti", modo, titolo, testo,
                 # L'avviso "persone inventate" segue la ricerca, non il server che la mostra.
                 json.dumps({"finta": finta, "modo_fonti": fonti})),
            )
            if chiave:
                await conn.execute("INSERT INTO avvii VALUES(?,?)", (chiave, ricerca_id))
        self._avvia(ricerca_id)
        return ricerca_id

    async def conferma(self, ricerca_id: str, requisiti: list[Requisito]) -> bool:
        """Falso se la ricerca non aspettava una conferma: vale solo la prima."""
        async with self.s.db.transazione() as conn:
            fatta = await conn.execute(
                "UPDATE ricerche SET stato='in_corso', confermata=? "
                "WHERE id=? AND stato='da_confermare'",
                (adesso(), ricerca_id),
            )
            if fatta.rowcount == 0:
                return False
            await conn.execute("DELETE FROM requisiti WHERE ricerca_id=?", (ricerca_id,))
            for r in requisiti:
                await conn.execute(
                    "INSERT INTO requisiti(ricerca_id,id,dati) VALUES(?,?,?)",
                    (ricerca_id, r.id, r.model_dump_json()),
                )
        # Se era ancora in coda la chiusura della prima fase, si aspetta che finisca.
        if (prima := self._attivita.get(ricerca_id)) and not prima.done():
            await asyncio.wait([prima])
        self._avvia(ricerca_id)
        return True

    async def ferma(self, ricerca_id: str) -> str:
        """Non parte altro lavoro; ciò che c'è diventa un dossier parziale."""
        ricerca = await self.s.db.ricerca(ricerca_id)
        assert ricerca is not None
        if ricerca["stato"] in CONCLUSE:
            return ricerca["stato"]
        await self.s.db.aggiorna_ricerca(ricerca_id, fermata=1)
        await self.s.db.evento(ricerca_id, "fermata")
        if ricerca["stato"] == "da_confermare":
            await self.s.db.aggiorna_ricerca(ricerca_id, stato="annullata", finita=adesso())
            await self.s.db.evento(ricerca_id, "passo", passo="annullata")
            return "annullata"
        return "in_chiusura"

    async def riprendi_tutte(self) -> int:
        """All'avvio del server."""
        await self.s.registro.chiudi_orfane()
        sospese = await self.s.db.righe(
            f"SELECT id FROM ricerche WHERE stato IN ({','.join('?' * len(IN_CORSO))}) "
            "ORDER BY creata", *IN_CORSO,
        )
        for r in sospese:
            await self.s.db.evento(r["id"], "ripresa")
            self._avvia(r["id"])
        return len(sospese)

    async def riprova(self, ricerca_id: str) -> bool:
        """Una ricerca guasta riparte dall'ultimo passo concluso."""
        ricerca = await self.s.db.ricerca(ricerca_id)
        if ricerca is None or ricerca["stato"] != "guasta":
            return False
        if self.strumenti_per(bool(ricerca["dati"].get("finta"))) is None:
            raise ServiziAssenti
        stato = "in_corso" if ricerca["confermata"] else "requisiti"
        # Due clic insieme: riparte una volta sola.
        if not await self.s.db.esegui(
            "UPDATE ricerche SET stato=?, finita=NULL WHERE id=? AND stato='guasta'",
            stato, ricerca_id,
        ):
            return False
        await self.s.db.evento(ricerca_id, "ripresa")
        self._avvia(ricerca_id)
        return True

    async def aspetta(self, ricerca_id: str) -> None:
        if attivita := self._attivita.get(ricerca_id):
            await asyncio.wait([attivita])

    # --- esecuzione -----------------------------------------------------------------------------

    def _avvia(self, ricerca_id: str) -> None:
        self._attivita[ricerca_id] = asyncio.create_task(self._esegui(ricerca_id))

    async def _esegui(self, ricerca_id: str) -> None:
        for prova in range(1, RIPROVE + 2):
            try:
                await self._un_tratto(ricerca_id)
                break
            except asyncio.CancelledError:
                raise
            except Exception as errore:
                # Solo il tipo dell'errore: il messaggio potrebbe contenere testi delle fonti.
                log.error("ricerca %s: guasto %s (prova %d)", ricerca_id,
                          type(errore).__name__, prova)
                if prova > RIPROVE:
                    await self._guasta(ricerca_id, type(errore).__name__)
                    return
                await asyncio.sleep(prova)
        ricerca = await self.s.db.ricerca(ricerca_id)
        if ricerca is None or ricerca["stato"] in CONCLUSE:
            await self._memoria.adelete_thread(ricerca_id)

    async def _guasta(self, ricerca_id: str, tipo: str) -> None:
        await self.s.db.aggiorna_ricerca(
            ricerca_id, stato="guasta", finita=adesso(), dati={"motivo_stop": tipo}
        )
        await self.s.db.evento(ricerca_id, "passo", passo="guasta")

    async def _un_tratto(self, ricerca_id: str) -> None:
        """Fino alla conferma, oppure dalla conferma alla fine."""
        config: Any = {
            "configurable": {"thread_id": ricerca_id},
            "max_concurrency": 5,
            "recursion_limit": 40,
        }
        ricerca = await self.s.db.ricerca(ricerca_id)
        if ricerca is None or ricerca["stato"] not in IN_CORSO:
            return
        finta = bool(ricerca["dati"].get("finta"))
        if self.strumenti_per(finta) is None:
            await self._guasta(ricerca_id, "servizi_assenti")
            return
        grafo = self._grafo_demo if finta else self.grafo
        assert grafo is not None
        foto = await grafo.aget_state(config)
        ingresso: Any = None
        if not foto.values:
            ingresso = {"ricerca_id": ricerca_id}
        elif "conferma" in foto.next:
            if not ricerca["confermata"]:
                await self.s.db.aggiorna_ricerca(ricerca_id, stato="da_confermare")
                return
            ingresso = Command(resume=True)
        elif not foto.next:
            return
        async with self._posti if ricerca["confermata"] else asyncio.Semaphore(1):
            async for _ in grafo.astream(
                ingresso, config, stream_mode="updates", durability="sync"
            ):
                pass

    async def ricomponi(self, ricerca_id: str) -> dict[str, Any]:
        """Riscrive il dossier dai dati salvati, senza cercare nulla di nuovo."""
        ricerca = await self.s.db.ricerca(ricerca_id)
        strumenti = self.strumenti_per(bool(ricerca and ricerca["dati"].get("finta")))
        if strumenti is None:
            raise ServiziAssenti
        return await dossier.componi(strumenti, ricerca_id)
