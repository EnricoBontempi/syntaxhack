"""Competenza e percorso rispondono allo scettico, ognuno solo alle proprie obiezioni (R18)."""

import asyncio
from typing import Any

from app.agenti import competenza, percorso
from app.agenti.base import ProvaCitata, Strumenti, risolvi_prova
from app.agenti.competenza import RispostaCompetenzaDopo, _errori_esito, id_esito, salva_esito
from app.agenti.esame import Fascicolo
from app.agenti.percorso import RispostaPercorsoDopo, percorso_di, prova_storia
from app.agenti.scettico import IDENTITA, _oggetto
from app.llm.client import NonSvolto
from app.modelli import Obiezione, Prova, Risposta, Turno
from app.regole.vietati import temi_vietati


async def rispondi(s: Strumenti, f: Fascicolo, scambio: int, nuove: list[Prova]) -> None:
    aperte = sorted(
        (
            o for o in await s.db.leggi(Obiezione, f.persona.ricerca_id, persona_id=f.persona.id)
            if o.stato == "aperta" and o.scambio == scambio and o.risposta is None
        ),
        key=lambda o: o.id,
    )
    # Dopo un'interruzione: ciò che ha già una risposta non si chiede e non si paga di nuovo.
    if any(
        t.agente == "competenza" and t.giro == f"dopo-{scambio}" and t.stato == "svolto"
        for t in await s.db.leggi(Turno, f.persona.ricerca_id, persona_id=f.persona.id)
    ) and not any(o.verso == "competenza" for o in aperte):
        nuove = []
    await asyncio.gather(
        _competenza(s, f, scambio, [o for o in aperte if o.verso == "competenza"], nuove),
        _percorso(s, f, scambio, [o for o in aperte if o.verso == "percorso"]),
    )


async def _competenza(
    s: Strumenti, f: Fascicolo, scambio: int, obiezioni: list[Obiezione], nuove: list[Prova]
) -> None:
    if not obiezioni and not nuove:
        return
    esiti = await competenza.esiti_di(s, f)
    sigle = {f"O{n}": o for n, o in enumerate(obiezioni, 1)}
    di_quale = {k: _oggetto(f, o) for k, o in sigle.items()}
    testi_nuovi: dict[str, str] = {}
    for p in nuove:
        sigla = f.sigle_l.da_id[p.lavoro_id]
        testi_nuovi[sigla] = testi_nuovi.get(sigla, "") + "\n" + p.estratto

    def controlla(r: RispostaCompetenzaDopo) -> list[str]:
        errori = []
        if sorted(x.obiezione for x in r.risposte) != sorted(sigle):
            errori.append("una risposta per ogni obiezione: " + (", ".join(sigle) or "nessuna"))
        for x in r.risposte:
            errori += _errori_esito(x, x.obiezione, f.per_sigla, testi_nuovi)
            attuale = esiti[f.sigle_r.a_id[di_quale[x.obiezione]]].esito if (
                x.obiezione in di_quale
            ) else None
            if x.azione == "difende" and x.esito != attuale:
                errori.append(f"{x.obiezione}: chi difende mantiene l'esito {attuale}")
        for x in r.revisioni:
            if x.requisito not in f.sigle_r.a_id:
                errori.append(f"requisito inesistente: {x.requisito}")
            else:
                errori += _errori_esito(x, x.requisito, f.per_sigla, testi_nuovi)
        return errori

    esito = await s.modelli.chiedi(
        ricerca_id=f.persona.ricerca_id, persona_id=f.persona.id, agente="competenza",
        giro=f"dopo-{scambio}",
        dati={"lavori": f.dati_lavori(), "estratti_gia_trovati": f.dati_estratti()},
        compito=f.con_sigle({
            "lingua": f.nome_lingua, "requisiti": f.dati_requisiti(),
            "esiti_attuali": [
                {"requisito": f.sigle_r.da_id[r], "esito": a.esito, "motivo": a.testo}
                for r, a in sorted(esiti.items()) if r in f.sigle_r.da_id
            ],
            "obiezioni": [
                {"id": k, "requisito": di_quale[k], "motivo": o.motivo,
                 "esito_proposto": o.esito_proposto}
                for k, o in sigle.items()
            ],
            "prove_nuove": [
                {"requisito": f.sigle_r.da_id.get(p.requisito_id or "", "?"),
                 "lavoro": f.sigle_l.da_id[p.lavoro_id], "estratto": p.estratto,
                 "firma": p.posizione}
                for p in nuove
            ],
            "nota": "Rispondi a ogni obiezione. In `revisioni` metti solo gli esiti che una "
            "prova nuova cambia, senza ripetere quelli delle obiezioni.",
        }),
        schema=RispostaCompetenzaDopo, controlla=controlla,
    )
    if isinstance(esito, NonSvolto):
        return  # le obiezioni restano aperte: vale l'esito più prudente
    contestati = set(di_quale.values())
    for x in esito.valore.revisioni:
        if x.requisito in contestati:
            continue
        await _aggiorna(s, f, x.requisito, x.esito, x.motivo, x.prove, nuove)
    for x in esito.valore.risposte:
        o = sigle[x.obiezione]
        requisito = di_quale[x.obiezione]
        prove_ids: list[str] = []
        if x.azione == "difende":
            citate = await _salva_citate(s, f, requisito, x.prove, nuove)
            prove_ids = [p.id for p in citate]
        else:
            finale = x.esito if x.azione == "corregge" else "non_trovato"
            a = await _aggiorna(
                s, f, requisito, finale, x.testo, x.prove, nuove,
                stato="corretta" if x.azione == "corregge" else "ritirata",
            )
            prove_ids = a.prove
        await s.db.salva(o.model_copy(
            update={"risposta": Risposta(azione=x.azione, testo=f.salvabile(x.testo),
                                         prove=prove_ids)}
        ))


async def _aggiorna(
    s: Strumenti, f: Fascicolo, sigla: str, esito: Any, motivo: str, citate: list[ProvaCitata],
    nuove: list[Prova], stato: Any = "corretta",
) -> Any:
    return await salva_esito(
        s, f, f.sigle_r.a_id[sigla], esito, motivo, citate, prove_nuove=nuove, stato=stato
    )


async def _salva_citate(
    s: Strumenti, f: Fascicolo, sigla: str, citate: list[ProvaCitata], nuove: list[Prova]
) -> list[Prova]:
    prove = [
        risolvi_prova(f.persona, f.per_sigla[c.lavoro], c.estratto, f.sigle_r.a_id[sigla], nuove)
        for c in citate
    ]
    await s.db.salva(prove)
    # La difesa rafforza l'affermazione: le prove citate si aggiungono alle sue.
    a = (await competenza.esiti_di(s, f))[f.sigle_r.a_id[sigla]]
    assert a.id == id_esito(f.persona.id, f.sigle_r.a_id[sigla])
    a.prove = list(dict.fromkeys([*a.prove, *(p.id for p in prove)]))[:4]
    await s.db.salva(a)
    return prove


async def _percorso(
    s: Strumenti, f: Fascicolo, scambio: int, obiezioni: list[Obiezione]
) -> None:
    if not obiezioni:
        return
    attuale = await percorso_di(s, f)
    sigle = {f"O{n}": o for n, o in enumerate(obiezioni, 1)}
    di_quale = {k: _oggetto(f, o) for k, o in sigle.items()}
    storia = f.dati_storia()
    noti = {x["id"] for x in storia}

    def controlla(r: RispostaPercorsoDopo) -> list[str]:
        errori = []
        if sorted(x.obiezione for x in r.risposte) != sorted(sigle):
            errori.append("una risposta per ogni obiezione: " + ", ".join(sigle))
        for x in r.risposte:
            if not x.testo.strip() or not x.lavori or set(x.lavori) - noti:
                errori.append(f"{x.obiezione}: servono un testo e almeno un lavoro ricevuto")
            quale = di_quale.get(x.obiezione)
            if x.azione == "corregge" and quale != IDENTITA and not x.nuovo_testo.strip():
                errori.append(f"{x.obiezione}: manca nuovo_testo")
            if x.azione == "corregge" and quale == "fase" and x.nuova_fase is None:
                errori.append(f"{x.obiezione}: manca nuova_fase")
            if temi := temi_vietati(x.testo + " " + x.nuovo_testo):
                errori.append(f"{x.obiezione}: tema vietato ({', '.join(temi)})")
        return errori

    esito = await s.modelli.chiedi(
        ricerca_id=f.persona.ricerca_id, persona_id=f.persona.id, agente="percorso",
        giro=f"dopo-{scambio}", dati={"storia": storia},
        compito=f.con_sigle({
            "lingua": f.nome_lingua,
            "attuale": {k: {"testo": a.testo, "valore": a.valore}
                        for k, a in sorted(attuale.items())},
            "obiezioni": [{"id": k, "oggetto": di_quale[k], "motivo": o.motivo}
                          for k, o in sigle.items()],
        }),
        schema=RispostaPercorsoDopo, controlla=controlla,
    )
    if isinstance(esito, NonSvolto):
        return
    for x in esito.valore.risposte:
        o, quale = sigle[x.obiezione], di_quale[x.obiezione]
        detto = x.nuovo_testo or x.testo
        prove = [prova_storia(f, f.per_sigla[k], detto) for k in dict.fromkeys(x.lavori)][:3]
        await s.db.salva(prove)
        if quale in ("ruolo", "fase") and x.azione != "difende":
            a = attuale[quale]
            corretta = x.azione == "corregge"
            await percorso._salva(
                s, f, quale, x.nuovo_testo if corretta else x.testo, x.lavori,  # type: ignore[arg-type]
                valore=(x.nuova_fase or "non_chiara") if quale == "fase" else "",
                stato="corretta" if corretta else "ritirata", versione=a.versione + 1,
            )
        await s.db.salva(o.model_copy(
            update={"risposta": Risposta(azione=x.azione, testo=f.salvabile(x.testo),
                                         prove=[p.id for p in prove])}
        ))
