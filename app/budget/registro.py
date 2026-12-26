# Derivato da Lazarus (src/lazarus/llm/budget.py), licenza MIT: vedi LICENZE_TERZI.md
"""Registro della spesa: prima si prenota, poi si chiama, poi si registra il costo vero.

- Una chiamata che può superare un tetto non parte (R21).
- Un costo ignoto resta ignoto e pesa quanto la prenotazione (R23).
- Le prenotazioni rimaste aperte dopo un crash diventano ignote, mai gratuite.
"""

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Literal
from zoneinfo import ZoneInfo

import aiosqlite

from app.config import Config
from app.db import Database, adesso

MotivoRifiuto = Literal["fermata", "tetto_agente", "tetto_persona", "tetto_ricerca", "tetto_giorno"]
TOLLERANZA = 1e-9
# Voci che contano: chiuse al costo vero, aperte e sconosciute al valore prenotato.
SOMMA = (
    "COALESCE(SUM(CASE WHEN stato='chiusa' THEN speso_usd "
    "WHEN stato='rilasciata' THEN 0 ELSE prenotato_usd END),0)"
)


@dataclass(frozen=True)
class Prenotazione:
    chiave: str
    usd: float
    gia_chiusa: bool = False


@dataclass(frozen=True)
class Rifiuto:
    motivo: MotivoRifiuto


class Registro:
    def __init__(self, db: Database, config: Config, *, dimostrativo: bool = False) -> None:
        """`dimostrativo`: la spesa simulata ha un giorno suo e non tocca il tetto vero."""
        self.db = db
        self._prefisso = "demo:" if dimostrativo else ""
        self.limiti = config.limiti

    def giorno(self, quando: datetime | None = None) -> str:
        fuso = ZoneInfo(self.limiti["giorno"]["fuso"])
        giorno = (quando or datetime.now(UTC)).astimezone(fuso).date().isoformat()
        return self._prefisso + giorno

    async def prenota(
        self,
        ricerca_id: str,
        agente: str,
        stima: float,
        chiave: str,
        *,
        persona_id: str | None = None,
        voce: Literal["modello", "fonte"] = "modello",
        modello: str | None = None,
        fase: Literal["iniziale", "dopo"] = "iniziale",
    ) -> Prenotazione | Rifiuto:
        if stima < 0:
            raise ValueError("la stima non può essere negativa")
        async with self.db.transazione() as conn:
            async with conn.execute("SELECT * FROM spesa WHERE chiave=?", (chiave,)) as c:
                vecchia = await c.fetchone()
            if vecchia and vecchia["stato"] == "chiusa":
                return Prenotazione(chiave, vecchia["prenotato_usd"], gia_chiusa=True)
            if vecchia and vecchia["stato"] != "rilasciata":
                raise ValueError(f"chiave già usata: {chiave}")
            motivo = await self._controlla(conn, ricerca_id, agente, persona_id, stima, fase)
            if motivo:
                return Rifiuto(motivo)
            await conn.execute(
                "INSERT INTO spesa(chiave,ricerca_id,giorno,agente,fase,persona_id,voce,modello,"
                "prenotato_usd,stato,creata) VALUES(?,?,?,?,?,?,?,?,?,'aperta',?) "
                "ON CONFLICT(chiave) DO UPDATE SET stato='aperta', giorno=excluded.giorno, "
                "prenotato_usd=excluded.prenotato_usd",
                (
                    chiave, ricerca_id, self.giorno(), agente, fase, persona_id, voce, modello,
                    stima, adesso(),
                ),
            )
            return Prenotazione(chiave, stima)

    async def _controlla(
        self,
        conn: aiosqlite.Connection,
        ricerca_id: str,
        agente: str,
        persona_id: str | None,
        stima: float,
        fase: str,
    ) -> MotivoRifiuto | None:
        async def speso(dove: str, *valori: Any) -> float:
            async with conn.execute(f"SELECT {SOMMA} FROM spesa WHERE {dove}", valori) as c:
                riga = await c.fetchone()
            return float(riga[0]) if riga else 0.0

        async with conn.execute(
            "SELECT modo, fermata FROM ricerche WHERE id=?", (ricerca_id,)
        ) as c:
            ricerca = await c.fetchone()
        if ricerca is None:
            return "fermata"
        # La redazione resta possibile anche dopo la fermata: scrive il dossier parziale.
        if ricerca["fermata"] and agente != "redazione":
            return "fermata"
        limiti = self.limiti["ricerca"][ricerca["modo"]]

        def oltre(gia: float, tetto: float) -> bool:
            return gia + stima > tetto + TOLLERANZA

        tetto_agente = self.limiti["agenti"][agente]
        if agente == "redazione":
            tetto_agente = min(tetto_agente, limiti["redazione"])
        if oltre(await speso("ricerca_id=? AND agente=?", ricerca_id, agente), tetto_agente):
            return "tetto_agente"
        quota = self.limiti["quota_iniziale"].get(agente)
        if (
            quota is not None
            and fase == "iniziale"
            and oltre(
                await speso(
                    "ricerca_id=? AND agente=? AND fase='iniziale'", ricerca_id, agente
                ),
                quota,
            )
        ):
            return "tetto_agente"
        # La redazione ha la sua quota: non consuma quella dell'esame della persona.
        if (
            persona_id is not None
            and agente != "redazione"
            and oltre(
                await speso(
                    "ricerca_id=? AND persona_id=? AND agente<>'redazione'",
                    ricerca_id,
                    persona_id,
                ),
                self.limiti["persona"]["usd"],
            )
        ):
            return "tetto_persona"
        if agente == "redazione":
            gia, tetto = await speso("ricerca_id=?", ricerca_id), limiti["usd"]
        else:
            gia = await speso("ricerca_id=? AND agente<>'redazione'", ricerca_id)
            tetto = limiti["usd"] - limiti["redazione"]
        if oltre(gia, tetto):
            return "tetto_ricerca"
        if oltre(await speso("giorno=?", self.giorno()), self.limiti["giorno"]["usd"]):
            return "tetto_giorno"
        return None

    async def chiudi(
        self, chiave: str, speso: float, token: dict[str, int] | None = None, *,
        stimato: bool = False,
    ) -> None:
        """Il costo vero si registra sempre, anche se supera la prenotazione."""
        async with self.db.transazione() as conn:
            async with conn.execute("SELECT * FROM spesa WHERE chiave=?", (chiave,)) as c:
                voce = await c.fetchone()
            if voce is None:
                raise ValueError(f"prenotazione inesistente: {chiave}")
            if voce["stato"] == "chiusa":
                return
            await conn.execute(
                "UPDATE spesa SET stato='chiusa', speso_usd=?, stimato=?, token=? WHERE chiave=?",
                (speso, int(stimato), json.dumps(token) if token else None, chiave),
            )
            if speso > voce["prenotato_usd"] + TOLLERANZA:
                await conn.execute(
                    "INSERT INTO eventi(ricerca_id,quando,tipo,dati) SELECT ?,?,'superamento',? "
                    "WHERE EXISTS(SELECT 1 FROM ricerche WHERE id=?)",
                    (
                        voce["ricerca_id"],
                        adesso(),
                        json.dumps(
                            {
                                "agente": voce["agente"],
                                "prenotato": voce["prenotato_usd"],
                                "speso": speso,
                            }
                        ),
                        voce["ricerca_id"],
                    ),
                )

    async def chiudi_sconosciuta(self, chiave: str) -> None:
        await self.db.esegui(
            "UPDATE spesa SET stato='sconosciuta', speso_usd=NULL WHERE chiave=? "
            "AND stato='aperta'",
            chiave,
        )

    async def rilascia(self, chiave: str) -> None:
        """Solo se la richiesta non è stata elaborata (429, 529) o non è mai partita."""
        await self.db.esegui(
            "UPDATE spesa SET stato='rilasciata' WHERE chiave=? AND stato='aperta'", chiave
        )

    async def chiudi_orfane(self) -> int:
        """All'avvio: ciò che era aperto quando il processo è morto ha costo ignoto."""
        return await self.db.esegui("UPDATE spesa SET stato='sconosciuta' WHERE stato='aperta'")

    async def riepilogo(self, ricerca_id: str) -> dict[str, Any]:
        ricerca = await self.db.ricerca(ricerca_id)
        righe = await self.db.righe(
            "SELECT agente, stato, stimato, COUNT(*) n, SUM(speso_usd) speso, "
            "SUM(prenotato_usd) prenotato FROM spesa WHERE ricerca_id=? AND stato<>'rilasciata' "
            "GROUP BY agente, stato, stimato",
            ricerca_id,
        )
        per_agente: dict[str, float] = {}
        for r in righe:
            if r["stato"] == "chiusa":
                per_agente[r["agente"]] = per_agente.get(r["agente"], 0.0) + r["speso"]
        ignote = [r for r in righe if r["stato"] == "sconosciuta"]
        return {
            "speso_usd": round(sum(per_agente.values()), 6),
            "per_agente": {a: round(v, 6) for a, v in sorted(per_agente.items())},
            "stimato": any(r["stimato"] for r in righe),
            "in_corso_usd": round(sum(r["prenotato"] for r in righe if r["stato"] == "aperta"), 6),
            "sconosciute": sum(r["n"] for r in ignote),
            "sconosciute_massimo_usd": round(sum(r["prenotato"] for r in ignote), 6),
            "tetto_usd": self.limiti["ricerca"][ricerca["modo"]]["usd"] if ricerca else None,
        }

    async def chiave_libera(self, base: str) -> str:
        """Una voce per tentativo: i costi ignoti dei tentativi falliti restano nel conto."""
        r = await self.db.riga(
            "SELECT COUNT(*) n FROM spesa WHERE substr(chiave,1,?)=?", len(base) + 1, f"{base}#"
        )
        return f"{base}#{(r['n'] if r else 0) + 1}"

    async def resto_del_giorno(self) -> float:
        r = await self.db.riga(f"SELECT {SOMMA} s FROM spesa WHERE giorno=?", self.giorno())
        return float(self.limiti["giorno"]["usd"]) - float(r["s"] if r else 0)
