"""Esiti e stati: li decide il codice, non un modello (R7, R8, R9, R19)."""

from collections.abc import Iterable
from dataclasses import dataclass

from app.modelli import (
    FONTI,
    Autore,
    Fonte,
    Lavoro,
    Obiezione,
    StatoFonte,
    StatoRequisito,
    ValoreEsito,
)

ORDINE: dict[str, int] = {"non_trovato": 0, "parziale": 1, "dimostrato": 2}
CONSULTATA = {"trovato", "non_trovato"}


def stato_fonte(*, prove: int, cercata: bool, errore: bool) -> StatoFonte:
    if prove:
        return "trovato"
    if errore:
        return "errore"
    return "non_trovato" if cercata else "non_cercato"


def posizione(lavoro: Lavoro, autore: Autore) -> str:
    if lavoro.fonte == "tesi" or autore.posizione == "primo":
        return "primo"
    return "corrispondente" if autore.corrispondente else "altro"


def diretta(posizione_: str) -> bool:
    return posizione_ in ("primo", "corrispondente")


def limita_per_posizione(esito: ValoreEsito, posizioni: Iterable[str]) -> ValoreEsito:
    """Un coautore non principale non dimostra: al massimo parziale."""
    if esito == "dimostrato" and not any(diretta(p) for p in posizioni):
        return "parziale"
    return esito


def stati_persona(
    requisito_id: str,
    fonti_con_prove: set[Fonte],
    ricerca: Iterable[StatoRequisito],
    *,
    esaminato: bool,
) -> dict[Fonte, StatoFonte]:
    """Stato di ogni fonte per una persona: parte da quello della ricerca."""
    generali = {s.fonte: s.stato for s in ricerca if s.requisito_id == requisito_id}
    stati: dict[Fonte, StatoFonte] = {}
    for fonte in FONTI:
        generale = generali.get(fonte, "non_cercato")
        if fonte in fonti_con_prove:
            stati[fonte] = "trovato"
        elif generale in CONSULTATA:
            stati[fonte] = "non_trovato" if esaminato else "non_cercato"
        else:
            stati[fonte] = generale
    return stati


@dataclass(frozen=True)
class EsitoFinale:
    esito: ValoreEsito | None
    motivo_mancante: str = ""  # codice: errore | non_cercato
    abbassato: bool = False


def esito_finale(
    esito: ValoreEsito | None,
    stati: dict[Fonte, StatoFonte],
    obiezioni: Iterable[Obiezione] = (),
) -> EsitoFinale:
    """`obiezioni`: quelle sull'esito di questo requisito."""
    if esito is None:
        return EsitoFinale(None, "non_cercato")
    if esito == "non_trovato" and not CONSULTATA & set(stati.values()):
        return EsitoFinale(None, "errore" if "errore" in stati.values() else "non_cercato")
    finale = esito
    for o in obiezioni:
        if o.stato == "aperta":
            proposto = o.esito_proposto or "parziale"
            if ORDINE[proposto] < ORDINE[finale]:
                finale = proposto
    return EsitoFinale(finale, abbassato=finale != esito)
