"""Funzioni sui testi: riassunti, estratti, termini, nomi da coprire."""

import html
import re
import unicodedata
from collections.abc import Iterable
from functools import lru_cache
from typing import Any

_TAG = re.compile(r"</?[A-Za-z][^<>]{0,80}>")
_SPAZI = re.compile(r"\s+")
_NON_PAROLA = re.compile(r"[^a-z0-9]+")
_DA_IGNORARE = re.compile(r"[\s\"'`´‘’“”„«»‹›\-‐‑‒–—−­]+")
COPERTO = "[person]"
PARTICELLE = frozenset(
    ("de", "la", "del", "della", "delle", "dei", "di", "da", "do", "dos", "das", "du", "le",
     "van", "von", "der", "den", "ten", "ter", "el", "al", "bin", "y", "e")
)


def testo_da_indice(indice: dict[str, list[int]] | None) -> str:
    """OpenAlex dà il riassunto come parola -> posizioni: lo rimette in ordine."""
    if not indice:
        return ""
    posti = sorted((p, parola) for parola, posizioni in indice.items() for p in posizioni)
    return pulisci(" ".join(parola for _, parola in posti))


def pulisci(testo: str) -> str:
    """Toglie marcatori HTML/JATS e spazi doppi; il contenuto non cambia."""
    return _SPAZI.sub(" ", _TAG.sub(" ", html.unescape(testo or ""))).strip()


def senza_accenti(testo: str) -> str:
    scomposto = unicodedata.normalize("NFKD", testo)
    return "".join(c for c in scomposto if not unicodedata.combining(c))


def normalizza(testo: str) -> str:
    """Minuscole, senza accenti, solo parole separate da uno spazio."""
    return _NON_PAROLA.sub(" ", senza_accenti(testo).lower()).strip()


def _per_confronto(testo: str) -> str:
    return _DA_IGNORARE.sub("", unicodedata.normalize("NFKC", testo)).lower()


def estratto_presente(estratto: str, testo: str, minimo: int = 12) -> bool:
    """L'estratto sta nel testo, ignorando solo spazi, virgolette, trattini e maiuscole."""
    cercato = _per_confronto(estratto)
    return len(cercato) >= minimo and cercato in _per_confronto(testo)


def _radice(parola: str) -> str:
    """Radice minima per confrontare singolare/plurale e varianti inglesi e americane."""
    parola = parola.replace("isation", "ization").replace("odell", "odel")
    if len(parola) > 4 and parola.endswith("ies"):
        return parola[:-3] + "y"
    if len(parola) > 3 and parola.endswith("s") and not parola.endswith("ss"):
        return parola[:-1]
    return parola


@lru_cache(maxsize=20000)
def radici(testo: str) -> str:
    return " " + " ".join(_radice(p) for p in normalizza(testo).split()) + " "


def termine_presente(termine: str, testo: str) -> bool:
    cercato = radici(termine)
    return bool(cercato.strip()) and cercato in radici(testo)


def termini_presenti(termini: Iterable[str], testo: str) -> list[str]:
    return [t for t in termini if termine_presente(t, testo)]


def copri_nome(testo: str, nome: str) -> str:
    """Il nome del candidato non entra mai in un prompt."""
    pezzi = [p for p in re.split(r"[\s,]+", nome) if len(p.strip(".")) > 1]
    if not pezzi or not testo:
        return testo
    alternative = "|".join(re.escape(p) for p in sorted(set(pezzi), key=len, reverse=True))
    iniziali = r"(?:\b[A-Z]\.[\s-]?){0,3}"
    # Nome e cognome vicini, oppure iniziali e cognome: una parola sola può essere un termine.
    intero = re.compile(
        rf"\b(?:{alternative})\b(?:[\s,-]+(?:[A-Z]\.\s?)*(?:{alternative})\b)+", re.IGNORECASE
    )

    ha_un_nome = any(normalizza(p) not in PARTICELLE for p in pezzi)  # "Van Le" è un nome intero

    def copri(m: re.Match[str]) -> str:
        # "de la" da solo è una frase qualunque, non un nome.
        parole = normalizza(m[0]).split()
        return m[0] if ha_un_nome and all(p in PARTICELLE for p in parole) else COPERTO

    testo = intero.sub(copri, testo)
    cognome = re.escape(max(pezzi[-1:] if "," not in nome else pezzi[:1], key=len))
    return re.sub(rf"\b[A-Z]\.[\s-]?{iniziali}{cognome}\b", COPERTO, testo)


def taglia(testo: str, massimo: int) -> str:
    """Taglia alla fine di una frase, se può: un estratto a metà parola non serve."""
    if len(testo) <= massimo:
        return testo
    corto = testo[:massimo]
    punto = corto.rfind(". ")
    return corto[: punto + 1] if punto > massimo * 0.6 else corto.rsplit(" ", 1)[0]


def nessun_nome(dati: Any, nome: str) -> bool:
    """Controllo di sicurezza: vero se il nome completo non compare nei dati."""
    completo = normalizza(nome)
    return len(completo.split()) < 2 or completo not in normalizza(str(dati))
