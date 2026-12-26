"""Chi entra nel dossier e in che ordine (R13, R14). Regole fisse, nessun modello."""

from dataclasses import dataclass, field
from typing import Literal

from app.modelli import ValoreEsito

Motivo = Literal[
    "", "turno_non_svolto", "pochi_dimostrati", "dubbio_identita", "esclusa_su_richiesta"
]


@dataclass
class Valutazione:
    persona_id: str
    indispensabili: dict[str, ValoreEsito | None]  # solo quelli verificabili
    turni_svolti: bool
    dubbio_identita: bool
    dubbi_aperti: int = 0
    esclusa: bool = False
    firme_principali: int = 0  # lavori a firma principale tra le prove degli indispensabili
    secondari: dict[str, ValoreEsito | None] = field(default_factory=dict)

    @property
    def dimostrati(self) -> int:
        return sum(e == "dimostrato" for e in self.indispensabili.values())

    @property
    def parziali(self) -> int:
        return sum(e == "parziale" for e in self.indispensabili.values())


def motivo_di_esclusione(v: Valutazione) -> Motivo:
    if v.esclusa:
        return "esclusa_su_richiesta"
    if not v.turni_svolti:
        return "turno_non_svolto"
    if v.dubbio_identita:
        return "dubbio_identita"
    if not v.indispensabili or v.dimostrati * 2 < len(v.indispensabili):
        return "pochi_dimostrati"
    return ""


def ordina(valutazioni: list[Valutazione]) -> list[tuple[int, Valutazione]]:
    """Posto in classifica e persona. A parità di regola il posto è lo stesso:
    dentro il pari, prima chi ha più lavori a firma principale tra le prove."""

    def chiave(v: Valutazione) -> tuple[int, int, int]:
        return (-v.dimostrati, -v.parziali, v.dubbi_aperti)

    in_fila = sorted(valutazioni, key=lambda v: (*chiave(v), -v.firme_principali, v.persona_id))
    risultato: list[tuple[int, Valutazione]] = []
    for i, v in enumerate(in_fila):
        pari = i > 0 and chiave(in_fila[i - 1]) == chiave(v)
        risultato.append((risultato[-1][0] if pari else i + 1, v))
    return risultato
