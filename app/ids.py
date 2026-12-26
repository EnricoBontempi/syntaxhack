# Derivato da Lazarus (src/lazarus/ids.py), licenza MIT: vedi LICENZE_TERZI.md
"""JSON canonico e identificativi stabili, calcolati dal contenuto."""

import hashlib
import json
import secrets
from datetime import UTC, datetime
from typing import Any


def json_canonico(oggetto: Any) -> str:
    return json.dumps(
        oggetto, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str
    )


def impronta(testo: str) -> str:
    return hashlib.sha256(testo.encode("utf-8")).hexdigest()


def id_stabile(prefisso: str, *parti: Any) -> str:
    """Stesso contenuto, stesso id: scrivere due volte non crea doppioni."""
    return f"{prefisso}-{impronta(json_canonico(list(parti)))[:14]}"


def id_ricerca() -> str:
    """Id non indovinabile: è anche l'indirizzo della pagina."""
    return f"r{datetime.now(UTC):%y%m%d}-{secrets.token_hex(6)}"
