"""Prove nuove: solo lo scettico può chiederle, solo l'agente di quella fonte le cerca."""

from app.agenti.base import Strumenti, crea_prova, testo_lavoro
from app.agenti.esame import Fascicolo
from app.agenti.estrazione import leggi_riassunti
from app.fonti.http import Chi
from app.fonti.strumenti import Compito, esegui
from app.fonti.testo_completo import Testo, apri, disponibile, paragrafi_utili
from app.modelli import Lavoro, Prova, Requisito, Richiesta, StatoRequisito
from app.osserva import passaggio
from app.regole.esiti import diretta, posizione
from app.testi import termini_presenti

RIASSUNTI, TESTI, ESTRATTI = 8, 2, 3


async def cerca(s: Strumenti, f: Fascicolo, scambio: int) -> list[Prova]:
    richieste = [
        q for q in await s.db.leggi(Richiesta, f.persona.ricerca_id, persona_id=f.persona.id)
        if q.scambio == scambio
    ]
    nuove: list[Prova] = []
    for q in richieste:
        if q.stato != "non_cercato" or q.motivo:  # già conclusa prima di un'interruzione
            nuove += await s.db.leggi_molti(Prova, f.persona.ricerca_id, q.prove)
        else:
            agente = "fonte_paper" if q.fonte == "paper" else "fonte_tesi"
            async with passaggio(
                s.db, f.persona.ricerca_id, agente, f"prove-{q.id}", f.persona.id
            ):
                nuove += await _una(s, f, q)
    return nuove


async def _una(s: Strumenti, f: Fascicolo, q: Richiesta) -> list[Prova]:
    requisito = next(r for r in f.requisiti if r.id == q.requisito_id)
    # Lo scettico precisa cosa serve: l'agente legge quella domanda, non il requisito generico.
    cosa = f.con_sigle(q.cosa).replace("?", "")
    domanda = requisito.model_copy(update={"testo": f"{requisito.testo} ({cosa})"})
    suoi = [x for x in f.in_ordine() if x.fonte == q.fonte]

    def peso(x: Lavoro) -> tuple[int, bool, str]:
        return (
            len(termini_presenti(q.termini, testo_lavoro(x))),
            diretta(posizione(x, f.firma(x))), x.data,
        )

    in_ordine = sorted(suoi, key=peso, reverse=True)
    prove, errore, cercato = await _nei_riassunti(
        s, f, q, domanda, [x for x in in_ordine if peso(x)[0]][:RIASSUNTI]
    )
    if not prove and errore != "non_cercato":
        apribili = [
            x for x in in_ordine if disponibile(x, bool(s.fonti.chiave_openalex))
        ][:TESTI]
        dal_testo, errore_testo, letto = await _nei_testi(s, f, q, domanda, apribili)
        prove, errore, cercato = dal_testo, errore or errore_testo, cercato or letto
    if prove:
        q.stato, q.motivo = "trovato", ""
    elif errore:
        q.stato = "non_cercato" if errore == "non_cercato" else "errore"
        q.motivo = errore
    elif cercato:
        q.stato, q.motivo = "non_trovato", ""
    else:
        # Nessun altro lavoro da leggere: vale solo se quella fonte aveva risposto (R8).
        generale = next(
            (x for x in await s.db.leggi(StatoRequisito, f.persona.ricerca_id)
             if x.fonte == q.fonte and x.requisito_id == q.requisito_id), None,
        )
        if generale and generale.stato in ("errore", "non_cercato"):
            q.stato, q.motivo = generale.stato, generale.motivo or generale.stato
        else:
            q.stato, q.motivo = "non_trovato", "nessun_altro_lavoro"
    q.prove = [p.id for p in prove]
    await s.db.salva(prove, q)
    await s.db.evento(
        f.persona.ricerca_id, "richiesta", persona=f.persona.id, fonte=q.fonte,
        requisito=q.requisito_id, stato=q.stato,
    )
    return prove


async def _nei_riassunti(
    s: Strumenti, f: Fascicolo, q: Richiesta, domanda: Requisito, lavori: list[Lavoro]
) -> tuple[list[Prova], str, bool]:
    if not lavori:
        return [], "", False
    letti = await leggi_riassunti(
        s, f.persona.ricerca_id, q.fonte, lavori, [domanda], giro=f"lettura-{q.id}", fase="dopo",
        persona_id=f.persona.id,
    )
    if letti.motivo and not letti.letti:
        return [], _codice(letti.motivo), False
    prove = [crea_prova(f.persona, f.lavori[i], e, q.requisito_id) for i, _, e in letti.estratti]
    note = {(p.lavoro_id, p.estratto, p.requisito_id) for p in f.prove}
    nuove = [p for p in prove if (p.lavoro_id, p.estratto, p.requisito_id) not in note]
    return nuove[:ESTRATTI], "", True


async def _nei_testi(
    s: Strumenti, f: Fascicolo, q: Richiesta, domanda: Requisito, lavori: list[Lavoro]
) -> tuple[list[Prova], str, bool]:
    chi = Chi(f.persona.ricerca_id, "fonte_paper" if q.fonte == "paper" else "fonte_tesi",
              "dopo", f.persona.id)
    esiti = await esegui(
        [Compito(x.id, lambda x=x: apri(s.fonti, chi, x, s.config.prezzi)) for x in lavori]
    )
    if esiti and all(e.stato != "ok" for e in esiti):
        return [], esiti[0].stato if esiti[0].stato == "non_cercato" else "errore", False
    testi: dict[str, Testo] = {e.id: e.valore for e in esiti if e.stato == "ok"}
    utili = {
        i: utile for i, t in testi.items()
        if (utile := paragrafi_utili(t, [*q.termini, *domanda.termini]))
    }
    if not utili:
        return [], "", bool(testi)
    letti = await leggi_riassunti(
        s, f.persona.ricerca_id, q.fonte, [f.lavori[i] for i in utili], [domanda],
        giro=f"lettura-testo-{q.id}", fase="dopo", persona_id=f.persona.id, testi=utili,
    )
    if letti.motivo and not letti.letti:
        return [], _codice(letti.motivo), False
    prove = [
        crea_prova(
            f.persona, f.lavori[i], e, q.requisito_id, "testo_completo", testi[i].url,
            testi[i].letta,
        )
        for i, _, e in letti.estratti
    ]
    return prove[:ESTRATTI], "", True


def _codice(motivo: str) -> str:
    return "non_cercato" if motivo.startswith("tetto") or motivo == "fermata" else "errore"
