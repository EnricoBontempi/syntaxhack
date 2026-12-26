"""Lettura dei riassunti: un modello copia estratti, il codice verifica che ci siano davvero."""

import asyncio
from collections.abc import Iterable
from dataclasses import dataclass

from app.agenti.base import (
    MASSIMO_ESTRATTO,
    ProvaCitata,
    Sigle,
    Strumenti,
    controlla_prova,
    testo_coperto,
)
from app.llm.client import NonSvolto
from app.modelli import Fonte, Lavoro, Requisito, Rigido

LAVORI_PER_VOLTA = 12


class EstrattoLetto(Rigido):
    lavoro: str
    requisito: str
    estratto: str


class RispostaLettura(Rigido):
    estratti: list[EstrattoLetto]


@dataclass
class Letti:
    estratti: list[tuple[str, str, str]]  # lavoro, requisito, estratto
    letti: set[str]
    scartati: int = 0
    motivo: str = ""  # perché una parte non è stata letta


async def leggi_riassunti(
    s: Strumenti,
    ricerca_id: str,
    fonte: Fonte,
    lavori: Iterable[Lavoro],
    requisiti: list[Requisito],
    *,
    giro: str = "lettura",
    fase: str = "iniziale",
    persona_id: str | None = None,
    testi: dict[str, str] | None = None,
) -> Letti:
    """`testi` sostituisce il riassunto, per esempio con i paragrafi del testo completo."""
    da_leggere = [x for x in lavori if (testi or {}).get(x.id) or x.testo]
    sigle_r = Sigle.per("R", [r.id for r in requisiti])
    risultato = Letti([], set())

    async def gruppo(n: int, blocco: list[Lavoro]) -> None:
        sigle_l = Sigle.per("L", [x.id for x in blocco])
        per_sigla = {sigla: x for sigla, x in zip(sigle_l.a_id, blocco, strict=True)}
        completi = {k: (testi or {}).get(x.id, "") for k, x in per_sigla.items()}
        esito = await s.modelli.chiedi(
            ricerca_id=ricerca_id,
            agente="fonte_paper" if fonte == "paper" else "fonte_tesi",
            giro=f"{giro}-{n}", prompt="lettura", fase=fase, persona_id=persona_id,
            dati={
                "lavori": [
                    {
                        "id": k,
                        "titolo": testo_coperto(x, x.titolo),
                        "testo": testo_coperto(x, completi[k] or None),
                    }
                    for k, x in per_sigla.items()
                ]
            },
            compito={"requisiti": [{"id": sigle_r.da_id[r.id], "testo": r.testo}
                                   for r in requisiti]},
            schema=RispostaLettura,
        )
        if isinstance(esito, NonSvolto):
            risultato.motivo = esito.motivo
            return
        risultato.letti |= {x.id for x in blocco}
        for e in esito.valore.estratti:
            citata = ProvaCitata(lavoro=e.lavoro, estratto=e.estratto[:MASSIMO_ESTRATTO])
            if e.requisito not in sigle_r.a_id or controlla_prova(citata, per_sigla, completi):
                risultato.scartati += 1
                continue
            risultato.estratti.append(
                (sigle_l.a_id[e.lavoro], sigle_r.a_id[e.requisito], citata.estratto)
            )

    await asyncio.gather(
        *(
            gruppo(n, da_leggere[i : i + LAVORI_PER_VOLTA])
            for n, i in enumerate(range(0, len(da_leggere), LAVORI_PER_VOLTA), 1)
        )
    )
    risultato.estratti.sort()
    return risultato
