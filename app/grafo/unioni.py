# Derivato da Lazarus (src/lazarus/board/reducers.py), licenza MIT: vedi LICENZE_TERZI.md
"""Unione delle scritture parallele: commutativa e associativa, nessun dato si perde."""

from typing import Any

from app.ids import json_canonico

# Uno stato non torna mai indietro.
ORDINE_STATI = {"non_cercato": 0, "errore": 1, "non_trovato": 2, "trovato": 3}


def _preferisci(a: Any, b: Any) -> Any:
    if a is None or b is None:
        return b if a is None else a
    if a in ORDINE_STATI and b in ORDINE_STATI:
        return a if ORDINE_STATI[a] >= ORDINE_STATI[b] else b
    return a if json_canonico(a) >= json_canonico(b) else b


def unisci_record(
    sinistra: dict[str, dict[str, Any]] | None, destra: dict[str, dict[str, Any]] | None
) -> dict[str, dict[str, Any]]:
    """Unione per chiave; a parità di chiave si uniscono i campi."""
    unito = {k: dict(v) for k, v in (sinistra or {}).items()}
    for chiave, record in (destra or {}).items():
        nuovo = unito.setdefault(chiave, {})
        for campo, valore in record.items():
            nuovo[campo] = _preferisci(nuovo.get(campo), valore)
    return unito


unisci_stati = unisci_record
