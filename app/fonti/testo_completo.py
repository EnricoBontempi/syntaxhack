"""Testo completo di un lavoro, per rispondere allo scettico.

Con la chiave: XML di OpenAlex. Senza chiave o senza XML: pagina HTML di arXiv, se c'è.
"""

import re
from dataclasses import dataclass
from typing import Any

from app.fonti.http import Chi, ClienteFonti, ErroreFonte
from app.modelli import Lavoro
from app.testi import pulisci, taglia, termini_presenti

MASSIMO = 40_000


@dataclass(frozen=True)
class Testo:
    paragrafi: list[str]
    letta: str
    url: str


def disponibile(lavoro: Lavoro, con_chiave: bool) -> bool:
    return bool(lavoro.arxiv) or (lavoro.ha_xml and con_chiave)


def paragrafi_arxiv(pagina: str) -> list[str]:
    """Le formule sono ripetute in MathML e in LaTeX: si tolgono, il testo resta leggibile."""
    pagina = re.sub(r"<math\b.*?</math>", " ", pagina, flags=re.S)
    grezzi = re.findall(r'<p[^>]*class="ltx_p"[^>]*>(.*?)</p>', pagina, re.S)
    return [p for g in grezzi if (p := pulisci(g))]


async def apri(
    fonti: ClienteFonti, chi: Chi, lavoro: Lavoro, prezzi: dict[str, Any]
) -> Testo:
    if lavoro.ha_xml and fonti.chiave_openalex:
        lettura = await fonti.leggi(
            chi, "openalex", f"https://content.openalex.org/works/{lavoro.id}.grobid-xml",
            costo=prezzi["fonti"]["openalex_testo"], formato="testo",
        )
        grezzi = re.findall(r"<p\b[^>]*>(.*?)</p>", lettura.dati, re.S)
        return Testo([p for g in grezzi if (p := pulisci(g))], lettura.letta, lavoro.url)
    if lavoro.arxiv:
        url = f"https://arxiv.org/html/{lavoro.arxiv}"
        lettura = await fonti.leggi(chi, "arxiv", url, formato="testo")
        return Testo(paragrafi_arxiv(lettura.dati), lettura.letta, url)
    raise ErroreFonte("testo completo non disponibile")


def paragrafi_utili(testo: Testo, termini: list[str]) -> str:
    """I paragrafi con più termini cercati, nell'ordine in cui compaiono."""
    pesati = [(len(termini_presenti(termini, p)), i, p) for i, p in enumerate(testo.paragrafi)]
    scelti = sorted((x for x in pesati if x[0]), key=lambda x: (-x[0], x[1]))
    presi, totale = [], 0
    for _, i, p in scelti:
        p = taglia(p, 3000)
        if totale + len(p) > MASSIMO:
            break
        presi.append((i, p))
        totale += len(p)
    return "\n\n".join(p for _, p in sorted(presi))
