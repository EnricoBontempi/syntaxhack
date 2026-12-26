"""Unione dei profili e prima selezione in codice: nessun modello."""

import asyncio
import math
from collections import defaultdict
from typing import Any

from app.agenti import fonte_paper, fonte_tesi
from app.agenti.base import (
    ANNI_RECENTI,
    Strumenti,
    lingua_di,
    nel_campo,
    posizione_di,
    recente,
    requisiti_attivi,
    tocca,
)
from app.frasi import frase
from app.modelli import Lavoro, Persona, Requisito, StatoRequisito, Unione
from app.privacy import Esclusi
from app.regole.esiti import diretta
from app.unione.regole import unisci, unisci_versioni

PROFILI_LETTI = 120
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

    esclusi = await Esclusi.carica(s.db)
    lingua = await lingua_di(s, ricerca_id)

    async def unisci_e_scegli() -> tuple[list[Persona], list[Unione], list[Persona]]:
        lavori = await s.db.leggi(Lavoro, ricerca_id)
        cambiati, tolti = unisci_versioni(lavori)
        if tolti:
            await s.db.salva(cambiati)
            await s.db.togli(Lavoro, ricerca_id, tolti)
            lavori = await s.db.leggi(Lavoro, ricerca_id)
        puliti, via = await asyncio.to_thread(esclusi.togli_dai_lavori, lavori)
        if puliti or via:
            await s.db.salva(puliti)
            await s.db.togli(Lavoro, ricerca_id, via)
            lavori = await s.db.leggi(Lavoro, ricerca_id)
        persone, unioni = unisci(ricerca_id, lavori, forzati)
        persone = [p for p in persone if not esclusi.comprende(p)]
        for i in (i for u in unioni for i in u.indizi):
            if esclusi.cita(f"{i.a} | {i.b}"):
                i.a = i.b = "[removed]"
        return persone, unioni, seleziona(persone, lavori, requisiti, lingua, PROFILI_LETTI)

    persone, unioni, scelti = await unisci_e_scegli()
    if await fonte_paper.storia_intera(s, ricerca_id, scelti):
        persone, unioni, scelti = await unisci_e_scegli()
    tenute = {p.id for p in persone}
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
    pesi = pesi_dei_requisiti(tocchi, indispensabili)
    campo = {x.id: any(nel_campo(x, r) for r in requisiti) for x in lavori}
    in_gara: list[tuple[tuple[Any, ...], Persona, int]] = []
    for p in persone:
        principali: set[str] = set()
        for i in p.firme:
            if diretta(posizione_di(p, per_id[i])):
                principali |= tocchi[i] & indispensabili
        if not principali:
            p.stato, p.motivo = "esclusa", frase("nessun_indispensabile", lingua)
        elif not recente(p.ultimo_lavoro):
            p.stato = "esclusa"
            p.motivo = frase(
                "non_recente", lingua, anni=ANNI_RECENTI, ultimo=p.ultimo_lavoro[:4]
            )
        else:
            punti = affinita(p, per_id, tocchi, pesi, campo)
            chiave = (round(punti, 6), p.ultimo_lavoro, p.id)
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


def pesi_dei_requisiti(
    tocchi: dict[str, set[str]], indispensabili: set[str]
) -> dict[str, float]:
    """Un requisito raro nei lavori raccolti distingue le persone più di uno che hanno tutti."""
    quanti = {r: sum(r in t for t in tocchi.values()) for r in indispensabili}
    grezzi = {r: math.log(1 + len(tocchi) / (1 + n)) for r, n in quanti.items()}
    massimo = max(grezzi.values(), default=1.0) or 1.0
    return {r: max(g / massimo, 0.3) for r, g in grezzi.items()}


VALORE_FIRMA = {"primo": 1.0, "corrispondente": 0.8, "ultimo": 0.4, "medio": 0.3}


def affinita(
    p: Persona, lavori: dict[str, Lavoro], tocchi: dict[str, set[str]],
    pesi: dict[str, float], campo: dict[str, bool],
) -> float:
    """Serve solo a scegliere chi leggere: non compare nel dossier e non ordina i candidati.

    Conta quanti requisiti copre la persona e con quale firma, se li copre insieme nello stesso
    lavoro, e quanta parte dei suoi lavori è nel campo del ruolo.
    """
    migliore: dict[str, float] = defaultdict(float)
    insieme, primi = 0.0, 0
    for i in p.firme:
        x = lavori[i]
        firma = posizione_di(p, x)
        # Il secondo autore di solito ha fatto molto del lavoro: per leggerlo vale più degli altri.
        valore = VALORE_FIRMA.get(firma, 0.5 if p.firme[i] == 1 else 0.3)
        valore *= 1.0 if recente(x.data) else 0.6
        suoi = tocchi[i] & pesi.keys()
        for r in suoi:
            migliore[r] = max(migliore[r], valore)
        insieme = max(insieme, valore * sum(pesi[r] for r in suoi))
        primi += posizione_di(p, x) == "primo" and bool(suoi) and recente(x.data)
    coperti = sum(pesi[r] * v for r, v in migliore.items())
    nel = sum(campo[i] for i in p.firme)
    quota = 0.4 + 0.6 * nel / len(p.firme)
    solidita = 0.7 + 0.1 * min(nel, 3)  # un solo lavoro dice poco di una persona
    return (coperti + 0.6 * insieme + 0.1 * min(primi, 4)) * quota * solidita


async def unioni_di(s: Strumenti, persona: Persona) -> list[Unione]:
    return await s.db.leggi(Unione, persona.ricerca_id, persona_id=persona.id)


async def tesi_possibili(s: Strumenti, persona: Persona) -> list[Lavoro]:
    """Tesi forse della stessa persona, non unite: si dicono, non si usano come prova."""
    if any(i.startswith("tesi:") for i in persona.profili):
        return []
    ids = {
        u.profilo_b.removeprefix("tesi:") for u in await unioni_di(s, persona)
        if u.esito == "separati" and u.segnalata and u.nota != "orcid_diversi"
        and u.profilo_b.startswith("tesi:")
    }
    trovate = await s.db.leggi_molti(Lavoro, persona.ricerca_id, sorted(ids))
    stesso = [x for x in trovate if x.autori[0].id_autore in persona.profili]
    # Con molti omonimi l'elenco non aiuterebbe nessuno.
    return (stesso or (trovate if len(trovate) == 1 else []))[:2]
