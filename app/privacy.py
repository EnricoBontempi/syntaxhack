"""Rimozione, lista di esclusione, scadenza dei dati (R28, A13, A15)."""

import json
import logging
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.db import TABELLE, Database, adesso
from app.ids import id_stabile
from app.modelli import Autore, Lavoro, Persona
from app.testi import normalizza
from app.unione.nomi import compatibili

GIORNI = 90
TOLTO = "[removed]"
log = logging.getLogger("talent_dossier.privacy")


@dataclass(frozen=True)
class Escluso:
    id: str
    nome: str
    id_autori: frozenset[str]
    orcid: str
    enti: frozenset[str]


@dataclass
class Esclusi:
    voci: list[Escluso]

    @classmethod
    async def carica(cls, db: Database) -> "Esclusi":
        voci = []
        for r in await db.righe("SELECT * FROM esclusi"):
            d = json.loads(r["dati"])
            voci.append(
                Escluso(
                    r["id"], r["nome"], frozenset(d["id_autori"]), d["orcid"],
                    frozenset(d["enti"]),
                )
            )
        return cls(voci)

    def comprende(self, p: Persona) -> bool:
        """Stesso identificativo, oppure nome compatibile con ente uguale o ignoto."""
        enti = {normalizza(e.nome) for e in p.enti if e.nome}
        for v in self.voci:
            if (v.orcid and v.orcid == p.orcid) or v.id_autori & set(p.profili):
                return True
            if compatibili(v.nome, p.nome) and (not v.enti or not enti or v.enti & enti):
                return True
        return False

    def cita(self, testo: str) -> bool:
        return any(_cita(testo, _firme(v.nome)) for v in self.voci)

    def togli_dai_lavori(self, lavori: list[Lavoro]) -> list[Lavoro]:
        """Una nuova ricerca può ritrovare la persona come coautrice o relatrice: il suo nome
        esce subito, e il posto tra le firme resta. Restituisce solo i lavori cambiati."""
        cambiati = []
        for x in lavori if self.voci else []:
            suoi = [i for i, a in enumerate(x.autori) if self._firma(a)]
            relatori = [r for r in x.relatori if not self.cita(r)]
            testo = "" if self.cita(x.testo) else x.testo
            if suoi or len(relatori) != len(x.relatori) or testo != x.testo:
                autori = [
                    Autore(nome=TOLTO, posizione=a.posizione) if i in suoi else a
                    for i, a in enumerate(x.autori)
                ]
                cambiati.append(x.model_copy(
                    update={"autori": autori, "relatori": relatori, "testo": testo}
                ))
        return cambiati

    def _firma(self, a: Autore) -> bool:
        enti = {normalizza(e.nome) for e in a.enti if e.nome}
        return any(
            (v.orcid and v.orcid == a.orcid) or (a.id_autore and a.id_autore in v.id_autori)
            or (compatibili(v.nome, a.nome) and (not v.enti or not enti or v.enti & enti))
            for v in self.voci
        )


class RicercaInCorso(Exception):
    """La persona è in una ricerca che sta scrivendo i suoi dati."""


async def escludi(
    db: Database, nome: str, *, id_autori: list[str] | None = None, orcid: str = "",
    enti: list[str] | None = None,
) -> str:
    id_ = id_stabile("esc", normalizza(nome), sorted(id_autori or []), orcid)
    dati = {
        "id_autori": sorted(id_autori or []),
        "orcid": orcid.upper().rsplit("/", 1)[-1],
        "enti": sorted({normalizza(e) for e in enti or []}),
    }
    await db.esegui(
        "INSERT OR REPLACE INTO esclusi VALUES(?,?,?,?)", id_, nome, json.dumps(dati), adesso()
    )
    return id_


def _firme(nome: str) -> set[str]:
    """Le forme in cui il nome compare nei testi salvati."""
    parole = normalizza(nome).split()
    if len(parole) < 2:
        return {" ".join(parole)}
    return {" ".join(parole), " ".join([parole[-1], *parole[:-1]])}


def _cita(testo: str, firme: set[str]) -> bool:
    norma = f" {normalizza(testo)} "
    return any(f" {f} " in norma for f in firme)


async def rimuovi(
    db: Database, cartella: Path, nome: str, *, id_autori: list[str] | None = None,
    orcid: str = "", enti: list[str] | None = None,
) -> dict[str, int]:
    """Cancella la persona ovunque e impedisce che torni. Va eseguito anche se non è presente.

    Con una ricerca in corso la esclude subito, ma cancella solo quando la ricerca è finita:
    altrimenti i dati tornerebbero a metà.
    """
    id_autori = list(id_autori or [])
    await escludi(db, nome, id_autori=id_autori, orcid=orcid, enti=enti)
    esclusi = await Esclusi.carica(db)
    if await db.righe("SELECT id FROM ricerche WHERE stato IN ('requisiti','in_corso')"):
        raise RicercaInCorso
    conti = {"persone": 0, "dossier": 0, "righe": 0, "file": 0}
    toccate: list[tuple[str, str]] = []
    lavori_suoi: dict[str, set[str]] = {}
    for r in await db.righe("SELECT ricerca_id, dati FROM persone"):
        p = Persona.model_validate_json(r["dati"])
        if esclusi.comprende(p):
            toccate.append((p.ricerca_id, p.id))
            lavori_suoi.setdefault(p.ricerca_id, set()).update(p.firme, p.lavori_dubbi)
            id_autori += [i for i in p.profili if i.startswith("A")]
    firme = _firme(nome)
    # Nelle risposte delle fonti il nome può essere scritto in altri modi: valgono i codici.
    trovati = [re.escape(i) for i in {*id_autori, orcid.rsplit("/", 1)[-1]} if i]
    codici = re.compile(rf"\b(?:{'|'.join(trovati)})\b") if trovati else None
    async with db.transazione() as conn:
        for ricerca_id, persona_id in toccate:
            conti["persone"] += 1
            for tabella in TABELLE.values():
                colonna = "id" if tabella == "persone" else "persona_id"
                await conn.execute(
                    f"DELETE FROM {tabella} WHERE ricerca_id=? AND {colonna}=?",
                    (ricerca_id, persona_id),
                )
            await conn.execute(
                "DELETE FROM risposte_modello WHERE ricerca_id=? AND persona_id=?",
                (ricerca_id, persona_id),
            )
        for ricerca_id, ids in lavori_suoi.items():
            for lavoro_id in ids:
                conti["righe"] += (
                    await conn.execute(
                        "DELETE FROM lavori WHERE ricerca_id=? AND id=?", (ricerca_id, lavoro_id)
                    )
                ).rowcount
        # Tutto ciò che ancora cita il nome: lavori, risposte dei modelli, cache delle fonti.
        for tabella in ("lavori", "risposte_modello", "cache_http"):
            async with conn.execute(f"SELECT rowid, dati FROM {tabella}") as cursore:
                da_togliere = [
                    r[0] async for r in cursore
                    if _cita(r[1], firme) or (codici and codici.search(r[1]))
                ]
            for rowid in da_togliere:
                await conn.execute(f"DELETE FROM {tabella} WHERE rowid=?", (rowid,))
            conti["righe"] += len(da_togliere)
        # Le altre persone restano, senza le parti che citano il nome (coautori, relatori).
        for tabella in sorted(set(TABELLE.values()) - {"lavori", "persone", "requisiti"}):
            async with conn.execute(f"SELECT rowid, dati FROM {tabella}") as cursore:
                citano = [(r[0], r[1]) async for r in cursore if _cita(r[1], firme)]
            for rowid, dati in citano:
                await conn.execute(
                    f"UPDATE {tabella} SET dati=? WHERE rowid=?",
                    (json.dumps(_senza_nome(json.loads(dati), firme), ensure_ascii=False), rowid),
                )
            conti["righe"] += len(citano)
        async with conn.execute("SELECT ricerca_id, dati FROM dossier") as cursore:
            dossier = [(r[0], json.loads(r[1])) async for r in cursore]
        for ricerca_id, d in dossier:
            via = {i for r, i in toccate if r == ricerca_id}
            tenute = [
                p for p in d.get("persone", [])
                if p["id"] not in via and not _cita(p["nome"], firme)
            ]
            if len(tenute) != len(d.get("persone", [])) or _cita(
                json.dumps(d, ensure_ascii=False), firme
            ):
                d["persone"] = [
                    p for p in tenute if not _cita(json.dumps(p, ensure_ascii=False), firme)
                ] + [
                    _senza_nome(p, firme)
                    for p in tenute if _cita(json.dumps(p, ensure_ascii=False), firme)
                ]
                conti["dossier"] += 1
                await conn.execute(
                    "UPDATE dossier SET dati=? WHERE ricerca_id=?",
                    (json.dumps(d, ensure_ascii=False), ricerca_id),
                )
    for cartella_ in ("cassette", "coda", "esportati", "t0", "accettazione"):
        for file in (cartella / cartella_).rglob("*"):
            if file.is_file() and _cita(file.read_text("utf-8", errors="ignore"), firme):
                file.unlink()
                conti["file"] += 1
    await db.conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    log.info("rimozione completata: %s", conti)  # solo numeri, mai il nome
    return conti


def _senza_nome(persona: dict, firme: set[str]) -> dict:
    """Un'altra persona cita il nome rimosso (coautore, relatore): via le parti che lo citano."""

    def pulisci(x):
        if isinstance(x, dict):
            return {k: pulisci(v) for k, v in x.items()}
        if isinstance(x, list):
            return [pulisci(v) for v in x if not (isinstance(v, str) and _cita(v, firme))]
        return TOLTO if isinstance(x, str) and _cita(x, firme) else x

    return pulisci(persona)


async def cancella_vecchi(db: Database, cartella: Path, giorni: int = GIORNI) -> int:
    limite = (datetime.now(UTC) - timedelta(days=giorni)).isoformat(timespec="seconds")
    n = await db.esegui("DELETE FROM ricerche WHERE creata<?", limite)
    await db.esegui("DELETE FROM spesa WHERE creata<?", limite)
    await db.esegui("DELETE FROM cache_http WHERE letta<?", limite)
    soglia = (datetime.now(UTC) - timedelta(days=giorni)).timestamp()
    for sotto in ("cassette", "coda", "esportati", "t0", "accettazione"):
        for file in (cartella / sotto).rglob("*"):
            if file.is_file() and file.stat().st_mtime < soglia:
                file.unlink()
    return n


