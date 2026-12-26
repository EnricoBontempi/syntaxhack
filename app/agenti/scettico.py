"""Scettico: un parere su ogni requisito indispensabile e sull'identità, sempre (R17)."""

from typing import Any, Literal

from pydantic import Field

from app.agenti.base import Strumenti, oggi
from app.agenti.competenza import esiti_di
from app.agenti.esame import Fascicolo
from app.agenti.percorso import percorso_di
from app.agenti.unione import unioni_di
from app.ids import id_stabile
from app.llm.client import NonSvolto
from app.modelli import (
    Fonte,
    Obiezione,
    Parere,
    Prova,
    Richiesta,
    Rigido,
    ValoreEsito,
)
from app.regole.esiti import ORDINE
from app.regole.vietati import temi_vietati

MASSIMO_PER_SCAMBIO = 3
IDENTITA = "identita"


class ParereLetto(Rigido):
    oggetto: str
    valore: Literal["confermo", "contesto", "non_posso_stabilirlo"]
    motivo: str


class ObiezioneLetta(Rigido):
    oggetto: str
    motivo: str
    esito_proposto: ValoreEsito | None


class RichiestaLetta(Rigido):
    fonte: Fonte
    requisito: str
    cosa: str
    termini: list[str]


class Chiusura(Rigido):
    obiezione: str
    risolta: bool
    motivo: str


class RispostaScettico(Rigido):
    pareri: list[ParereLetto]
    obiezioni: list[ObiezioneLetta] = Field(default_factory=list)
    richieste: list[RichiestaLetta] = Field(default_factory=list)
    chiusure: list[Chiusura] = Field(default_factory=list)


async def _dati_esiti(s: Strumenti, f: Fascicolo) -> list[dict[str, Any]]:
    prove = {
        p.id: p for p in await s.db.leggi(Prova, f.persona.ricerca_id, persona_id=f.persona.id)
    }
    return [
        {
            "requisito": f.sigle_r.da_id[r], "esito": a.esito,
            # Solo il nostro testo: "{{" compare anche nelle formule dei riassunti.
            "motivo": f.con_sigle(a.testo),
            "prove": [
                {
                    "lavoro": f.sigle_l.da_id.get(prove[i].lavoro_id, "?"),
                    "estratto": prove[i].estratto, "firma": prove[i].posizione,
                    "da": prove[i].campo,
                }
                for i in a.prove if i in prove
            ],
        }
        for r, a in sorted((await esiti_di(s, f)).items(), key=lambda x: x[0])
        if r in f.sigle_r.da_id
    ]


async def _dati_identita(s: Strumenti, f: Fascicolo) -> dict[str, Any]:
    return {
        "unioni": [
            {
                "esito": u.esito, "indizi": [i.tipo for i in u.indizi],
                "tra": [u.profilo_a.split(":")[0], u.profilo_b.split(":")[0]],
            }
            for u in await unioni_di(s, f.persona) if u.esito != "separati"
        ],
        "profili_con_nome_simile_non_uniti": sum(
            u.esito == "separati" for u in await unioni_di(s, f.persona)
        ),
        "lavori_scollegati_gia_tolti": len(f.persona.lavori_dubbi),
        "storia": f.dati_storia(),
    }


async def esamina(s: Strumenti, f: Fascicolo, giro: int) -> int | None:
    """Giro 1: primo esame. Giri 2 e 3: dopo gli scambi. Restituisce quante voci restano da
    trattare, oppure None se il turno non è svolto."""
    rid, pid = f.persona.ricerca_id, f.persona.id
    esiti = await esiti_di(s, f)
    percorso = await percorso_di(s, f)
    tutte = await s.db.leggi(Obiezione, rid, persona_id=pid)
    aperte = sorted((o for o in tutte if o.stato == "aperta" and o.scambio == giro - 1),
                    key=lambda o: o.id)
    sigle_o = {f"O{n}": o for n, o in enumerate(aperte, 1)}
    fatte = [
        q for q in await s.db.leggi(Richiesta, rid, persona_id=pid) if q.scambio == giro - 1
    ]
    ultimo = giro == 3
    oggetti = {f.sigle_r.da_id[r.id] for r in f.indispensabili} | {IDENTITA}
    ammessi = set(f.sigle_r.a_id) | {IDENTITA, "ruolo", "fase"}

    def controlla(r: RispostaScettico) -> list[str]:
        errori = []
        if sorted(p.oggetto for p in r.pareri) != sorted(oggetti):
            errori.append("serve un parere, uno solo, su: " + ", ".join(sorted(oggetti)))
        if any(not p.motivo.strip() for p in r.pareri):
            errori.append("ogni parere ha un motivo")
        contestati = {p.oggetto for p in r.pareri if p.valore == "contesto"}
        obiettati = {o.oggetto for o in r.obiezioni}
        ancora = {_oggetto(f, o) for k, o in sigle_o.items()
                  if any(c.obiezione == k and not c.risolta for c in r.chiusure)}
        if ultimo and (r.obiezioni or r.richieste):
            errori.append("è l'ultimo scambio: niente nuove obiezioni o richieste")
        if len(r.obiezioni) > MASSIMO_PER_SCAMBIO or len(r.richieste) > MASSIMO_PER_SCAMBIO:
            errori.append(f"massimo {MASSIMO_PER_SCAMBIO} obiezioni e richieste")
        if not ultimo and (mancano := contestati - obiettati - ancora):
            errori.append("manca l'obiezione per: " + ", ".join(sorted(mancano)))
        if ultimo and (mancano := contestati - ancora):
            errori.append(
                "contesti senza un'obiezione aperta: " + ", ".join(sorted(mancano))
                + ". Usa \"non_posso_stabilirlo\" o \"confermo\""
            )
        for o in r.obiezioni:
            if o.oggetto not in ammessi or not o.motivo.strip():
                errori.append(f"obiezione su un oggetto inesistente: {o.oggetto}")
            elif o.oggetto in f.sigle_r.a_id:
                attuale = esiti[f.sigle_r.a_id[o.oggetto]].esito or "non_trovato"
                if o.esito_proposto is None:
                    errori.append(f"{o.oggetto}: manca esito_proposto")
                elif ORDINE[o.esito_proposto] >= ORDINE[attuale]:
                    errori.append(
                        f"{o.oggetto}: esito_proposto deve essere più basso di {attuale}; "
                        "se vuoi alzarlo, chiedi una prova"
                    )
        for q in r.richieste:
            if q.requisito not in f.sigle_r.a_id:
                errori.append(f"richiesta su un requisito inesistente: {q.requisito}")
            if not [t for t in q.termini if t.strip()] or not q.cosa.strip():
                errori.append(f"richiesta su {q.requisito}: servono cosa e termini")
        if sorted(c.obiezione for c in r.chiusure) != sorted(sigle_o):
            errori.append("chiusure: una per ogni obiezione ricevuta: "
                          + (", ".join(sigle_o) or "nessuna"))
        testi = [x.motivo for x in (*r.pareri, *r.obiezioni, *r.chiusure)]
        if temi := temi_vietati(" ".join(testi)):
            errori.append(f"un motivo tocca un tema vietato ({', '.join(temi)})")
        return errori

    def risposta_a(o: Obiezione) -> dict[str, Any]:
        return {
            "id": next(k for k, x in sigle_o.items() if x.id == o.id),
            "oggetto": _oggetto(f, o), "motivo": o.motivo,
            "risposta": o.risposta.model_dump(exclude={"prove"}) if o.risposta
            else "nessuna risposta",
        }

    esito = await s.modelli.chiedi(
        ricerca_id=rid, persona_id=pid, agente="scettico", giro=str(giro),
        dati={
            "lavori": f.dati_lavori(), "identita": await _dati_identita(s, f),
            "esiti_attuali": await _dati_esiti(s, f),
        },
        compito=f.con_sigle({
            "lingua": f.nome_lingua, "oggi": oggi().isoformat(), "scambio": giro,
            "ultimo_scambio": ultimo, "requisiti": f.dati_requisiti(),
            "pareri_richiesti_su": sorted(oggetti),
            "percorso_attuale": {k: {"testo": a.testo, "valore": a.valore}
                                 for k, a in sorted(percorso.items())},
            "obiezioni_da_chiudere": [risposta_a(o) for o in aperte],
            "esito_delle_richieste": [
                {"requisito": f.sigle_r.da_id.get(q.requisito_id, "?"), "fonte": q.fonte,
                 "cosa": q.cosa, "stato": q.stato}
                for q in fatte
            ],
        }),
        schema=RispostaScettico, controlla=controlla,
    )
    if isinstance(esito, NonSvolto):
        return None
    r = esito.valore
    await s.db.salva(
        Parere(
            ricerca_id=rid, id=id_stabile("par", pid, giro, p.oggetto), persona_id=pid, giro=giro,
            oggetto=f.sigle_r.a_id.get(p.oggetto, p.oggetto), valore=p.valore,
            motivo=f.salvabile(p.motivo),
        )
        for p in r.pareri
    )
    for c in r.chiusure:
        o = sigle_o[c.obiezione]
        await s.db.salva(o.model_copy(
            update={"stato": "risolta" if c.risolta else "aperta",
                    "chiusura": f.salvabile(c.motivo)}
        ))
    # Un'obiezione ripetuta è una sola: chiusa l'ultima, si chiudono anche le precedenti.
    chiuse = {sigle_o[c.obiezione].oggetto: f.salvabile(c.motivo) for c in r.chiusure if c.risolta}
    await s.db.salva([
        o.model_copy(update={"stato": "risolta", "chiusura": chiuse[o.oggetto]})
        for o in tutte
        if o.stato == "aperta" and o.scambio < giro - 1 and o.oggetto in chiuse
    ])
    if ultimo:
        return 0
    scambio: Any = giro
    nuove: list[Obiezione] = []
    for x in r.obiezioni:
        requisito = f.sigle_r.a_id.get(x.oggetto)
        if requisito:
            oggetto = esiti[requisito].id
        else:
            oggetto = IDENTITA if x.oggetto == IDENTITA else percorso[x.oggetto].id
        nuove.append(Obiezione(
            ricerca_id=rid, id=id_stabile("obi", pid, scambio, x.oggetto), persona_id=pid,
            scambio=scambio, verso="competenza" if requisito else "percorso", oggetto=oggetto,
            motivo=f.salvabile(x.motivo),
            esito_proposto=x.esito_proposto if requisito else None,
        ))
    richieste = [
        Richiesta(
            ricerca_id=rid, id=id_stabile("ric", pid, scambio, q.fonte, q.requisito, q.cosa),
            persona_id=pid, scambio=scambio, fonte=q.fonte,
            requisito_id=f.sigle_r.a_id[q.requisito], cosa=f.salvabile(q.cosa),
            termini=[t for t in q.termini if t.strip()][:6],
        )
        for q in r.richieste
    ]
    await s.db.salva(nuove, richieste)
    return len(nuove) + len(richieste)


def _oggetto(f: Fascicolo, o: Obiezione) -> str:
    """Dall'affermazione salvata alla sigla usata nei prompt."""
    from app.agenti.competenza import id_esito
    from app.agenti.percorso import id_percorso

    if o.oggetto == IDENTITA:
        return IDENTITA
    for sigla, requisito in f.sigle_r.a_id.items():
        if id_esito(f.persona.id, requisito) == o.oggetto:
            return sigla
    return next(t for t in ("ruolo", "fase") if id_percorso(f.persona.id, t) == o.oggetto)


async def obiezioni_aperte(s: Strumenti, f: Fascicolo) -> list[Obiezione]:
    tutte = await s.db.leggi(Obiezione, f.persona.ricerca_id, persona_id=f.persona.id)
    return [o for o in tutte if o.stato == "aperta"]


