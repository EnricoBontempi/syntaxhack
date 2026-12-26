"""Nomi compatibili: condizione necessaria per unire, mai sufficiente (R10)."""

from dataclasses import dataclass

from app.testi import normalizza


@dataclass(frozen=True)
class Nome:
    cognome: str  # ultimo cognome
    altri: tuple[str, ...]  # nomi, iniziali e altri cognomi


def scomponi(nome: str) -> Nome:
    """Accetta "Nome Cognome" e "Cognome, Nome"."""
    if "," in nome:
        prima, dopo = nome.split(",", 1)
        cognomi, nomi = normalizza(prima).split(), normalizza(dopo).split()
        if cognomi:
            return Nome(cognomi[-1], tuple(nomi + cognomi[:-1]))
    parole = normalizza(nome).split()
    return Nome(parole[-1], tuple(parole[:-1])) if parole else Nome("", ())


def da_mostrare(nomi: list[str]) -> str:
    """La forma più completa, sempre "Nome Cognome": gli archivi a volte scrivono al contrario."""

    def dritto(nome: str) -> str:
        cognomi, _, nomi_ = nome.partition(",")
        return f"{nomi_.strip()} {cognomi.strip()}".strip()

    def pregio(nome: str) -> tuple[int, bool, bool, int, str]:
        parole = [p for p in nome.replace(".", " ").split() if len(p) > 1]
        accenti = normalizza(nome) != nome.lower().replace("-", " ").replace(".", "")
        return (len(parole), not nome.isupper(), accenti, len(nome), nome)

    return max((dritto(n) for n in nomi), key=pregio)


def _coppie(a: Nome, b: Nome) -> list[tuple[str, str]] | None:
    """Abbina ogni parola del nome più corto a una del più lungo; None se una non trova posto."""
    corto, lungo = sorted((a.altri, b.altri), key=len)
    if not corto:
        return None
    libere, coppie = list(lungo), []
    # Prima le parole intere uguali, poi le iniziali.
    for parola in sorted(corto, key=lambda p: (len(p) == 1, p not in lungo)):
        trovata = next((x for x in libere if x == parola), None) or next(
            (x for x in libere if (len(parola) == 1 or len(x) == 1) and x[0] == parola[0]), None
        )
        if trovata is None:
            return None
        libere.remove(trovata)
        coppie.append((parola, trovata))
    return coppie


def _attaccati(a: Nome, b: Nome) -> bool:
    """ "Xiao-Ming" e "Xiaoming" sono lo stesso nome."""
    return len("".join(a.altri)) > 2 and "".join(a.altri) == "".join(b.altri)


def compatibili(nome_a: str, nome_b: str) -> bool:
    a, b = scomponi(nome_a), scomponi(nome_b)
    if not a.cognome or a.cognome != b.cognome:
        return False
    return _attaccati(a, b) or _coppie(a, b) is not None


def per_esteso(nome_a: str, nome_b: str) -> bool:
    """Compatibili e con almeno un nome intero uguale: "J. Rossi" e "Jane Rossi" non bastano."""
    a, b = scomponi(nome_a), scomponi(nome_b)
    if not a.cognome or a.cognome != b.cognome:
        return False
    if _attaccati(a, b):
        return True
    coppie = _coppie(a, b)
    return coppie is not None and any(x == y and len(x) > 1 for x, y in coppie)
