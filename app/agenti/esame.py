"""Il fascicolo di una persona: le stesse prove per competenza, percorso e scettico."""

from dataclasses import dataclass
from typing import Any

from app.agenti.base import (
    NOME_LINGUA,
    Sigle,
    Strumenti,
    lingua_di,
    posizione_di,
    requisiti_attivi,
    scegli_lavori,
    testo_coperto,
)
from app.agenti.unione import calcola_tocchi
from app.modelli import Lavoro, Persona, Prova, Requisito
from app.testi import copri_nome, taglia

LAVORI_NEL_FASCICOLO = 8
LAVORI_NELLA_STORIA = 25


@dataclass
class Fascicolo:
    persona: Persona
    lingua: str
    requisiti: list[Requisito]
    lavori: dict[str, Lavoro]  # tutti quelli della persona, per id
    scelti: list[Lavoro]
    prove: list[Prova]
    sigle_r: Sigle
    sigle_l: Sigle

    @property
    def nome_lingua(self) -> str:
        return NOME_LINGUA[self.lingua]

    @property
    def indispensabili(self) -> list[Requisito]:
        return [r for r in self.requisiti if r.tipo == "indispensabile"]

    @property
    def per_sigla(self) -> dict[str, Lavoro]:
        return {k: self.lavori[i] for k, i in self.sigle_l.a_id.items()}

    def _copri(self, testo: str) -> str:
        return copri_nome(testo, self.persona.nome)

    def dati_requisiti(self) -> list[dict[str, Any]]:
        return [
            {"id": self.sigle_r.da_id[r.id], "testo": r.testo, "tipo": r.tipo}
            for r in self.requisiti
        ]

    def dati_lavori(self) -> list[dict[str, Any]]:
        return [
            {
                "id": self.sigle_l.da_id[x.id], "tipo": x.fonte, "data": x.data,
                "in_corso": x.in_corso, "autori": len(x.autori),
                "firma": posizione_di(self.persona, x),
                "titolo": self._copri(testo_coperto(x, x.titolo)),
                "riassunto": self._copri(testo_coperto(x)),
            }
            for x in self.scelti
        ]

    def dati_estratti(self) -> list[dict[str, Any]]:
        return [
            {
                "requisito": self.sigle_r.da_id[p.requisito_id],
                "lavoro": self.sigle_l.da_id[p.lavoro_id], "estratto": p.estratto,
            }
            for p in self.prove
            if p.requisito_id in self.sigle_r.da_id and p.lavoro_id in self.sigle_l.da_id
        ]

    def dati_storia(self) -> list[dict[str, Any]]:
        """Date, enti e firme, senza riassunti: basta per il percorso."""
        return [
            {
                "id": self.sigle_l.da_id[x.id], "tipo": x.fonte, "data": x.data,
                "in_corso": x.in_corso, "titolo": self._copri(testo_coperto(x, x.titolo)),
                "firma": posizione_di(self.persona, x),
                "enti": [e.nome for e in self.firma(x).enti],
                "affiliazioni": [
                    self._copri(taglia(a, 250)) for a in self.firma(x).affiliazioni[:3]
                ],
                "finanziamenti": [
                    f.model_dump() for f in x.finanziamenti if f.fine
                ],
            }
            for x in self.in_ordine()[:LAVORI_NELLA_STORIA]
        ]

    def firma(self, lavoro: Lavoro) -> Any:
        return lavoro.autori[self.persona.firme[lavoro.id]]

    def in_ordine(self) -> list[Lavoro]:
        """Dal più recente; a parità di data, la firma principale prima."""
        return sorted(
            self.lavori.values(),
            key=lambda x: (x.data, posizione_di(self.persona, x) != "altro", x.id),
            reverse=True,
        )


async def apri(s: Strumenti, ricerca_id: str, persona_id: str) -> Fascicolo:
    persona = await s.db.leggi_uno(Persona, ricerca_id, persona_id)
    if persona is None:
        raise LookupError("persona non trovata")
    requisiti = await requisiti_attivi(s, ricerca_id)
    lavori = await s.db.leggi_molti(Lavoro, ricerca_id, persona.firme)
    tocchi = calcola_tocchi(lavori, requisiti)
    # Un estratto verificato conta più di un termine in comune.
    iniziali = [
        p for p in await s.db.leggi(Prova, ricerca_id, persona_id=persona_id)
        if p.campo == "riassunto" and p.requisito_id
    ]
    scelti = scegli_lavori(persona, lavori, tocchi, LAVORI_NEL_FASCICOLO)
    per_id = {x.id: x for x in lavori}
    altri = sorted((i for i in per_id if i not in {x.id for x in scelti}),
                   key=lambda i: (per_id[i].data, i), reverse=True)
    return Fascicolo(
        persona=persona,
        lingua=await lingua_di(s, ricerca_id),
        requisiti=requisiti,
        lavori=per_id,
        scelti=scelti,
        prove=iniziali,
        sigle_r=Sigle.per("R", [r.id for r in requisiti]),
        sigle_l=Sigle.per("L", [*(x.id for x in scelti), *altri]),
    )
