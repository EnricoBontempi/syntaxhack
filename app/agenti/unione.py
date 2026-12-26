"""Unione dei profili e prima selezione in codice: nessun modello."""

from typing import Any

from app.agenti import fonte_paper, fonte_tesi
from app.agenti.base import (
    ANNI_RECENTI,
    Strumenti,
    lingua_di,
    posizione_di,
    recente,
    requisiti_attivi,
    tocca,
)
from app.frasi import frase
from app.modelli import Lavoro, Persona, Requisito, StatoRequisito, Unione
from app.privacy import Esclusi
from app.regole.esiti import diretta
from app.unione.regole import unisci

PROFILI_LETTI = 60
TESI_DA_COMPLETARE = 150
AUTORI_DA_COMPLETARE = 200


def calcola_tocchi(lavori: list[Lavoro], requisiti: list[Requisito]) -> dict[str, set[str]]:
    return {x.id: {r.id for r in requisiti if tocca(x, r)} for x in lavori}


async def nessuna_fonte(s: Strumenti, ricerca_id: str) -> bool:
    stati = await s.db.leggi(StatoRequisito, ricerca_id)
    return bool(stati) and all(x.stato in ("errore", "non_cercato") for x in stati)


async def unisci_profili(s: Strumenti, ricerca_id: str) -> dict[str, Any]:
    requisiti = await requisiti_attivi(s, ricerca_id)
    indispensabili = {r.id for r in requisiti if r.tipo == "indispensabile"}
    lavori = await s.db.leggi(Lavoro, ricerca_id)
    tocchi = calcola_tocchi(lavori, requisiti)

    def merito(x: Lavoro) -> tuple[int, str, str]:
        return (len(tocchi[x.id] & indispensabili), x.data, x.id)

    tesi = sorted(
        (x for x in lavori if x.fonte == "tesi" and tocchi[x.id] & indispensabili),
        key=merito, reverse=True,
    )[:TESI_DA_COMPLETARE]
    forzati = await fonte_paper.completa(s, ricerca_id, tesi)
    autori: list[str] = []
    for x in sorted((x for x in lavori if x.fonte == "paper"), key=merito, reverse=True):
        autori += [
            a.id_autore for a in x.autori
            if a.id_autore and (a.posizione == "primo" or a.corrispondente)
        ]
    await fonte_tesi.completa(
        s, ricerca_id, list(dict.fromkeys(autori))[:AUTORI_DA_COMPLETARE]
    )

    lavori = await s.db.leggi(Lavoro, ricerca_id)
    persone, unioni = unisci(ricerca_id, lavori, forzati)
    esclusi = await Esclusi.carica(s.db)
    persone = [p for p in persone if not esclusi.comprende(p)]
    tenute = {p.id for p in persone}
    scelti = seleziona(
        persone, lavori, requisiti, await lingua_di(s, ricerca_id), PROFILI_LETTI
    )
    await s.db.salva(persone, [u for u in unioni if u.persona_id in tenute])
    esiti = [u.esito for u in unioni if u.persona_id in tenute]
    numeri = {
        "persone": len(persone),
        "certe": esiti.count("certa"),
        "probabili": esiti.count("probabile"),
        "segnalate": sum(u.segnalata for u in unioni if u.persona_id in tenute),
        "da_leggere": len(scelti),
    }
    await s.db.aggiorna_ricerca(ricerca_id, dati={"unione": numeri})
    await s.db.evento(ricerca_id, "unione", **numeri)
    return numeri


def seleziona(
    persone: list[Persona],
    lavori: list[Lavoro],
    requisiti: list[Requisito],
    lingua: str,
    quanti: int,
) -> list[Persona]:
    """Segna ogni persona: da leggere (con un ordine) oppure esclusa, sempre con un motivo."""
    indispensabili = {r.id for r in requisiti if r.tipo == "indispensabile"}
    tocchi = calcola_tocchi(lavori, requisiti)
    per_id = {x.id: x for x in lavori}
    in_gara: list[tuple[tuple[Any, ...], Persona, int]] = []
    for p in persone:
        principali: set[str] = set()
        tutti: set[str] = set()
        primi_recenti = 0
        for i in p.firme:
            suoi = tocchi[i] & indispensabili
            tutti |= suoi
            posto = posizione_di(p, per_id[i])
            if diretta(posto):
                principali |= suoi
            if posto == "primo" and suoi and recente(per_id[i].data):
                primi_recenti += 1
        if not principali:
            p.stato, p.motivo = "esclusa", frase("nessun_indispensabile", lingua)
        elif not recente(p.ultimo_lavoro):
            p.stato = "esclusa"
            p.motivo = frase(
                "non_recente", lingua, anni=ANNI_RECENTI, ultimo=p.ultimo_lavoro[:4]
            )
        else:
            chiave = (len(principali), len(tutti), min(primi_recenti, 4), p.ultimo_lavoro, p.id)
            in_gara.append((chiave, p, len(principali)))
    in_gara.sort(key=lambda x: x[0], reverse=True)
    for n, (_, p, coperti) in enumerate(in_gara):
        if n < quanti:
            p.ordine = n + 1
        else:
            p.stato = "esclusa"
            p.motivo = frase(
                "fuori_dai_letti", lingua, n=coperti, m=len(indispensabili), quanti=quanti
            )
    return [p for _, p, _ in in_gara[:quanti]]


async def unioni_di(s: Strumenti, persona: Persona) -> list[Unione]:
    return await s.db.leggi(Unione, persona.ricerca_id, persona_id=persona.id)
