"""Redazione: "perché lei" e lavoro da citare. Non aggiunge fatti e non cambia esiti."""

import asyncio
from typing import Any

from app.agenti.base import NOME_LINGUA, Strumenti, posizione_di, requisiti_attivi, testo_coperto
from app.agenti.giudizio import Esame, leggi_esame
from app.agenti.percorso import id_percorso
from app.frasi import frase
from app.llm.client import NonSvolto
from app.modelli import Affermazione, Lavoro, Prova, Rigido
from app.regole.esiti import ORDINE, diretta
from app.regole.vietati import temi_vietati
from app.testi import copri_nome, nessun_nome


class Frase(Rigido):
    testo: str
    prova: str


class DaCitare(Rigido):
    prova: str
    motivo: str


class RispostaRedazione(Rigido):
    perche_lei: list[Frase]
    da_citare: DaCitare


async def scrivi(s: Strumenti, ricerca_id: str, persone: list[str], lingua: str) -> None:
    ricerca = await s.db.ricerca(ricerca_id)
    titolo = ricerca["titolo"] if ricerca else ""
    await asyncio.gather(*(_una(s, ricerca_id, p, lingua, titolo) for p in persone))


def _utili(esame: Esame) -> list[Prova]:
    """Prove degli esiti dimostrati, poi dei parziali; prima gli indispensabili."""
    trovate: list[tuple[tuple[Any, ...], Prova]] = []
    for r in esame.requisiti:
        a, finale = esame.esito_di(r.id), esame.finali[r.id].esito
        if a is None or finale in (None, "non_trovato"):
            continue
        for i in a.prove:
            if p := esame.prove.get(i):
                trovate.append((
                    (-ORDINE[finale or "non_trovato"], r.tipo != "indispensabile", r.ordine,
                     not diretta(p.posizione), p.id), p,
                ))
    unici: dict[str, Prova] = {}
    for _, p in sorted(trovate, key=lambda x: x[0]):
        unici.setdefault(p.id, p)
    return list(unici.values())[:10]


async def _una(
    s: Strumenti, ricerca_id: str, persona_id: str, lingua: str, titolo: str
) -> None:
    esame = await leggi_esame(s, ricerca_id, persona_id)
    persona = esame.persona
    prove = _utili(esame)
    if not prove:
        return
    sigle = {f"P{n}": p for n, p in enumerate(prove, 1)}
    lavori = {
        x.id: x
        for x in await s.db.leggi_molti(Lavoro, ricerca_id, [p.lavoro_id for p in prove])
    }
    requisiti = {r.id: r for r in await requisiti_attivi(s, ricerca_id)}
    citabili = {
        k for k, p in sigle.items() if diretta(posizione_di(persona, lavori[p.lavoro_id]))
    } or set(sigle)

    def controlla(r: RispostaRedazione) -> list[str]:
        errori = []
        if len(r.perche_lei) != 2:
            errori.append("perche_lei: servono esattamente due frasi")
        for x in r.perche_lei:
            if x.prova not in sigle:
                errori.append(f"perche_lei: prova inesistente {x.prova}")
            if not 3 <= len(x.testo.split()) <= 45:
                errori.append("perche_lei: ogni frase ha al massimo 30 parole")
        if r.da_citare.prova not in citabili:
            errori.append("da_citare: scegli tra " + ", ".join(sorted(citabili)))
        testi = " ".join([*(x.testo for x in r.perche_lei), r.da_citare.motivo])
        if not r.da_citare.motivo.strip():
            errori.append("da_citare: manca il motivo")
        if temi := temi_vietati(testi):
            errori.append(f"tema vietato: {', '.join(temi)}")
        if not nessun_nome(testi, persona.nome):
            errori.append("non usare nomi di persona")
        return errori

    esito = await s.modelli.chiedi(
        ricerca_id=ricerca_id, persona_id=persona_id, agente="redazione", giro="1",
        dati={
            "prove": [
                {
                    "id": k, "requisito": requisiti[p.requisito_id].testo
                    if p.requisito_id in requisiti else "",
                    "esito": esame.finali[p.requisito_id].esito
                    if p.requisito_id in esame.finali else None,
                    "estratto": copri_nome(p.estratto, persona.nome),
                    "titolo": testo_coperto(lavori[p.lavoro_id], lavori[p.lavoro_id].titolo),
                    "tipo": lavori[p.lavoro_id].fonte, "data": p.data_fonte,
                    "firma": p.posizione,
                }
                for k, p in sigle.items()
            ]
        },
        compito={"lingua": NOME_LINGUA[lingua], "ruolo": titolo,
                 "da_citare_tra": sorted(citabili)},
        schema=RispostaRedazione, controlla=controlla,
    )
    if isinstance(esito, NonSvolto):
        frasi, da_citare = _riserva(esame, sigle, citabili, lingua)
    else:
        frasi, da_citare = esito.valore.perche_lei, esito.valore.da_citare
    comune = {"ricerca_id": ricerca_id, "persona_id": persona_id, "agente": "redazione"}
    await s.db.salva(
        [
            Affermazione(
                **comune, id=id_percorso(persona_id, "perche_lei", n), tipo="perche_lei",
                valore=str(n), testo=x.testo.strip(), prove=[sigle[x.prova].id],
            )
            for n, x in enumerate(frasi)
        ],
        Affermazione(
            **comune, id=id_percorso(persona_id, "da_citare"), tipo="da_citare",
            valore=sigle[da_citare.prova].lavoro_id, testo=da_citare.motivo.strip(),
            prove=[sigle[da_citare.prova].id],
        ),
    )


def _riserva(
    esame: Esame, sigle: dict[str, Prova], citabili: set[str], lingua: str
) -> tuple[list[Frase], DaCitare]:
    """Se il modello non risponde, frasi composte dai dati: solo fatti già provati."""
    testi = {r.id: r.testo for r in esame.requisiti}
    frasi, visti = [], set()
    for k, p in sigle.items():
        if p.requisito_id in visti or p.requisito_id not in testi:
            continue
        if esame.finali[p.requisito_id].esito == "dimostrato":
            visti.add(p.requisito_id)
            testo = frase("perche_lei_riserva", lingua, requisito=testi[p.requisito_id])
            frasi.append(Frase(testo=testo, prova=k))
    coperti: dict[str, set[str | None]] = {}
    for p in sigle.values():
        coperti.setdefault(p.lavoro_id, set()).add(p.requisito_id)
    scelta = max(
        citabili,
        key=lambda k: (len(coperti[sigle[k].lavoro_id]), sigle[k].data_fonte, k),
    )
    return frasi[:2], DaCitare(prova=scelta, motivo=frase("da_citare_riserva", lingua))
