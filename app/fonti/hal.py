"""HAL: tesi francesi discusse, con riassunto, relatori ed ente in una sola richiesta.

https://api.archives-ouvertes.fr/docs/search - non serve una chiave.
"""

import re

from app.fonti.http import Chi, ClienteFonti
from app.fonti.openalex import primo_anno
from app.modelli import Autore, Ente, Lavoro
from app.testi import pulisci

URL = "https://api.archives-ouvertes.fr/search/"
CAMPI = (
    "halId_s,uri_s,title_s,abstract_s,authFullName_s,director_s,defenseDate_s,"
    "authorityInstitution_s,doiId_s,language_s"
)


def _gruppo(frasi: list[str]) -> str:
    pulite = [re.sub(r"[^\w\s\-]", " ", f).strip() for f in frasi]
    return " OR ".join(f'title_t:"{f}" OR abstract_t:"{f}"' for f in pulite if f)


async def cerca(
    fonti: ClienteFonti, chi: Chi, contesto: list[str], termini: list[str], quanti: int = 60
) -> list[Lavoro]:
    gruppi = [g for g in (_gruppo(contesto), _gruppo(termini)) if g]
    lettura = await fonti.leggi(
        chi, "hal", URL,
        {
            "q": " AND ".join(f"({g})" for g in gruppi),
            "fq": f"docType_s:THESE AND defenseDateY_i:[{primo_anno()} TO *]",
            "fl": CAMPI,
            "rows": str(quanti),
            "wt": "json",
        },
    )
    risposta = lettura.dati["response"]
    lavori = []
    for t in risposta["docs"]:
        nomi, titoli = t.get("authFullName_s") or [], t.get("title_s") or []
        if not nomi or not titoli or not t.get("defenseDate_s"):
            continue
        doi = (t.get("doiId_s") or "").lower()
        enti = [Ente(nome=e) for e in t.get("authorityInstitution_s") or []]
        lavori.append(
            Lavoro(
                ricerca_id=chi.ricerca_id,
                id=f"HAL-{t['halId_s']}",
                fonte="tesi",
                tipo="dissertation",
                titolo=pulisci(titoli[0]),
                data=t["defenseDate_s"],
                url=t.get("uri_s") or f"https://theses.hal.science/{t['halId_s']}",
                doi=doi,
                testo=pulisci("\n".join(t.get("abstract_s") or [])),
                lingua=(t.get("language_s") or [""])[0],
                relatori=t.get("director_s") or [],
                autori=[
                    Autore(
                        nome=nomi[0],
                        posizione="primo",
                        corrispondente=True,
                        enti=enti,
                        affiliazioni=[e.nome for e in enti],
                    )
                ],
                data_lettura=lettura.letta,
            )
        )
    return lavori
