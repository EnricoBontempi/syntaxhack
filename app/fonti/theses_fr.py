"""theses.fr: solo tesi in corso, che nessun'altra fonte ha. Licenza Etalab 2.0.

È un'aggiunta: se non risponde, le tesi discusse arrivano comunque da OpenAlex e HAL.
"""

import re
from typing import Any

from app.fonti.http import Chi, ClienteFonti, ErroreFonte
from app.modelli import Autore, Ente, Lavoro
from app.testi import pulisci

BASE = "https://theses.fr/api/v1/theses"


def _data(testo: str | None) -> str:
    """Da 01/10/2024 a 2024-10-01."""
    trovata = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", testo or "")
    return "-".join(reversed(trovata.groups())) if trovata else (testo or "")


def _nome(p: dict[str, Any]) -> str:
    return f"{p.get('prenom') or ''} {p.get('nom') or ''}".strip()


def _frasi(termini: list[str]) -> str:
    return " OR ".join('"' + re.sub(r"[^\w\s\-]", " ", t).strip() + '"' for t in termini)


async def in_corso(
    fonti: ClienteFonti, chi: Chi, contesto: list[str], termini: list[str],
    dettagli: int = 6
) -> list[Lavoro]:
    gruppi = " AND ".join(f"resumes.\\*:({_frasi(g)})" for g in (contesto, termini) if g)
    elenco = await fonti.leggi(
        chi, "theses_fr", f"{BASE}/recherche/",
        {"q": f"{gruppi} AND status:enCours", "debut": "0", "nombre": "20"},
    )
    lavori = []
    for voce in elenco.dati["theses"][:dettagli]:
        try:
            lettura = await fonti.leggi(chi, "theses_fr", f"{BASE}/these/{voce['id']}")
        except ErroreFonte:
            continue
        t = lettura.dati
        autori = t.get("auteurs") or voce.get("auteurs") or []
        inizio = _data(
            t.get("datePremiereInscriptionDoctorat") or voce.get("datePremiereInscriptionDoctorat")
        )
        riassunti = t.get("resumes") or {}
        testo = pulisci("\n".join(riassunti[k] for k in ("en", "fr") if riassunti.get(k)))
        if not (autori and inizio and testo):
            continue
        ente = voce.get("etabSoutenanceN") or ""
        lavori.append(
            Lavoro(
                ricerca_id=chi.ricerca_id,
                id=f"TFR-{voce['id']}",
                fonte="tesi",
                tipo="dissertation",
                titolo=pulisci(voce.get("titreEN") or voce.get("titrePrincipal") or ""),
                data=inizio,
                url=f"https://theses.fr/{voce['id']}",
                testo=testo,
                relatori=[_nome(d) for d in t.get("directeurs") or voce.get("directeurs") or []],
                in_corso=True,
                autori=[
                    Autore(
                        nome=_nome(autori[0]),
                        posizione="primo",
                        corrispondente=True,
                        enti=[Ente(nome=ente)] if ente else [],
                        affiliazioni=[ente] if ente else [],
                    )
                ],
                data_lettura=lettura.letta,
            )
        )
    return lavori
