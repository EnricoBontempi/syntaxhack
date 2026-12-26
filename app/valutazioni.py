"""I giudizi di chi legge il dossier: stanno a parte e non toccano mai ciò che ha scritto il
motore. Nessuna decisione parte da qui: sono appunti, legati ai requisiti professionali."""

import json
from typing import Any, Literal

from pydantic import Field

from app.db import Database, adesso
from app.modelli import Rigido
from app.regole.vietati import temi_vietati

Decisione = Literal["", "contattare", "da_valutare", "non_adatto"]


class SuRequisito(Rigido):
    parere: Literal["", "concordo", "dubbio", "non_concordo"] = ""
    nota: str = Field(default="", max_length=1000)


class Valutazione(Rigido):
    decisione: Decisione = ""
    nota: str = Field(default="", max_length=4000)
    requisiti: dict[str, SuRequisito] = Field(default={}, max_length=30)

    def pulita(self) -> "Valutazione":
        """Senza le voci vuote: così "nessun giudizio" è una cosa sola."""
        tenuti = {
            k: SuRequisito(parere=v.parere, nota=v.nota.strip())
            for k, v in self.requisiti.items() if v.parere or v.nota.strip()
        }
        return Valutazione(decisione=self.decisione, nota=self.nota.strip(), requisiti=tenuti)

    @property
    def vuota(self) -> bool:
        return not (self.decisione or self.nota or self.requisiti)

    def temi(self) -> list[str]:
        """Argomenti da non usare per scegliere una persona: si avvisa, non si blocca."""
        testo = "\n".join([self.nota, *(v.nota for v in self.requisiti.values())])
        return list(temi_vietati(testo))


async def salva(
    db: Database, ricerca_id: str, persona_id: str, ruolo: str, v: Valutazione
) -> str | None:
    """Una valutazione svuotata si cancella."""
    chiave = (ricerca_id, persona_id, ruolo)
    if v.vuota:
        await db.esegui(
            "DELETE FROM valutazioni WHERE ricerca_id=? AND persona_id=? AND ruolo=?", *chiave
        )
        return None
    ora = adesso()
    await db.esegui(
        "INSERT OR REPLACE INTO valutazioni(ricerca_id,persona_id,ruolo,dati,aggiornata) "
        "VALUES(?,?,?,?,?)", *chiave, v.model_dump_json(), ora,
    )
    return ora


async def leggi(
    db: Database, ricerca_id: str, ruolo: str, dossier: dict[str, Any]
) -> dict[str, dict[str, Any]]:
    """Solo di chi è ancora nel dossier: chi è stato rimosso non torna da qui."""
    nel_dossier = {p["id"] for p in dossier["persone"]}
    return {
        r["persona_id"]: {**json.loads(r["dati"]), "aggiornata": r["aggiornata"]}
        for r in await db.righe(
            "SELECT persona_id, dati, aggiornata FROM valutazioni WHERE ricerca_id=? AND ruolo=?",
            ricerca_id, ruolo,
        )
        if r["persona_id"] in nel_dossier
    }
