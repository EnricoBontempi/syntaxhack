"""Da 120 profili letti a una lista di 20. Chi resta fuori ha un motivo scritto (R12)."""

import asyncio
from typing import Any, Literal

from app.agenti.base import (
    NOME_LINGUA,
    Sigle,
    Strumenti,
    lingua_di,
    posizione_di,
    recente,
    requisiti_attivi,
    testo_coperto,
)
from app.agenti.unione import calcola_tocchi, pesi_dei_requisiti
from app.frasi import frase
from app.llm.client import NonSvolto
from app.modelli import Lavoro, Persona, Prova, Rigido
from app.regole.esiti import diretta

PROFILI_PER_VOLTA = 12
LUNGHEZZA_LISTA = 20


class Giudizio(Rigido):
    requisito: str
    pertinenza: Literal["diretta", "vicina", "no"]


class ProfiloLetto(Rigido):
    persona: str
    al_centro: bool
    requisiti: list[Giudizio]
    perche: str


class RispostaScrematura(Rigido):
    profili: list[ProfiloLetto]


def _controlla(persone: set[str], requisiti: set[str]) -> Any:
    def controlla(r: RispostaScrematura) -> list[str]:
        errori = []
        if sorted(p.persona for p in r.profili) != sorted(persone):
            errori.append("ogni persona va trattata una volta: " + ", ".join(sorted(persone)))
        for p in r.profili:
            if sorted(g.requisito for g in p.requisiti) != sorted(requisiti):
                errori.append(f"{p.persona}: ogni requisito va trattato una volta")
        return errori

    return controlla


async def crea_lista(s: Strumenti, ricerca_id: str) -> list[str]:
    lingua = await lingua_di(s, ricerca_id)
    ricerca = await s.db.ricerca(ricerca_id)
    requisiti = [
        r for r in await requisiti_attivi(s, ricerca_id) if r.tipo == "indispensabile"
    ]
    persone = sorted(
        (p for p in await s.db.leggi(Persona, ricerca_id) if p.ordine is not None),
        key=lambda p: p.ordine or 0,
    )
    ids = sorted({i for p in persone for i in p.firme})
    lavori = {x.id: x for x in await s.db.leggi_molti(Lavoro, ricerca_id, ids)}
    prove: dict[str, list[Prova]] = {p.id: [] for p in persone}
    for prova in await s.db.leggi(Prova, ricerca_id):
        if prova.persona_id in prove:
            prove[prova.persona_id].append(prova)
    sigle_r = Sigle.per("R", [r.id for r in requisiti])

    def scheda(sigla: str, p: Persona) -> dict[str, Any]:
        suoi = sorted((lavori[i] for i in p.firme), key=lambda x: x.data, reverse=True)
        return {
            "id": sigla,
            "lavori_recenti": [
                {
                    "titolo": testo_coperto(x, x.titolo), "anno": x.data[:4],
                    "tipo": x.fonte, "firma": posizione_di(p, x),
                }
                for x in suoi[:6]
            ],
            "prove": [
                {
                    "requisito": sigle_r.da_id[e.requisito_id], "estratto": e.estratto,
                    "firma": e.posizione, "anno": e.data_fonte[:4],
                }
                for e in prove[p.id] if e.requisito_id in sigle_r.da_id
            ][:12],
        }

    letti: dict[str, ProfiloLetto] = {}
    motivi: dict[str, str] = {}

    async def gruppo(n: int, blocco: list[Persona]) -> None:
        sigle_p = Sigle.per("P", [p.id for p in blocco])
        esito = await s.modelli.chiedi(
            ricerca_id=ricerca_id, agente="scrematura", giro=f"gruppo-{n}",
            dati={
                "ruolo": ricerca["titolo"] if ricerca else "",
                "profili": [scheda(k, p) for k, p in zip(sigle_p.a_id, blocco, strict=True)],
            },
            compito={
                "lingua": NOME_LINGUA[lingua],
                "requisiti": [{"id": sigle_r.da_id[r.id], "testo": r.testo} for r in requisiti],
            },
            schema=RispostaScrematura,
            controlla=_controlla(set(sigle_p.a_id), set(sigle_r.a_id)),
        )
        if isinstance(esito, NonSvolto):
            motivi.update({p.id: esito.motivo for p in blocco})
            return
        letti.update({sigle_p.a_id[x.persona]: x for x in esito.valore.profili})

    await asyncio.gather(
        *(
            gruppo(n, persone[i : i + PROFILI_PER_VOLTA])
            for n, i in enumerate(range(0, len(persone), PROFILI_PER_VOLTA), 1)
        )
    )

    def dirette(p: Persona) -> int:
        """Requisiti con prova pertinente e firma principale."""
        firmati = {e.requisito_id for e in prove[p.id] if diretta(e.posizione)}
        return sum(
            g.pertinenza == "diretta" and sigle_r.a_id[g.requisito] in firmati
            for g in letti[p.id].requisiti
        )

    def _lavori_diretti(p: Persona) -> int:
        buoni = {
            sigle_r.a_id[g.requisito] for g in letti[p.id].requisiti if g.pertinenza == "diretta"
        }
        return len({
            e.lavoro_id for e in prove[p.id] if e.requisito_id in buoni and diretta(e.posizione)
        })

    pesi = pesi_dei_requisiti(
        calcola_tocchi(await s.db.leggi(Lavoro, ricerca_id), requisiti), {r.id for r in requisiti}
    )

    def _forza(p: Persona, g: Giudizio) -> float:
        if g.pertinenza == "no":
            return 0.0
        firme = {e.posizione for e in prove[p.id] if e.requisito_id == sigle_r.a_id[g.requisito]}
        principale = any(diretta(x) for x in firme)
        return {"diretta": 1.0, "vicina": 0.4}[g.pertinenza] * (1.0 if principale else 0.4)

    def chiave(p: Persona) -> tuple[Any, ...]:
        """Al centro del ruolo, più requisiti dimostrati di persona, più lavori che li dimostrano
        (un lavoro solo dice poco), prove più forti, più lavoro recente in prima persona.
        Chi non è stato letto viene dopo, con l'ordine della prima selezione."""
        if p.id not in letti:
            return (1, 0, 0, 0, 0, 0, p.ordine or 0)
        x = letti[p.id]
        coperti = sum(g.pertinenza != "no" for g in x.requisiti)
        forza = sum(pesi[sigle_r.a_id[g.requisito]] * _forza(p, g) for g in x.requisiti)
        primi = sum(
            posizione_di(p, lavori[i]) == "primo" and recente(lavori[i].data) for i in p.firme
        )
        return (0 if x.al_centro and coperti else 2, -dirette(p), -min(_lavori_diretti(p), 6),
                -round(forza, 3), -coperti, -min(primi, 5), p.ordine or 0)

    in_fila = sorted(persone, key=chiave)
    lista: list[str] = []
    for p in in_fila:
        letto = letti.get(p.id)
        utile = letto is None or (
            letto.al_centro and any(g.pertinenza != "no" for g in letto.requisiti)
        )
        if utile and len(lista) < LUNGHEZZA_LISTA:
            lista.append(p.id)
            p.stato, p.motivo, p.ordine = "in_lista", "", len(lista)
            continue
        p.stato = "esclusa"
        if letto is None:
            p.motivo = frase("non_letta", lingua, perche=frase(motivi[p.id], lingua))
        elif not letto.al_centro:
            p.motivo = frase("altro_campo", lingua, perche=letto.perche)
        else:
            p.motivo = frase(
                "fuori_dalla_lista", lingua, n=dirette(p), m=len(requisiti),
                quanti=LUNGHEZZA_LISTA, perche=letto.perche,
            )
        p.ordine = None
    await s.db.salva(persone)
    await s.db.evento(ricerca_id, "lista", persone=len(lista), letti=len(letti))
    return lista
