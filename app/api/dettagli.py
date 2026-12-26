"""Ciò che serve all'interfaccia oltre al flusso principale: attività dal vivo, registro degli
eventi, schede in corso, valutazioni di chi legge, stato del servizio."""

import json
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Query

from app import osserva, valutazioni
from app.api.accesso import Accesso
from app.api.ricerche import Uso, impegnato, leggi_dossier, trova
from app.dossier import scheda_in_corso
from app.modelli import Persona
from app.privacy import Esclusi

rotte = APIRouter()


@rotte.get("/api/sistema")
async def stato(ruolo: Accesso, s: Uso) -> dict[str, Any]:
    """Cosa può fare questo server. Delle chiavi si dice solo se ci sono."""
    c = s.config
    vero = c.llm_modo != "finto" and c.fonti_modo != "finto"
    mancano = []
    if not c.chiave_anthropic and c.llm_modo != "coda":
        mancano.append("ANTHROPIC_API_KEY")
    if c.llm_modo == "finto":
        mancano.append("LLM_MODO")
    if c.fonti_modo == "finto":
        mancano.append("FONTI_MODO")
    resto = await s.strumenti.registro.resto_del_giorno() - await impegnato(s, False)
    return {
        "ruolo": ruolo, "modelli": c.llm_modo, "fonti": c.fonti_modo,
        "reale": vero, "mancano": mancano,
        "chiavi": {"anthropic": bool(c.chiave_anthropic), "openalex": bool(c.chiave_openalex)},
        "senza_password": c.senza_password,
        "ambiti": {
            modo: {"usd": v["usd"], "per_gruppo": v["per_gruppo"]}
            for modo, v in c.limiti["ricerca"].items()
        },
        "giorno": {"tetto_usd": c.limiti["giorno"]["usd"], "resto_usd": max(resto, 0.0)}
        if vero else None,
    }


@rotte.get("/api/ricerche/{ricerca_id}/attivita")
async def attivita(ricerca_id: str, ruolo: Accesso, s: Uso) -> dict[str, Any]:
    r = await trova(s, ricerca_id, ruolo)
    return await osserva.quadro(s.strumenti, r)


@rotte.get("/api/ricerche/{ricerca_id}/registro")
async def registro(
    ricerca_id: str, ruolo: Accesso, s: Uso,
    prima: Annotated[int | None, Query(ge=1)] = None,
    limite: Annotated[int, Query(ge=1, le=500)] = 200,
) -> dict[str, Any]:
    """Gli eventi già scritti, dal più vecchio al più nuovo. `prima` chiede la pagina precedente."""
    await trova(s, ricerca_id, ruolo)
    righe = await s.strumenti.db.righe(
        "SELECT * FROM eventi WHERE ricerca_id=? AND id<? ORDER BY id DESC LIMIT ?",
        ricerca_id, prima or 2**62, limite + 1,
    )
    return {
        "altri": len(righe) > limite,
        "eventi": [
            {"id": r["id"], "tipo": r["tipo"], "quando": r["quando"], **json.loads(r["dati"])}
            for r in reversed(righe[:limite])
        ],
    }


@rotte.get("/api/ricerche/{ricerca_id}/persone/{persona_id}")
async def persona(ricerca_id: str, persona_id: str, ruolo: Accesso, s: Uso) -> dict[str, Any]:
    """La scheda con ciò che si sa finora: può ancora cambiare."""
    await trova(s, ricerca_id, ruolo)
    db = s.strumenti.db
    p = await db.leggi_uno(Persona, ricerca_id, persona_id)
    if (
        p is None or p.stato not in ("in_lista", "valida", "non_valida")
        or (await Esclusi.carica(db)).comprende(p)
    ):
        raise HTTPException(404, "This person is not in the search.")
    return {
        "stato": p.stato, "motivo": p.motivo,
        "scheda": await scheda_in_corso(s.strumenti, ricerca_id, persona_id),
    }


@rotte.get("/api/ricerche/{ricerca_id}/valutazioni")
async def leggi_valutazioni(ricerca_id: str, ruolo: Accesso, s: Uso) -> dict[str, Any]:
    await trova(s, ricerca_id, ruolo)
    d = await leggi_dossier(s, ricerca_id)
    return {"valutazioni": await valutazioni.leggi(s.strumenti.db, ricerca_id, ruolo, d)}


@rotte.put("/api/ricerche/{ricerca_id}/valutazioni/{persona_id}")
async def scrivi_valutazione(
    ricerca_id: str, persona_id: str, corpo: valutazioni.Valutazione, ruolo: Accesso, s: Uso
) -> dict[str, Any]:
    await trova(s, ricerca_id, ruolo)
    d = await leggi_dossier(s, ricerca_id)
    if persona_id not in {p["id"] for p in d["persone"]}:
        raise HTTPException(404, "This person is not in the dossier.")
    if corpo.requisiti.keys() - {r["id"] for r in d["requisiti"]}:
        raise HTTPException(422, "A review can only refer to the requirements of this search.")
    v = corpo.pulita()
    ora = await valutazioni.salva(s.strumenti.db, ricerca_id, persona_id, ruolo, v)
    return {**v.model_dump(), "aggiornata": ora, "temi": v.temi()}
