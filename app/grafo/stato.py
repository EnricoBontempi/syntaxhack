"""Stato del grafo: solo id, stati e numeri. Mai testi, nomi o prove."""

from typing import Annotated, Any, TypedDict

from app.grafo.unioni import unisci_record, unisci_stati


class StatoRicerca(TypedDict, total=False):
    ricerca_id: str
    avvio: str  # "ok" oppure il motivo per cui non si parte
    fonti: Annotated[dict[str, dict[str, Any]], unisci_stati]  # requisito -> fonte -> stato
    nessuna_fonte: bool
    lista: list[str]
    gruppo: int
    persone: Annotated[dict[str, dict[str, Any]], unisci_record]


class StatoPersona(TypedDict, total=False):
    ricerca_id: str
    persona_id: str
    competenza: bool
    percorso: bool
    scettico: bool
    giro: int
    aperte: int
    persone: Annotated[dict[str, dict[str, Any]], unisci_record]


class UscitaPersona(TypedDict, total=False):
    """Il sottografo restituisce solo questo: molte persone finiscono nello stesso passo."""

    persone: Annotated[dict[str, dict[str, Any]], unisci_record]
