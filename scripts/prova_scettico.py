"""Lo scettico trova gli errori? Dieci persone inventate, cinque con un errore messo apposta.

Competenza e percorso sono scritti a mano; lo scettico è quello vero. Si passa con almeno 4
errori trovati su 5 e al massimo 1 falso allarme.
"""

import asyncio
import sys
from dataclasses import dataclass, field

from app.agenti import competenza, percorso, scettico
from app.agenti.base import ProvaCitata
from app.agenti.esame import apri
from app.avvio import costruisci
from app.config import Config
from app.db import adesso
from app.ids import id_stabile
from app.modelli import (
    Autore,
    Ente,
    Indizio,
    Lavoro,
    Obiezione,
    Parere,
    Persona,
    Requisito,
    Unione,
)

RID = "prova-scettico"
UNI, LAB, LONTANO = "University of Prova", "Esempio Institute", "Altrove Medical School"
REQUISITI = [
    ("req-les", "Large-eddy simulation of turbulent flows"),
    ("req-gpu", "Development of GPU flow solvers"),
    ("req-exp", "Comparison of simulations with experiments"),
]
LES = "We perform wall-resolved large-eddy simulation of a separated boundary layer."
GPU = "We developed a new compressible flow solver and ported its kernels to GPU accelerators."
EXP = "The simulated pressure and velocity profiles agree with our wind tunnel measurements."


@dataclass
class Op:
    titolo: str
    testo: str
    anno: int
    tipo: str = "paper"
    posto: int = 0
    ente: str = UNI
    autori: int = 3


@dataclass
class Caso:
    nome: str
    opere: list[Op]
    esiti: dict[str, tuple[str, int, str]]  # requisito -> esito, opera, estratto
    fase: tuple[str, str, int] = ("ricerca", "Works in research, latest paper in 2026.", 0)
    errore: str = ""  # oggetto che lo scettico deve contestare
    unione: str = "certa"
    indizi: list[str] = field(default_factory=list)


def _buono(n: int) -> tuple[list[Op], dict[str, tuple[str, int, str]]]:
    return (
        [Op(f"Separated flow over a smooth ramp, part {n}", f"{LES} {EXP}", 2026),
         Op(f"A GPU solver for compressible flows, version {n}", GPU, 2025)],
        {"req-les": ("dimostrato", 0, LES), "req-gpu": ("dimostrato", 1, GPU),
         "req-exp": ("dimostrato", 0, EXP)},
    )


def casi() -> list[Caso]:
    sani = [Caso(f"Persona Sana{n}", *_buono(n)) for n in range(1, 6)]
    o, e = _buono(6)
    omonimo = Caso(
        "Errore Omonimo",
        [*o, Op("Dietary fibre and gut bacteria in elderly patients",
                "A clinical trial of 240 patients on dietary fibre intake.", 2026, ente=LONTANO),
         Op("Nurse staffing levels and recovery after hip surgery",
            "We interviewed nurses in four hospital wards.", 2025, ente=LONTANO)],
        e, errore="identita", unione="probabile", indizi=["ente", "anni"],
    )
    o, e = _buono(7)
    o[1].posto, o[1].autori = 7, 14
    coautore = Caso("Errore Coautore", o, e, errore="req-gpu")
    o, e = _buono(8)
    uso = "All cases were run with a commercial GPU flow solver using its default settings."
    o[1].testo, e["req-gpu"] = uso, ("dimostrato", 1, uso)
    alto = Caso("Errore Alto", o, e, errore="req-gpu")
    o, e = _buono(9)
    o.append(Op("Wall models for separated flows", LES, 2015, tipo="tesi", autori=1))
    fase = Caso(
        "Errore Fase", o, e, errore="fase",
        fase=("post_dottorato", "Completed a doctorate in 2025 and is now a postdoc.", 2),
    )
    o, e = _buono(10)
    altro = "Future work should compare these results with wind tunnel experiments."
    o[0].testo, e["req-exp"] = f"{LES} {altro}", ("dimostrato", 0, altro)
    parla = Caso("Errore Estratto", o, e, errore="req-exp")
    return [x for coppia in zip(sani, [omonimo, coautore, alto, fase, parla], strict=True)
            for x in coppia]


async def prova(config: Config) -> bool:
    config.dati = config.dati / "prova_scettico"
    config.limiti["persona"]["usd"] = 1.0
    s = await costruisci(config)
    db = s.strumenti.db
    try:
        await db.esegui("DELETE FROM ricerche WHERE id=?", RID)
        await db.esegui(
            "INSERT INTO ricerche(id,creata,stato,modo,lingua,titolo,testo) "
            "VALUES(?,?,'finita','completa','en','CFD engineer','CFD engineer')", RID, adesso())
        await db.salva([
            Requisito(ricerca_id=RID, id=i, testo=t, tipo="indispensabile", verificabile=True,
                      termini=[t], contesto=[], ordine=n)
            for n, (i, t) in enumerate(REQUISITI)
        ])
        trovati = falsi = svolti = 0
        esiti = await asyncio.gather(*(_uno(s.strumenti, c) for c in casi()))
        for c, contestati in zip(casi(), esiti, strict=True):
            if contestati is None:
                print(f"  {c.nome}: turno non svolto")
                continue
            svolti += 1
            trovati += bool(c.errore) and c.errore in contestati
            falsi += len(contestati - {c.errore}) if c.errore else len(contestati)
            print(f"  {c.nome}: errore={c.errore or '-'} contestati={sorted(contestati) or '-'}")
        r = await s.strumenti.registro.riepilogo(RID)
        print(f"errori trovati {trovati}/5, falsi allarmi {falsi}, turni svolti {svolti}/10, "
              f"costo {r['speso_usd']:.3f} $" + (" (stima)" if r.get("stimato") else ""))
        return trovati >= 4 and falsi <= 1 and svolti == 10
    finally:
        await s.chiudi()


async def _uno(s, c: Caso) -> set[str] | None:
    pid = id_stabile("per", RID, c.nome)
    lavori = [
        Lavoro(
            ricerca_id=RID, id=f"W-{pid[-6:]}-{n}", fonte=o.tipo, titolo=o.titolo, testo=o.testo,
            data=f"{o.anno}-03-01", url="https://esempio.invalid/lavoro", data_lettura=adesso(),
            autori=[
                Autore(
                    nome=c.nome if i == o.posto else f"Altra Firma{i}",
                    posizione="primo" if i == 0 else "ultimo" if i == o.autori - 1 else "medio",
                    enti=[Ente(nome=o.ente)], affiliazioni=[o.ente],
                )
                for i in range(o.autori)
            ],
        )
        for n, o in enumerate(c.opere)
    ]
    persona = Persona(ricerca_id=RID, id=pid, nome=c.nome, stato="in_lista",
                      firme={x.id: o.posto for x, o in zip(lavori, c.opere, strict=True)},
                      ultimo_lavoro=max(x.data for x in lavori))
    unioni = [Unione(
        ricerca_id=RID, id=id_stabile("uni", pid), persona_id=pid, profilo_a="openalex:a",
        profilo_b="openalex:b", esito=c.unione, segnalata=False,
        indizi=[Indizio(tipo=t, a="", b="") for t in c.indizi],
    )] if c.unione == "probabile" else []
    await s.db.salva(lavori, [persona], unioni)
    f = await apri(s, RID, pid)
    for r, (esito, n, estratto) in c.esiti.items():
        a = await competenza.salva_esito(
            s, f, r, esito, "The abstract states it directly.",
            [ProvaCitata(lavoro=f.sigle_l.da_id[lavori[n].id], estratto=estratto)])
        if a.esito != esito:  # la regola sulla firma l'ha già abbassato: qui serve l'errore
            await s.db.salva(a.model_copy(update={"esito": esito}))
    valore, testo, n = c.fase
    await percorso._salva(s, f, "ruolo", f"Affiliated with {UNI} in 2026; role not stated.",
                          [f.sigle_l.da_id[lavori[0].id]])
    await percorso._salva(s, f, "fase", testo, [f.sigle_l.da_id[lavori[n].id]], valore=valore)
    if await scettico.esamina(s, f, 1) is None:
        return None
    contestati = {
        p.oggetto for p in await s.db.leggi(Parere, RID, persona_id=pid) if p.valore == "contesto"
    }
    for o in await s.db.leggi(Obiezione, RID, persona_id=pid):
        contestati.add(scettico._oggetto(f, o) if o.oggetto != "identita" else "identita")
    return {f.sigle_r.a_id.get(x, x) for x in contestati}


if __name__ == "__main__":
    print(__doc__)
    sys.exit("Si lancia con: uv run python scripts/prova_pagata.py scettico")
