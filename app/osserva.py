"""Osservabilità: cosa fanno gli agenti adesso e cosa si sono detti.

Gli eventi dicono che un lavoro è iniziato, finito, ripetuto o in attesa. Contengono solo id,
stati e numeri. Gli scambi si leggono dalle righe che gli agenti hanno scritto (R20): qui non si
inventa nulla e i ragionamenti dei modelli non passano mai.
"""

import json
import re
import time
from collections import defaultdict
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any, get_args

from app.db import Database
from app.modelli import (
    Affermazione,
    Agente,
    Lavoro,
    Obiezione,
    Persona,
    Requisito,
    Richiesta,
    Turno,
)
from app.privacy import Esclusi

if TYPE_CHECKING:
    from app.agenti.base import Strumenti

AGENTI: tuple[Agente, ...] = get_args(Agente)
VIVE = ("requisiti", "in_corso")
RIMANDO = re.compile(r"\{\{([^{}]+)\}\}")


@asynccontextmanager
async def passaggio(
    db: Database, ricerca_id: str, agente: Agente, giro: str, persona_id: str | None = None
) -> AsyncIterator[None]:
    """Un lavoro fatto dal codice di un agente. I turni dei modelli li segna `chiedi()`."""
    chi = {"agente": agente, "giro": giro, "persona": persona_id}
    await db.evento(ricerca_id, "inizio", **chi)
    inizio = time.monotonic()
    try:
        yield
    except Exception as errore:
        await db.evento(ricerca_id, "fine", **chi, stato="errore", motivo=type(errore).__name__)
        raise
    await db.evento(
        ricerca_id, "fine", **chi, stato="concluso", ms=round((time.monotonic() - inizio) * 1000)
    )


async def quadro(s: "Strumenti", ricerca: dict[str, Any]) -> dict[str, Any]:
    """Lo stato attuale di agenti, archivi e scambi, ricostruito da ciò che è registrato."""
    rid = ricerca["id"]
    eventi = [
        {"id": r["id"], "tipo": r["tipo"], "quando": r["quando"], **json.loads(r["dati"])}
        for r in await s.db.righe(
            "SELECT id, tipo, quando, dati FROM eventi WHERE ricerca_id=? AND tipo IN "
            "('inizio','in_linea','fine','turno','riprova','consulta','ripresa') ORDER BY id", rid,
        )
    ]
    turni = await s.db.leggi(Turno, rid)
    spesa = (await s.registro.riepilogo(rid))["per_agente"]
    viva = ricerca["stato"] in VIVE
    return {
        "agenti": _agenti(s, eventi, turni, spesa, viva, bool(ricerca["dati"].get("finta"))),
        "archivi": _archivi(eventi),
        "messaggi": await _messaggi(s, rid, turni, viva),
    }


def _in_corso(eventi: list[dict[str, Any]]) -> dict[tuple[Any, ...], dict[str, Any]]:
    """Ciò che è iniziato e non finito. Dopo una ripresa i lavori di prima non esistono più."""
    aperti: dict[tuple[Any, ...], dict[str, Any]] = {}
    for e in eventi:
        if e["tipo"] == "ripresa":
            aperti.clear()
            continue
        if e["tipo"] == "consulta":
            continue
        chiave = (e.get("agente"), e.get("giro"), e.get("persona"))
        if e["tipo"] == "inizio":
            codice = str(e["giro"]).startswith(("ricerca", "confronto", "prove-"))
            aperti[chiave] = {
                "giro": e["giro"], "persona": e.get("persona"), "da": e["quando"],
                "stato": "attivo" if codice else "in_coda", "riprove": 0,
            }
        elif e["tipo"] in ("fine", "turno"):
            aperti.pop(chiave, None)
        elif (voce := aperti.get(chiave)) is not None:
            voce["stato"] = "attivo" if e["tipo"] == "in_linea" else "in_riprova"
            voce["riprove"] += e["tipo"] == "riprova"
    return aperti


def _agenti(
    s: "Strumenti", eventi: list[dict[str, Any]], turni: list[Turno], spesa: dict[str, float],
    viva: bool, finta: bool,
) -> list[dict[str, Any]]:
    aperti: dict[str, list[dict[str, Any]]] = defaultdict(list)
    if viva:
        for (agente, _, _), voce in _in_corso(eventi).items():
            aperti[agente].append(voce)
    voci = []
    for agente in AGENTI:
        suoi = [e for e in eventi if e.get("agente") == agente and e["tipo"] != "consulta"]
        fatti = [t for t in turni if t.agente == agente]
        # Il lavoro fatto dal codice non è un turno di un modello: si conta a parte.
        passaggi = {
            (e["giro"], e.get("persona")): e["stato"] for e in suoi if e["tipo"] == "fine"
        }
        if aperti[agente]:
            attivi = any(v["stato"] != "in_coda" for v in aperti[agente])
            stato = "attivo" if attivi else "in_coda"
        elif not suoi and not fatti:
            stato = "non_partito"
        else:
            stato = "in_pausa" if viva else "concluso"
        misurati = [t.ms for t in fatti if t.ms is not None]
        voci.append({
            "id": agente, "stato": stato, "attive": aperti[agente],
            "svolti": sum(t.stato == "svolto" for t in fatti)
            + sum(x == "concluso" for x in passaggi.values()),
            "non_svolti": sum(t.stato == "non_svolto" for t in fatti),
            "riprove": sum(e["tipo"] == "riprova" and "archivio" not in e for e in suoi),
            "ms_medio": round(sum(misurati) / len(misurati)) if misurati else None,
            "ultimo": suoi[-1]["quando"] if suoi else None,
            "speso_usd": None if finta else spesa.get(agente),
            "modello": None if finta or agente == "unione"
            else s.config.agenti.get(agente, {}).get("modello"),
        })
    return voci


def _archivi(eventi: list[dict[str, Any]]) -> list[dict[str, Any]]:
    per_archivio: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for e in eventi:
        if e.get("archivio"):
            per_archivio[e["archivio"]].append(e)
    voci = []
    for archivio, tutti in sorted(per_archivio.items()):
        letture = [e for e in tutti if e["tipo"] == "consulta"]
        tempi = [e["ms"] for e in letture if e["ms"] is not None and e["stato"] == "ok"]
        falliti = [e for e in letture if e["stato"] == "errore"]
        voci.append({
            "id": archivio,
            "riuscite": sum(e["stato"] == "ok" for e in letture),
            "fallite": len(falliti),
            "non_partite": sum(e["stato"] == "non_cercato" for e in letture),
            "da_cache": sum(bool(e["cache"]) for e in letture),
            "schede": sum(e["risultati"] or 0 for e in letture),
            "riprove": sum(e["tipo"] == "riprova" for e in tutti),
            "ms_medio": round(sum(tempi) / len(tempi)) if tempi else None,
            "ultimo": tutti[-1]["quando"],
            "ultimo_errore": falliti[-1]["motivo"] if falliti else "",
        })
    return voci


async def _messaggi(
    s: "Strumenti", rid: str, turni: list[Turno], viva: bool
) -> list[dict[str, Any]]:
    obiezioni = await s.db.leggi(Obiezione, rid)
    richieste = await s.db.leggi(Richiesta, rid)
    ids = {x.persona_id for x in (*obiezioni, *richieste)}
    if not ids:
        return []
    esclusi = await Esclusi.carica(s.db)
    persone = {
        p.id: p for p in await s.db.leggi_molti(Persona, rid, sorted(ids))
        if not esclusi.comprende(p)
    }
    requisiti = {r.id: r.testo for r in await s.db.leggi(Requisito, rid)}
    affermazioni = {a.id: a for a in await s.db.leggi(Affermazione, rid)}
    ore = {(t.persona_id, t.agente, t.giro): t for t in turni}

    def ora(persona: str, agente: str, giro: str) -> str | None:
        t = ore.get((persona, agente, giro))
        return t.fine if t and t.stato == "svolto" else None

    messaggi: list[dict[str, Any]] = []
    for o in obiezioni:
        if o.persona_id not in persone:
            continue
        a = affermazioni.get(o.oggetto)
        turno = ore.get((o.persona_id, o.verso, f"dopo-{o.scambio}"))
        messaggi.append({
            "id": o.id, "tipo": "obiezione", "persona": o.persona_id,
            "nome": persone[o.persona_id].nome, "scambio": o.scambio, "da": "scettico",
            "a": o.verso, "oggetto": "identita" if a is None else a.tipo,
            "requisito": requisiti.get(a.requisito_id or "", "") if a else "",
            "testo": o.motivo, "esito_proposto": o.esito_proposto,
            "quando": ora(o.persona_id, "scettico", str(o.scambio)),
            "risposta": {
                "azione": o.risposta.azione, "testo": o.risposta.testo,
                "prove": len(o.risposta.prove),
                "quando": ora(o.persona_id, o.verso, f"dopo-{o.scambio}"),
            } if o.risposta else None,
            "stato": o.stato, "chiusura": o.chiusura,
            "motivo": turno.motivo if turno and turno.stato == "non_svolto" else None,
        })
    for q in richieste:
        if q.persona_id not in persone:
            continue
        attesa = q.stato == "non_cercato" and not q.motivo
        messaggi.append({
            "id": q.id, "tipo": "richiesta", "persona": q.persona_id,
            "nome": persone[q.persona_id].nome, "scambio": q.scambio, "da": "scettico",
            "a": "fonte_paper" if q.fonte == "paper" else "fonte_tesi", "oggetto": "prova",
            "requisito": requisiti.get(q.requisito_id, ""), "testo": q.cosa,
            "quando": ora(q.persona_id, "scettico", str(q.scambio)),
            "stato": "in_corso" if attesa and viva else q.stato, "prove": len(q.prove),
        })
    lavori = await _citati(s, rid, messaggi)
    messaggi = [_leggibile(m, lavori) for m in messaggi]
    messaggi.sort(key=lambda m: (m["quando"] or "", m["nome"], m["scambio"], m["id"]))
    return messaggi


async def _citati(s: "Strumenti", rid: str, messaggi: list[dict[str, Any]]) -> dict[str, Lavoro]:
    ids = set(RIMANDO.findall(json.dumps(messaggi, ensure_ascii=False)))
    return {x.id: x for x in await s.db.leggi_molti(Lavoro, rid, sorted(ids))} if ids else {}


def _leggibile(x: Any, lavori: dict[str, Lavoro]) -> Any:
    from app.agenti.esame import sciogli_rimandi

    return sciogli_rimandi(x, {}, lavori)
