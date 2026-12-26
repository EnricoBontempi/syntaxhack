"""Agente requisiti: dal testo ai requisiti, più il giudizio sulle fonti (R2-R5)."""

from typing import Any, Literal

from pydantic import Field

from app.agenti.base import Strumenti
from app.fonti.http import Chi
from app.fonti.strumenti import Compito, esegui
from app.ids import id_stabile
from app.llm.client import NonSvolto
from app.modelli import FONTI, Requisito, Rigido, TipoRequisito
from app.regole.ammissibili import motivo_rifiuto
from app.testi import estratto_presente

MASSIMO, MASSIMO_INDISPENSABILI, LAVORI_SUFFICIENTI = 10, 6, 100


class RequisitoLetto(Rigido):
    testo: str
    citazione: str
    tipo: TipoRequisito
    verificabile: bool
    perche_no: str
    termini: list[str]
    contesto: list[str]


class Rifiutato(Rigido):
    testo: str
    motivo: str


class RispostaRequisiti(Rigido):
    lingua: Literal["it", "en", "altra"]
    vaga: bool
    cosa_manca: str
    requisiti: list[RequisitoLetto] = Field(default_factory=list)
    rifiutati: list[Rifiutato] = Field(default_factory=list)


def _controlla(testo: str) -> Any:
    def controlla(r: RispostaRequisiti) -> list[str]:
        if r.vaga or r.lingua == "altra":
            return []
        errori = []
        if not r.requisiti:
            errori.append("nessun requisito: se il testo è troppo vago scrivi vaga=true")
        if len(r.requisiti) > MASSIMO:
            errori.append(f"troppi requisiti: massimo {MASSIMO}")
        if sum(q.tipo == "indispensabile" for q in r.requisiti) > MASSIMO_INDISPENSABILI:
            errori.append(f"troppi indispensabili: massimo {MASSIMO_INDISPENSABILI}")
        for q in r.requisiti:
            if not q.testo.strip():
                errori.append("un requisito è vuoto")
            if not estratto_presente(q.citazione, testo, minimo=3):
                errori.append(f'la citazione "{q.citazione[:80]}" non è nel testo')
            if q.verificabile and not 3 <= len([t for t in q.termini if t.strip()]) <= 8:
                errori.append(f'"{q.testo[:60]}": servono da 3 a 8 termini')
            if q.verificabile and not 1 <= len([t for t in q.contesto if t.strip()]) <= 4:
                errori.append(f'"{q.testo[:60]}": servono da 1 a 4 termini di contesto')
        return errori

    return controlla


async def estrai(s: Strumenti, ricerca_id: str) -> str:
    """Salva i requisiti. Restituisce "ok", "vago", "lingua" oppure "non_svolto"."""
    ricerca = await s.db.ricerca(ricerca_id)
    assert ricerca is not None
    testo = f"{ricerca['titolo']}\n\n{ricerca['testo']}"
    esito = await s.modelli.chiedi(
        ricerca_id=ricerca_id, agente="requisiti", giro="1",
        dati={"titolo": ricerca["titolo"], "job_description": ricerca["testo"]},
        compito="Ricava i requisiti dalla job description.",
        schema=RispostaRequisiti, controlla=_controlla(testo),
    )
    if isinstance(esito, NonSvolto):
        await s.db.aggiorna_ricerca(ricerca_id, dati={"motivo_stop": esito.motivo})
        return "non_svolto"
    r = esito.valore
    if r.lingua == "altra":
        return "lingua"
    await s.db.aggiorna_ricerca(ricerca_id, lingua=r.lingua)
    if r.vaga:
        await s.db.aggiorna_ricerca(ricerca_id, dati={"cosa_manca": r.cosa_manca})
        return "vago"
    righe = []
    for n, q in enumerate(r.requisiti):
        # Il controllo in codice vale sempre, anche se il modello ha lasciato passare qualcosa.
        rifiuto = motivo_rifiuto(q.testo, r.lingua)
        righe.append(
            Requisito(
                ricerca_id=ricerca_id, id=id_stabile("req", ricerca_id, q.testo), ordine=n,
                testo=q.testo, citazione=q.citazione, tipo=q.tipo,
                verificabile=q.verificabile and not rifiuto, perche_no=q.perche_no,
                termini=[t for t in q.termini if t.strip()] if q.verificabile else [],
                contesto=[t for t in q.contesto if t.strip()] if q.verificabile else [],
                rifiutato=bool(rifiuto), motivo_rifiuto=rifiuto,
            )
        )
    for n, x in enumerate(r.rifiutati, len(righe)):
        if x.testo.strip():
            righe.append(
                Requisito(
                    ricerca_id=ricerca_id, id=id_stabile("req", ricerca_id, x.testo), ordine=n,
                    testo=x.testo, tipo="secondario", verificabile=False, rifiutato=True,
                    motivo_rifiuto=motivo_rifiuto(x.testo, r.lingua) or x.motivo,
                )
            )
    await s.db.salva(righe)
    return "ok"


async def giudica_fonti(s: Strumenti, ricerca_id: str) -> dict[str, Any]:
    """Conta i lavori disponibili per ogni requisito indispensabile verificabile (R5)."""
    tutti = await s.db.leggi(Requisito, ricerca_id)
    da_contare = [
        r for r in sorted(tutti, key=lambda r: r.ordine)
        if r.verificabile and not r.rifiutato
    ]
    chi = Chi(ricerca_id, "requisiti")

    def conta(r: Requisito, fonte: Any) -> Any:
        return lambda: s.openalex.conta(chi, fonte, r.contesto, r.termini)

    esiti = {
        e.id: e
        for e in await esegui([Compito(f"{r.id}|{f}", conta(r, f)) for r in da_contare
                               for f in FONTI])
    }
    numeri = {
        r.id: {f: (e.valore if (e := esiti[f"{r.id}|{f}"]).stato == "ok" else None)
               for f in FONTI}
        for r in da_contare
    }
    indispensabili = [r for r in da_contare if r.tipo == "indispensabile"]
    noti = {r.id: [n for n in numeri[r.id].values() if n is not None] for r in indispensabili}
    bastano = sum(sum(noti[r.id]) >= LAVORI_SUFFICIENTI for r in indispensabili)
    if any(not v for v in noti.values()):
        giudizio = "sconosciuto"
    elif indispensabili and bastano == len(indispensabili):
        giudizio = "adatte"
    elif indispensabili and bastano * 2 >= len(indispensabili):
        giudizio = "in_parte"
    else:
        giudizio = "poco_adatte"
    risultato = {"giudizio": giudizio, "conteggi": numeri, "soglia": LAVORI_SUFFICIENTI}
    await s.db.aggiorna_ricerca(ricerca_id, dati={"fonti": risultato})
    return risultato
