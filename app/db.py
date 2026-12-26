"""SQLite (WAL): una connessione condivisa, ogni transazione dentro lo stesso lock."""

import asyncio
import contextlib
import json
import sqlite3
from collections.abc import AsyncIterator, Iterable
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, TypeVar

import aiosqlite

from app.modelli import (
    Affermazione,
    Lavoro,
    Obiezione,
    Parere,
    Persona,
    Prova,
    Requisito,
    Richiesta,
    Riga,
    StatoRequisito,
    Turno,
    Unione,
)

TABELLE: dict[type[Riga], str] = {
    Requisito: "requisiti",
    Lavoro: "lavori",
    Persona: "persone",
    Unione: "unioni",
    Prova: "prove",
    Affermazione: "affermazioni",
    Parere: "pareri",
    Obiezione: "obiezioni",
    Richiesta: "richieste",
    Turno: "turni",
    StatoRequisito: "stati_fonte",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS ricerche (
  id TEXT PRIMARY KEY, creata TEXT NOT NULL, stato TEXT NOT NULL, modo TEXT NOT NULL,
  titolo TEXT NOT NULL, testo TEXT NOT NULL, lingua TEXT NOT NULL DEFAULT 'en',
  fermata INTEGER NOT NULL DEFAULT 0, pronta INTEGER NOT NULL DEFAULT 0,
  confermata TEXT, finita TEXT, dati TEXT NOT NULL DEFAULT '{}');
CREATE TABLE IF NOT EXISTS dossier (
  ricerca_id TEXT PRIMARY KEY REFERENCES ricerche(id) ON DELETE CASCADE,
  creato TEXT NOT NULL, dati TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS risposte_modello (
  chiave TEXT PRIMARY KEY, ricerca_id TEXT NOT NULL REFERENCES ricerche(id) ON DELETE CASCADE,
  persona_id TEXT, agente TEXT NOT NULL, dati TEXT NOT NULL, creata TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS eventi (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ricerca_id TEXT NOT NULL REFERENCES ricerche(id) ON DELETE CASCADE,
  quando TEXT NOT NULL, tipo TEXT NOT NULL, dati TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS eventi_ricerca ON eventi(ricerca_id, id);
CREATE TABLE IF NOT EXISTS spesa (
  id INTEGER PRIMARY KEY AUTOINCREMENT, chiave TEXT NOT NULL UNIQUE,
  ricerca_id TEXT NOT NULL, giorno TEXT NOT NULL, agente TEXT NOT NULL, fase TEXT NOT NULL,
  persona_id TEXT, voce TEXT NOT NULL, modello TEXT, prenotato_usd REAL NOT NULL,
  speso_usd REAL, stimato INTEGER NOT NULL DEFAULT 0, token TEXT, stato TEXT NOT NULL,
  creata TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS spesa_giorno ON spesa(giorno);
CREATE INDEX IF NOT EXISTS spesa_ricerca ON spesa(ricerca_id);
CREATE TABLE IF NOT EXISTS cache_http (
  chiave TEXT PRIMARY KEY, fonte TEXT NOT NULL, dati TEXT NOT NULL, letta TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS avvii (
  chiave TEXT PRIMARY KEY,
  ricerca_id TEXT NOT NULL REFERENCES ricerche(id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS valutazioni (
  ricerca_id TEXT NOT NULL REFERENCES ricerche(id) ON DELETE CASCADE,
  persona_id TEXT NOT NULL, ruolo TEXT NOT NULL, dati TEXT NOT NULL, aggiornata TEXT NOT NULL,
  PRIMARY KEY (ricerca_id, persona_id, ruolo));
CREATE TABLE IF NOT EXISTS esclusi (
  id TEXT PRIMARY KEY, nome TEXT NOT NULL, dati TEXT NOT NULL, quando TEXT NOT NULL);
"""

T = TypeVar("T", bound=Riga)


def adesso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class Database:
    def __init__(self, conn: aiosqlite.Connection) -> None:
        self.conn = conn
        self._lock = asyncio.Lock()

    @classmethod
    async def apri(cls, file: Path) -> "Database":
        file.parent.mkdir(parents=True, exist_ok=True)
        conn = await aiosqlite.connect(file, isolation_level=None)
        conn.row_factory = aiosqlite.Row
        await conn.execute("PRAGMA busy_timeout=5000")
        await conn.execute("PRAGMA journal_mode=WAL")
        await conn.execute("PRAGMA foreign_keys=ON")
        await conn.execute("PRAGMA secure_delete=ON")  # chi è rimosso sparisce anche dal file
        await conn.executescript(SCHEMA)
        for tabella in TABELLE.values():
            await conn.execute(
                f"CREATE TABLE IF NOT EXISTS {tabella} ("
                "ricerca_id TEXT NOT NULL REFERENCES ricerche(id) ON DELETE CASCADE,"
                "id TEXT NOT NULL, persona_id TEXT, dati TEXT NOT NULL,"
                "PRIMARY KEY (ricerca_id, id))"
            )
            await conn.execute(
                f"CREATE INDEX IF NOT EXISTS {tabella}_p ON {tabella}(ricerca_id, persona_id)"
            )
        return cls(conn)

    async def chiudi(self) -> None:
        await self.conn.close()

    @asynccontextmanager
    async def transazione(self) -> AsyncIterator[aiosqlite.Connection]:
        async with self._lock:
            # Anche BEGIN e COMMIT stanno nel try: una cancellazione in quel momento lascerebbe
            # la transazione aperta e il database bloccato per tutti.
            try:
                await self.conn.execute("BEGIN IMMEDIATE")
                yield self.conn
                await self.conn.execute("COMMIT")
            except BaseException:
                with contextlib.suppress(sqlite3.OperationalError):
                    await self.conn.execute("ROLLBACK")
                raise

    async def righe(self, sql: str, *valori: Any) -> list[aiosqlite.Row]:
        """Lettura. Passa dal lock: non vede mai una transazione a metà."""
        async with self._lock, self.conn.execute(sql, valori) as cursore:
            return list(await cursore.fetchall())

    async def riga(self, sql: str, *valori: Any) -> aiosqlite.Row | None:
        trovate = await self.righe(sql, *valori)
        return trovate[0] if trovate else None

    async def esegui(self, sql: str, *valori: Any) -> int:
        async with self.transazione() as conn:
            return (await conn.execute(sql, valori)).rowcount

    # --- modelli -----------------------------------------------------------------------------

    async def salva(self, *oggetti: Riga | Iterable[Riga]) -> None:
        """Inserisci o aggiorna: ripetere un nodo non crea doppioni."""
        piatti: list[Riga] = []
        for oggetto in oggetti:
            piatti.extend([oggetto] if isinstance(oggetto, Riga) else oggetto)
        if not piatti:
            return
        async with self.transazione() as conn:
            for oggetto in piatti:
                await conn.execute(
                    f"INSERT INTO {TABELLE[type(oggetto)]}(ricerca_id,id,persona_id,dati) "
                    "VALUES(?,?,?,?) ON CONFLICT(ricerca_id,id) DO UPDATE SET "
                    "persona_id=excluded.persona_id, dati=excluded.dati",
                    (
                        oggetto.ricerca_id,
                        oggetto.id,
                        getattr(oggetto, "persona_id", None),
                        oggetto.model_dump_json(),
                    ),
                )

    async def togli(self, modello: type[Riga], ricerca_id: str, ids: Iterable[str]) -> None:
        async with self.transazione() as conn:
            for id_ in ids:
                await conn.execute(
                    f"DELETE FROM {TABELLE[modello]} WHERE ricerca_id=? AND id=?",
                    (ricerca_id, id_),
                )

    async def leggi(
        self, modello: type[T], ricerca_id: str, *, persona_id: str | None = None
    ) -> list[T]:
        sql = f"SELECT dati FROM {TABELLE[modello]} WHERE ricerca_id=?"
        valori: list[Any] = [ricerca_id]
        if persona_id is not None:
            sql += " AND persona_id=?"
            valori.append(persona_id)
        trovate = await self.righe(sql + " ORDER BY id", *valori)
        return [modello.model_validate_json(r["dati"]) for r in trovate]

    async def leggi_uno(self, modello: type[T], ricerca_id: str, id_: str) -> T | None:
        r = await self.riga(
            f"SELECT dati FROM {TABELLE[modello]} WHERE ricerca_id=? AND id=?", ricerca_id, id_
        )
        return modello.model_validate_json(r["dati"]) if r else None

    async def leggi_molti(self, modello: type[T], ricerca_id: str, ids: Iterable[str]) -> list[T]:
        elenco = list(dict.fromkeys(ids))
        trovati: dict[str, T] = {}
        for i in range(0, len(elenco), 500):
            blocco = elenco[i : i + 500]
            for r in await self.righe(
                f"SELECT id, dati FROM {TABELLE[modello]} WHERE ricerca_id=? "
                f"AND id IN ({','.join('?' * len(blocco))})",
                ricerca_id,
                *blocco,
            ):
                trovati[r["id"]] = modello.model_validate_json(r["dati"])
        return [trovati[i] for i in elenco if i in trovati]

    # --- ricerche ed eventi ------------------------------------------------------------------

    async def ricerca(self, ricerca_id: str) -> dict[str, Any] | None:
        r = await self.riga("SELECT * FROM ricerche WHERE id=?", ricerca_id)
        return {**dict(r), "dati": json.loads(r["dati"])} if r else None

    async def aggiorna_ricerca(self, ricerca_id: str, **campi: Any) -> None:
        """`dati` si fonde con quello che c'è; gli altri campi si sostituiscono."""
        dati = campi.pop("dati", None)
        async with self.transazione() as conn:
            if dati is not None:
                async with conn.execute(
                    "SELECT dati FROM ricerche WHERE id=?", (ricerca_id,)
                ) as cursore:
                    vecchia = await cursore.fetchone()
                if vecchia is None:
                    return
                campi["dati"] = json.dumps(json.loads(vecchia[0]) | dati, ensure_ascii=False)
            if campi:
                await conn.execute(
                    f"UPDATE ricerche SET {','.join(f'{c}=?' for c in campi)} WHERE id=?",
                    (*campi.values(), ricerca_id),
                )

    async def evento(self, ricerca_id: str, tipo: str, **dati: Any) -> None:
        """Eventi per l'interfaccia: mai testi né nomi, solo id, stati e numeri."""
        await self.esegui(
            "INSERT INTO eventi(ricerca_id,quando,tipo,dati) SELECT ?,?,?,? "
            "WHERE EXISTS(SELECT 1 FROM ricerche WHERE id=?)",
            ricerca_id,
            datetime.now(UTC).isoformat(timespec="milliseconds"),
            tipo,
            json.dumps(dati, ensure_ascii=False),
            ricerca_id,
        )
