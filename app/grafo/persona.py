"""Sottografo di una persona: due esami insieme, poi scettico e al massimo due scambi."""

from typing import Any

from langgraph.graph import END, START, StateGraph

from app.agenti import competenza, percorso, prove_nuove, risposte, scettico
from app.agenti.base import Strumenti
from app.agenti.esame import apri
from app.agenti.giudizio import giudica
from app.grafo.stato import StatoPersona, UscitaPersona
from app.modelli import Prova, Richiesta

MASSIMO_SCAMBI = 2


def grafo_persona(s: Strumenti) -> Any:
    async def nodo_competenza(st: StatoPersona) -> dict[str, Any]:
        f = await apri(s, st["ricerca_id"], st["persona_id"])
        return {"competenza": await competenza.esamina(s, f)}

    async def nodo_percorso(st: StatoPersona) -> dict[str, Any]:
        f = await apri(s, st["ricerca_id"], st["persona_id"])
        return {"percorso": await percorso.esamina(s, f)}

    async def nodo_scettico(st: StatoPersona) -> dict[str, Any]:
        giro = st.get("giro", 0) + 1
        f = await apri(s, st["ricerca_id"], st["persona_id"])
        aperte = await scettico.esamina(s, f, giro)
        return {
            "giro": giro, "aperte": aperte or 0,
            "scettico": st.get("scettico", True) and (giro > 1 or aperte is not None),
        }

    async def nodo_prove(st: StatoPersona) -> dict[str, Any]:
        f = await apri(s, st["ricerca_id"], st["persona_id"])
        await prove_nuove.cerca(s, f, st["giro"])
        return {}

    async def nodo_risposte(st: StatoPersona) -> dict[str, Any]:
        rid, pid, scambio = st["ricerca_id"], st["persona_id"], st["giro"]
        f = await apri(s, rid, pid)
        ids = [
            i for q in await s.db.leggi(Richiesta, rid, persona_id=pid)
            if q.scambio == scambio for i in q.prove
        ]
        await risposte.rispondi(s, f, scambio, await s.db.leggi_molti(Prova, rid, ids))
        return {}

    async def nodo_chiudi(st: StatoPersona) -> dict[str, Any]:
        valida = await giudica(s, st["ricerca_id"], st["persona_id"])
        return {
            "persone": {
                st["persona_id"]: {"valido": valida, "scambi": max(st.get("giro", 1) - 1, 0)}
            }
        }

    def dopo_esame(st: StatoPersona) -> str:
        """Senza i due esami lo scettico non ha nulla da controllare."""
        return "scettico" if st.get("competenza") and st.get("percorso") else "chiudi"

    def dopo_scettico(st: StatoPersona) -> str:
        return "prove_nuove" if st["aperte"] and st["giro"] <= MASSIMO_SCAMBI else "chiudi"

    g = StateGraph(StatoPersona, output_schema=UscitaPersona)
    g.add_node("competenza", nodo_competenza)
    g.add_node("percorso", nodo_percorso)
    g.add_node("esaminati", lambda st: {})
    g.add_node("scettico", nodo_scettico)
    g.add_node("prove_nuove", nodo_prove)
    g.add_node("risposte", nodo_risposte)
    g.add_node("chiudi", nodo_chiudi)
    g.add_edge(START, "competenza")
    g.add_edge(START, "percorso")
    g.add_edge(["competenza", "percorso"], "esaminati")
    g.add_conditional_edges("esaminati", dopo_esame, ["scettico", "chiudi"])
    g.add_conditional_edges("scettico", dopo_scettico, ["prove_nuove", "chiudi"])
    g.add_edge("prove_nuove", "risposte")
    g.add_edge("risposte", "scettico")
    g.add_edge("chiudi", END)
    return g.compile()
