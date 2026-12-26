"""Dai turni salvati alla valutazione di una persona. Solo codice: nessun modello decide."""

from collections import Counter
from dataclasses import dataclass, field

from app.agenti.base import Strumenti, lingua_di, requisiti_attivi
from app.frasi import frase
from app.modelli import (
    Affermazione,
    Fonte,
    Lavoro,
    Obiezione,
    Parere,
    Persona,
    Prova,
    Requisito,
    StatoFonte,
    StatoRequisito,
    Turno,
)
from app.privacy import Esclusi
from app.regole.esiti import EsitoFinale, diretta, esito_finale, stati_persona
from app.regole.ingresso import Valutazione, motivo_di_esclusione


@dataclass
class Esame:
    """Tutto ciò che serve per giudicare e raccontare una persona."""

    persona: Persona
    requisiti: list[Requisito]
    affermazioni: list[Affermazione]
    prove: dict[str, Prova]
    pareri: list[Parere]
    obiezioni: list[Obiezione]
    turni: list[Turno]
    finali: dict[str, EsitoFinale] = field(default_factory=dict)
    stati: dict[str, dict[Fonte, StatoFonte]] = field(default_factory=dict)
    valutazione: Valutazione | None = None

    def turno_non_svolto(self) -> Turno | None:
        """Il primo dei turni necessari che non è stato svolto."""
        svolti = {(t.agente, t.giro): t for t in self.turni}
        for agente in ("competenza", "percorso", "scettico"):
            t = svolti.get((agente, "1"))
            if t is None or t.stato == "non_svolto":
                return t or Turno(
                    ricerca_id=self.persona.ricerca_id, id="", agente=agente, giro="1",  # type: ignore[arg-type]
                    stato="non_svolto", motivo="interrotto", inizio="", fine="",
                )
        return None

    def ultimi_pareri(self) -> dict[str, Parere]:
        ultimi: dict[str, Parere] = {}
        for p in sorted(self.pareri, key=lambda p: p.giro):
            ultimi[p.oggetto] = p
        return ultimi

    def esito_di(self, requisito_id: str) -> Affermazione | None:
        return next(
            (a for a in self.affermazioni
             if a.tipo == "esito" and a.requisito_id == requisito_id),
            None,
        )


async def leggi_esame(s: Strumenti, ricerca_id: str, persona_id: str) -> Esame:
    persona = await s.db.leggi_uno(Persona, ricerca_id, persona_id)
    assert persona is not None
    requisiti = await requisiti_attivi(s, ricerca_id)
    generali = await s.db.leggi(StatoRequisito, ricerca_id)
    esame = Esame(
        persona=persona,
        requisiti=requisiti,
        affermazioni=await s.db.leggi(Affermazione, ricerca_id, persona_id=persona_id),
        prove={p.id: p for p in await s.db.leggi(Prova, ricerca_id, persona_id=persona_id)},
        pareri=await s.db.leggi(Parere, ricerca_id, persona_id=persona_id),
        obiezioni=await s.db.leggi(Obiezione, ricerca_id, persona_id=persona_id),
        turni=await s.db.leggi(Turno, ricerca_id, persona_id=persona_id),
    )
    fonti = {
        x.id: x.fonte
        for x in await s.db.leggi_molti(
            Lavoro, ricerca_id, {p.lavoro_id for p in esame.prove.values()}
        )
    }
    for r in requisiti:
        a = esame.esito_di(r.id)
        con_prove = {
            fonti[p.lavoro_id] for i in (a.prove if a else [])
            if (p := esame.prove.get(i)) and p.lavoro_id in fonti
        }
        esame.stati[r.id] = stati_persona(r.id, con_prove, generali, esaminato=a is not None)
        contro = [o for o in esame.obiezioni if a and o.oggetto == a.id]
        esame.finali[r.id] = esito_finale(a.esito if a else None, esame.stati[r.id], contro)
    esclusi = await Esclusi.carica(s.db)
    aperte = [o for o in esame.obiezioni if o.stato == "aperta"]
    esame.valutazione = Valutazione(
        persona_id=persona_id,
        indispensabili={
            r.id: esame.finali[r.id].esito for r in requisiti if r.tipo == "indispensabile"
        },
        secondari={r.id: esame.finali[r.id].esito for r in requisiti if r.tipo == "secondario"},
        turni_svolti=esame.turno_non_svolto() is None,
        # Se il percorso ha ritirato l'identità, i lavori non sono di una sola persona: il dubbio
        # resta anche quando lo scettico chiude l'obiezione.
        dubbio_identita=any(
            o.stato == "aperta" or (o.risposta is not None and o.risposta.azione == "ritira")
            for o in esame.obiezioni if o.oggetto == "identita"
        ),
        firme_principali=len({
            p.lavoro_id for r in requisiti
            if r.tipo == "indispensabile" and (a := esame.esito_di(r.id))
            for i in a.prove if (p := esame.prove.get(i)) and diretta(p.posizione)
        }),
        dubbi_aperti=len({o.oggetto for o in aperte}),
        esclusa=esclusi.comprende(persona),
    )
    return esame


async def giudica(s: Strumenti, ricerca_id: str, persona_id: str) -> bool:
    """Segna la persona come valida o no, con il motivo."""
    lingua = await lingua_di(s, ricerca_id)
    esame = await leggi_esame(s, ricerca_id, persona_id)
    v = esame.valutazione
    assert v is not None
    codice = motivo_di_esclusione(v)
    p = esame.persona
    p.stato = "non_valida" if codice else "valida"
    if codice == "turno_non_svolto":
        t = esame.turno_non_svolto()
        perche = frase((t.motivo if t else None) or "errore", lingua)
        p.motivo = frase(codice, lingua, perche=perche)
    elif codice == "pochi_dimostrati":
        p.motivo = frase(codice, lingua, n=v.dimostrati, m=len(v.indispensabili))
    elif codice:
        p.motivo = frase(codice, lingua)
    else:
        p.motivo = ""
    await s.db.salva(p)
    conta = Counter(e or "senza_esito" for e in v.indispensabili.values())
    await s.db.evento(
        ricerca_id, "persona", persona=persona_id, valida=not codice, motivo=codice,
        esiti=dict(conta),
    )
    return not codice
