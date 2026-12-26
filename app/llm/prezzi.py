# Derivato da Lazarus (src/lazarus/llm/pricing.py), licenza MIT: vedi LICENZE_TERZI.md
"""Prezzi e stime. Un modello senza prezzo è un errore, mai costo zero."""

import math
from dataclasses import asdict, dataclass
from typing import Any

from app.config import ErroreConfigurazione


@dataclass(frozen=True)
class Token:
    ingresso: int = 0  # non dalla cache
    uscita: int = 0
    cache_scritta: int = 0
    cache_letta: int = 0

    def come_dict(self) -> dict[str, int]:
        return asdict(self)


def prezzo(prezzi: dict[str, Any], modello: str) -> dict[str, float]:
    trovato = prezzi["modelli"].get(modello)
    if trovato is None:
        raise ErroreConfigurazione(f"nessun prezzo per il modello {modello}")
    return trovato


def costo(p: dict[str, float], t: Token) -> float:
    return (
        t.ingresso * p["ingresso"]
        + t.uscita * p["uscita"]
        + t.cache_scritta * p["cache_scritta"]
        + t.cache_letta * p["cache_letta"]
    ) / 1_000_000


def stima_token(testo: str) -> int:
    """Prudente: 2 caratteri ASCII per token, 2 token per ogni altro carattere."""
    ascii_ = sum(1 for c in testo if ord(c) < 128)
    return math.ceil(ascii_ / 2) + 2 * (len(testo) - ascii_)


def costo_massimo(p: dict[str, float], testo: str, max_tokens: int) -> float:
    return (stima_token(testo) * p["cache_scritta"] + max_tokens * p["uscita"]) / 1_000_000


def token_verosimili(testo: str) -> int:
    """Stima centrale (4 caratteri per token), usata solo quando il consumo vero non esiste."""
    return math.ceil(len(testo) / 4)
