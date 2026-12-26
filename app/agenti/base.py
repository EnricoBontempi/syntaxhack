"""Ciò che serve a ogni agente: strumenti condivisi, sigle brevi, scelta dei lavori."""

from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any

from app.budget.registro import Registro
from app.config import Config
from app.db import Database
from app.fonti.http import ClienteFonti
from app.fonti.openalex import OpenAlex
from app.ids import id_stabile
from app.llm.client import ClienteModelli
from app.modelli import Lavoro, Persona, Prova, Requisito, Rigido
from app.regole.esiti import diretta, posizione
from app.testi import copri_nome, estratto_presente, taglia, termini_presenti

MASSIMO_RIASSUNTO = 2500
MASSIMO_ESTRATTO = 320
ANNI_RECENTI = 4


@dataclass
class Strumenti:
    db: Database
    registro: Registro
    config: Config
    modelli: ClienteModelli
    fonti: ClienteFonti
    openalex: OpenAlex


class ProvaCitata(Rigido):
    lavoro: str
    estratto: str


def oggi() -> date:
    return datetime.now(UTC).date()


def recente(data: str, anni: int = ANNI_RECENTI) -> bool:
    """Se l'archivio sa solo l'anno (1 gennaio), vale tutto l'anno."""
    ora = oggi()
    if len(data) < 10 or data.endswith("-01-01"):
        return int(data[:4]) >= ora.year - anni
    return data >= f"{ora.year - anni}{ora.isoformat()[4:]}"


def testo_lavoro(lavoro: Lavoro) -> str:
    """Il testo in cui si cercano gli estratti: titolo e riassunto."""
    return f"{lavoro.titolo}\n{lavoro.testo}"


def testo_coperto(lavoro: Lavoro, testo: str | None = None) -> str:
    """Per i prompt: nomi degli autori coperti, lunghezza limitata."""
    testo = taglia(lavoro.testo, MASSIMO_RIASSUNTO) if testo is None else testo
    for autore in lavoro.autori[:8]:
        testo = copri_nome(testo, autore.nome)
    return testo


def posizione_di(persona: Persona, lavoro: Lavoro) -> str:
    return posizione(lavoro, lavoro.autori[persona.firme[lavoro.id]])


def tocca(lavoro: Lavoro, requisito: Requisito) -> bool:
    """L'ha trovato la ricerca del requisito, oppure contiene un termine suo e uno del campo:
    una parola come "GPU" o "validation" da sola compare in ogni settore."""
    if requisito.id in lavoro.requisiti:
        return True
    testo = testo_lavoro(lavoro)
    return bool(termini_presenti(requisito.termini, testo)) and nel_campo(lavoro, requisito)


def nel_campo(lavoro: Lavoro, requisito: Requisito) -> bool:
    return not requisito.contesto or bool(
        termini_presenti(requisito.contesto, testo_lavoro(lavoro))
    )


@dataclass(frozen=True)
class Sigle:
    """Sigle brevi nei prompt (R1, L1): meno token e meno errori di copiatura."""

    a_id: dict[str, str]

    @classmethod
    def per(cls, prefisso: str, ids: list[str]) -> "Sigle":
        return cls({f"{prefisso}{n}": i for n, i in enumerate(ids, 1)})

    @property
    def da_id(self) -> dict[str, str]:
        return {i: s for s, i in self.a_id.items()}


def scegli_lavori(
    persona: Persona, lavori: list[Lavoro], tocchi: dict[str, set[str]], quanti: int
) -> list[Lavoro]:
    """Prima i lavori che aggiungono requisiti non ancora coperti con una firma principale,
    poi i più recenti che ne toccano almeno uno."""
    rimasti = [x for x in lavori if x.id in persona.firme]
    coperti: set[str] = set()
    scelti: list[Lavoro] = []
    while rimasti and len(scelti) < quanti:

        def valore(x: Lavoro, coperti: set[str] = coperti) -> tuple[Any, ...]:
            suoi = tocchi.get(x.id, set())
            principale = diretta(posizione_di(persona, x))
            return (
                len(suoi - coperti) if principale else 0,
                len(suoi) if principale else 0,
                bool(suoi),
                bool(x.testo),
                x.data,
                x.id,
            )

        migliore = max(rimasti, key=valore)
        if scelti and not tocchi.get(migliore.id) and len(scelti) >= 3:
            break
        rimasti.remove(migliore)
        scelti.append(migliore)
        if diretta(posizione_di(persona, migliore)):
            coperti |= tocchi.get(migliore.id, set())
    return scelti


def controlla_prova(
    citata: ProvaCitata, lavori: dict[str, Lavoro], altri_testi: dict[str, str] | None = None
) -> str:
    """Errore in parole, oppure stringa vuota."""
    lavoro = lavori.get(citata.lavoro)
    if lavoro is None:
        return f"il lavoro {citata.lavoro} non esiste"
    if len(citata.estratto) > MASSIMO_ESTRATTO:
        return f"estratto troppo lungo per {citata.lavoro}: massimo 300 caratteri"
    if not (
        estratto_presente(citata.estratto, testo_lavoro(lavoro))
        or estratto_presente(citata.estratto, (altri_testi or {}).get(citata.lavoro, ""))
    ):
        return (
            f"l'estratto \"{citata.estratto[:80]}\" non è nel testo di {citata.lavoro}: "
            "copialo alla lettera"
        )
    return ""


def crea_prova(
    persona: Persona,
    lavoro: Lavoro,
    estratto: str,
    requisito_id: str | None,
    campo: str = "riassunto",
    url: str | None = None,
    letta: str | None = None,
) -> Prova:
    return Prova(
        ricerca_id=persona.ricerca_id,
        id=id_stabile("pro", persona.id, lavoro.id, requisito_id, estratto),
        persona_id=persona.id,
        lavoro_id=lavoro.id,
        requisito_id=requisito_id,
        campo=campo,  # type: ignore[arg-type]
        estratto=estratto.strip(),
        url=url or lavoro.url,
        data_fonte=lavoro.data,
        data_lettura=letta or lavoro.data_lettura,
        posizione=posizione_di(persona, lavoro),  # type: ignore[arg-type]
    )


def risolvi_prova(
    persona: Persona, lavoro: Lavoro, estratto: str, requisito_id: str, nuove: list[Prova]
) -> Prova:
    """Una citazione presa da una prova nuova resta quella prova, con il suo link e la sua data."""
    for p in nuove:
        if p.lavoro_id == lavoro.id and estratto_presente(estratto, p.estratto):
            return p
    return crea_prova(persona, lavoro, estratto, requisito_id)


async def requisiti_attivi(s: Strumenti, ricerca_id: str) -> list[Requisito]:
    """Requisiti confermati e verificabili, nell'ordine mostrato all'utente."""
    tutti = await s.db.leggi(Requisito, ricerca_id)
    return sorted(
        (r for r in tutti if r.verificabile and not r.rifiutato), key=lambda r: r.ordine
    )


async def lingua_di(s: Strumenti, ricerca_id: str) -> str:
    ricerca = await s.db.ricerca(ricerca_id)
    return ricerca["lingua"] if ricerca else "en"


NOME_LINGUA = {"it": "italiano", "en": "inglese"}
