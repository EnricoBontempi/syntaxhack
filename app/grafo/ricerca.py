"""Grafo della ricerca (R24): requisiti, conferma, fonti in parallelo, unione, lettura,
scrematura, esame delle persone, dossier."""

from typing import Any

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send, interrupt

from app import dossier
from app.agenti import fonte_paper, fonte_tesi, lettura, requisiti, scrematura
from app.agenti import unione as agente_unione
from app.agenti.base import Strumenti
from app.db import adesso
from app.grafo.persona import grafo_persona
from app.grafo.stato import StatoPersona, StatoRicerca
from app.modelli import Persona
from app.osserva import passaggio


def grafo_ricerca(s: Strumenti, checkpointer: Any = None) -> Any:
    limiti = s.config.limiti

    async def passo(ricerca_id: str, nome: str) -> None:
        await s.db.evento(ricerca_id, "passo", passo=nome)

    async def nodo_requisiti(st: StatoRicerca) -> dict[str, Any]:
        rid = st["ricerca_id"]
        await passo(rid, "requisiti")
        esito = await requisiti.estrai(s, rid)
        if (await s.db.ricerca(rid) or {}).get("fermata"):
            # Fermata mentre leggeva: non si chiede la conferma di un lavoro annullato.
            await s.db.aggiorna_ricerca(rid, stato="annullata", finita=adesso())
            await passo(rid, "annullata")
            return {"avvio": "annullata"}
        if esito == "ok":
            await requisiti.giudica_fonti(s, rid)
            await s.db.aggiorna_ricerca(rid, stato="da_confermare")
        else:
            # Per un turno non svolto il motivo vero (tetto, errore) è già scritto.
            dati = {} if esito == "non_svolto" else {"motivo_stop": esito}
            await s.db.aggiorna_ricerca(rid, stato="non_partita", finita=adesso(), dati=dati)
        await passo(rid, "da_confermare" if esito == "ok" else "non_partita")
        return {"avvio": esito}

    async def nodo_conferma(st: StatoRicerca) -> dict[str, Any]:
        interrupt({"attesa": "conferma"})  # non fa nulla prima: il nodo si può ripetere
        rid = st["ricerca_id"]
        ricerca = await s.db.ricerca(rid)
        if ricerca and ricerca["dati"].get("requisiti_cambiati"):
            await requisiti.giudica_fonti(s, rid)  # i numeri devono valere per ciò che si cerca
        await passo(rid, "fonti")
        return {"gruppo": 0}

    async def nodo_paper(st: StatoRicerca) -> dict[str, Any]:
        async with passaggio(s.db, st["ricerca_id"], "fonte_paper", "ricerca"):
            stati = await fonte_paper.cerca(s, st["ricerca_id"])
        return {"fonti": {r: {"paper": x} for r, x in stati.items()}}

    async def nodo_tesi(st: StatoRicerca) -> dict[str, Any]:
        async with passaggio(s.db, st["ricerca_id"], "fonte_tesi", "ricerca"):
            stati = await fonte_tesi.cerca(s, st["ricerca_id"])
        return {"fonti": {r: {"tesi": x} for r, x in stati.items()}}

    async def nodo_unione(st: StatoRicerca) -> dict[str, Any]:
        rid = st["ricerca_id"]
        if await agente_unione.nessuna_fonte(s, rid):
            fermata = (await s.db.ricerca(rid) or {}).get("fermata")
            motivo = "fermata" if fermata else "nessuna_fonte"
            await s.db.aggiorna_ricerca(
                rid, stato="senza_fonti", finita=adesso(), dati={"motivo_stop": motivo}
            )
            await passo(rid, "senza_fonti")
            return {"nessuna_fonte": True}
        await passo(rid, "unione")
        async with passaggio(s.db, rid, "unione", "confronto"):
            await agente_unione.unisci_profili(s, rid)
        await passo(rid, "lettura")
        return {"nessuna_fonte": False}

    async def nodo_lettura_paper(st: StatoRicerca) -> dict[str, Any]:
        await lettura.leggi_profili(s, st["ricerca_id"], "paper")
        return {}

    async def nodo_lettura_tesi(st: StatoRicerca) -> dict[str, Any]:
        await lettura.leggi_profili(s, st["ricerca_id"], "tesi")
        return {}

    async def nodo_scrematura(st: StatoRicerca) -> dict[str, Any]:
        await passo(st["ricerca_id"], "scrematura")
        lista = await scrematura.crea_lista(s, st["ricerca_id"])
        await passo(st["ricerca_id"], "esame")
        return {"lista": lista, "gruppo": 1}

    async def nodo_valuta(st: StatoRicerca) -> dict[str, Any]:
        """Secondo gruppo solo con meno di 5 valide, una volta sola, mai dopo una fermata."""
        rid = st["ricerca_id"]
        ricerca = await s.db.ricerca(rid)
        assert ricerca is not None
        modo = limiti["ricerca"][ricerca["modo"]]
        validi = sum(bool(p.get("valido")) for p in st.get("persone", {}).values())
        gruppo = st.get("gruppo", 1)
        resto = st.get("lista", [])[gruppo * modo["per_gruppo"] :]
        altro = (
            validi < limiti["valide"]["minimo_per_fermarsi"]
            and gruppo < modo["gruppi"] and bool(resto) and not ricerca["fermata"]
        )
        if altro:
            await s.db.evento(rid, "secondo_gruppo", validi=validi)
            return {"gruppo": gruppo + 1}
        if resto and validi < limiti["valide"]["minimo_per_fermarsi"]:
            motivo = "fermata" if ricerca["fermata"] else "limite_gruppo"
            await s.db.aggiorna_ricerca(rid, dati={"motivo_fine_gruppo": motivo})
        return {"gruppo": 0}

    async def nodo_redazione(st: StatoRicerca) -> dict[str, Any]:
        rid = st["ricerca_id"]
        await passo(rid, "redazione")
        await dossier.componi(s, rid)
        await s.db.aggiorna_ricerca(rid, stato="finita", finita=adesso())
        await passo(rid, "finita")
        return {}

    async def in_fila(st: StatoRicerca) -> list[Send] | str:
        ricerca = await s.db.ricerca(st["ricerca_id"])
        assert ricerca is not None
        quanti = limiti["ricerca"][ricerca["modo"]]["per_gruppo"]
        gruppo = st.get("gruppo", 0)
        if gruppo == 0:
            return "redazione"
        scelti = st.get("lista", [])[(gruppo - 1) * quanti : gruppo * quanti]
        esistenti = await s.db.leggi_molti(Persona, st["ricerca_id"], scelti)
        invii = [
            Send("persona", StatoPersona(ricerca_id=st["ricerca_id"], persona_id=p.id))
            for p in esistenti
        ]
        return invii or "redazione"

    g = StateGraph(StatoRicerca)
    g.add_node("requisiti", nodo_requisiti)
    g.add_node("conferma", nodo_conferma)
    g.add_node("fonte_paper", nodo_paper)
    g.add_node("fonte_tesi", nodo_tesi)
    g.add_node("unione", nodo_unione)
    g.add_node("lettura_paper", nodo_lettura_paper)
    g.add_node("lettura_tesi", nodo_lettura_tesi)
    g.add_node("scrematura", nodo_scrematura)
    g.add_node("persona", grafo_persona(s))
    g.add_node("valuta", nodo_valuta)
    g.add_node("redazione", nodo_redazione)
    g.add_edge(START, "requisiti")
    g.add_conditional_edges(
        "requisiti", lambda st: "conferma" if st["avvio"] == "ok" else END, ["conferma", END]
    )
    g.add_edge("conferma", "fonte_paper")
    g.add_edge("conferma", "fonte_tesi")
    g.add_edge(["fonte_paper", "fonte_tesi"], "unione")
    g.add_conditional_edges(
        "unione",
        lambda st: END if st["nessuna_fonte"] else ["lettura_paper", "lettura_tesi"],
        ["lettura_paper", "lettura_tesi", END],
    )
    g.add_edge(["lettura_paper", "lettura_tesi"], "scrematura")
    g.add_conditional_edges("scrematura", in_fila, ["persona", "redazione"])
    g.add_edge("persona", "valuta")
    g.add_conditional_edges("valuta", in_fila, ["persona", "redazione"])
    g.add_edge("redazione", END)
    return g.compile(checkpointer=checkpointer)
