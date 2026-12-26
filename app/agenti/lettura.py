"""Ogni agente delle fonti legge i propri lavori per i profili selezionati."""

from app.agenti.base import Strumenti, crea_prova, requisiti_attivi, scegli_lavori
from app.agenti.estrazione import leggi_riassunti
from app.agenti.unione import calcola_tocchi
from app.db import adesso
from app.modelli import Fonte, Lavoro, Persona, Prova, StatoRequisito

LAVORI_PER_PERSONA = 4


async def leggi_profili(s: Strumenti, ricerca_id: str, fonte: Fonte) -> dict[str, int]:
    requisiti = await requisiti_attivi(s, ricerca_id)
    persone = sorted(
        (p for p in await s.db.leggi(Persona, ricerca_id) if p.ordine is not None),
        key=lambda p: p.ordine or 0,
    )
    tutti = {i for p in persone for i in p.firme}
    lavori = {x.id: x for x in await s.db.leggi_molti(Lavoro, ricerca_id, sorted(tutti))}
    tocchi = calcola_tocchi(list(lavori.values()), requisiti)
    da_leggere: dict[str, Lavoro] = {}
    for p in persone:
        suoi = [lavori[i] for i in p.firme if i in lavori]
        for x in scegli_lavori(p, suoi, tocchi, LAVORI_PER_PERSONA):
            if x.fonte == fonte and tocchi[x.id]:
                da_leggere[x.id] = x
    letti = await leggi_riassunti(s, ricerca_id, fonte, da_leggere.values(), requisiti)
    prove: list[Prova] = []
    for p in persone:
        for lavoro_id, requisito_id, estratto in letti.estratti:
            if lavoro_id in p.firme:
                prove.append(crea_prova(p, lavori[lavoro_id], estratto, requisito_id))
    await s.db.salva(prove)
    trovati = {r for _, r, _ in letti.estratti}
    aggiornati = []
    for stato in await s.db.leggi(StatoRequisito, ricerca_id):
        if stato.fonte != fonte or stato.stato in ("errore", "non_cercato"):
            continue
        if stato.requisito_id in trovati:
            stato.stato = "trovato"
        elif letti.letti or not da_leggere:
            stato.stato = "non_trovato"
        else:
            # Nessun riassunto letto: non si può dire "non trovato".
            stato.stato, stato.motivo = "non_cercato", letti.motivo
        aggiornati.append(stato)
    await s.db.salva(aggiornati)
    numeri = {"lavori": len(letti.letti), "estratti": len(letti.estratti),
              "scartati": letti.scartati}
    await s.db.evento(ricerca_id, "lettura", fonte=fonte, **numeri)
    await s.db.aggiorna_ricerca(ricerca_id, dati={f"lettura_{fonte}": numeri | {"ora": adesso()}})
    return numeri


