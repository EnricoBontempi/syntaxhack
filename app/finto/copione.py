"""Risponde al posto dei modelli, con regole semplici e sempre uguali.

Serve a provare tutto il prodotto senza chiave e senza spesa. Capisce le job description che
parlano dei temi di `persone.py`; per un ruolo vero serve un modello vero.
"""

import json
import re
from typing import Any

from app.llm.trasporti import Domanda
from app.regole.ammissibili import motivo_rifiuto
from app.testi import termini_presenti

# (parole nel requisito, termini di ricerca)
GLOSSARIO: list[tuple[str, list[str]]] = [
    (r"machine learning|neural|apprendimento",
     ["neural network", "learned closure", "machine learning"]),
    (r"large.eddy|\bles\b|turbulen|turbolen",
     ["large-eddy simulation", "wall-modelled large-eddy simulation", "turbulent boundary layer"]),
    (r"turbomach|turbomacch|turbine|film.cooling|heat transfer|scambio termico",
     ["film cooling", "turbine blade", "conjugate heat transfer"]),
    (r"\bgpu|high.order|alto ordine|solver|hpc",
     ["GPU clusters", "discontinuous Galerkin", "spectral element"]),
    (r"experiment|sperimental|validat|validazione|wind tunnel",
     ["experimental data", "wind tunnel measurements", "linear cascade"]),
]
CONTESTO = ["turbine", "turbulent", "flow", "GPU"]
_VOCE = re.compile(r"^\s*(?:[-*•–]|\d+[.)])\s+(.{8,})$", re.M)
_SECONDARIO = re.compile(r"nice to have|preferred|bonus|a plus|desirable|preferibil|gradit", re.I)
_ITALIANO = re.compile(r"\b(?:di|della|per|con|una|sviluppo|esperienza)\b", re.I)


def _glossa(testo: str) -> list[str]:
    return next((t for regola, t in GLOSSARIO if re.search(regola, testo, re.I)), [])


def _dati(d: Domanda) -> Any:
    return json.loads(d.dati.removeprefix("<dati>\n").removesuffix("\n</dati>"))


def _compito(d: Domanda) -> Any:
    try:
        return json.loads(d.compito.split("\n\nLa risposta precedente")[0])
    except ValueError:
        return {}


def rispondi(d: Domanda) -> Any:
    if d.agente in ("fonte_paper", "fonte_tesi"):
        return _lettura(_dati(d), _compito(d))
    dopo = d.giro.startswith("dopo")
    return {
        "requisiti": lambda: _requisiti(_dati(d)),
        "scrematura": lambda: _scrematura(_dati(d), _compito(d)),
        "competenza": lambda: (_competenza_dopo if dopo else _competenza)(_dati(d), _compito(d)),
        "percorso": lambda: (_percorso_dopo if dopo else _percorso)(_dati(d), _compito(d)),
        "scettico": lambda: _scettico(_dati(d), _compito(d)),
        "redazione": lambda: _redazione(_dati(d), _compito(d)),
    }[d.agente]()


def _requisiti(dati: dict[str, str]) -> dict[str, Any]:
    testo = dati["job_description"]
    lingua = "it" if len(_ITALIANO.findall(testo)) > 5 else "en"
    requisiti, rifiutati = [], []
    secondario = False
    for riga in testo.splitlines():
        if _SECONDARIO.search(riga) and not _VOCE.match(riga):
            secondario = True
        voce = _VOCE.match(riga)
        if not voce or len(requisiti) == 10:
            continue
        frase = voce.group(1).strip()
        if motivo := motivo_rifiuto(frase, lingua):
            rifiutati.append({"testo": frase, "motivo": motivo})
            continue
        termini = _glossa(frase)
        indispensabili = sum(r["tipo"] == "indispensabile" for r in requisiti)
        requisiti.append({
            "testo": frase.rstrip(".;"), "citazione": frase,
            "tipo": "secondario" if secondario or _SECONDARIO.search(frase)
            or indispensabili == 6 else "indispensabile",
            "verificabile": bool(termini),
            "perche_no": "" if termini else (
                "Papers and theses do not show this." if lingua == "en"
                else "Paper e tesi non lo mostrano."
            ),
            "termini": termini, "contesto": CONTESTO if termini else [],
        })
    vaga = not any(r["verificabile"] for r in requisiti)
    return {
        "lingua": lingua, "vaga": vaga and not requisiti,
        "cosa_manca": "The technical skills the role needs, one per line." if vaga else "",
        "requisiti": requisiti, "rifiutati": rifiutati,
    }


def _frase_con(testo: str, termini: list[str]) -> str:
    """La prima frase che contiene un termine, copiata alla lettera."""
    for frase in re.split(r"(?<=[.!?])\s+", testo):
        if termini_presenti(termini, frase):
            return frase[:300]
    return ""


def _lettura(dati: dict[str, Any], compito: dict[str, Any]) -> dict[str, Any]:
    estratti = []
    for x in dati["lavori"]:
        for r in compito["requisiti"]:
            if frase := _frase_con(x["testo"], _glossa(r["testo"])):
                estratti.append({"lavoro": x["id"], "requisito": r["id"], "estratto": frase})
    return {"estratti": estratti}


def _scrematura(dati: dict[str, Any], compito: dict[str, Any]) -> dict[str, Any]:
    profili = []
    for p in dati["profili"]:
        coperti = {e["requisito"] for e in p["prove"]}
        profili.append({
            "persona": p["id"], "al_centro": bool(coperti),
            "requisiti": [
                {"requisito": r["id"], "pertinenza": "diretta" if r["id"] in coperti else "no"}
                for r in compito["requisiti"]
            ],
            "perche": f"{len(coperti)} of {len(compito['requisiti'])} requirements have evidence.",
        })
    return {"profili": profili}


def _competenza(dati: dict[str, Any], compito: dict[str, Any]) -> dict[str, Any]:
    esiti = []
    for r in compito["requisiti"]:
        prove, principale = [], False
        for x in dati["lavori"]:
            if frase := _frase_con(x["riassunto"], _glossa(r["testo"])):
                prove.append({"lavoro": x["id"], "estratto": frase})
                principale |= x["firma"] != "altro"
        esito = "non_trovato" if not prove else "dimostrato" if principale else "parziale"
        esiti.append({
            "requisito": r["id"], "esito": esito, "prove": prove[:2],
            "motivo": "No public evidence shows it." if not prove
            else "The quoted sentence shows it directly.",
        })
    return {"esiti": esiti}


def _competenza_dopo(dati: dict[str, Any], compito: dict[str, Any]) -> dict[str, Any]:
    nuove: dict[str, list[dict[str, str]]] = {}
    for p in compito["prove_nuove"]:
        nuove.setdefault(p["requisito"], []).append(
            {"lavoro": p["lavoro"], "estratto": p["estratto"]}
        )
    prime = _competenza(dati, compito)["esiti"]
    prove = {e["requisito"]: e["prove"] for e in prime}
    contestati = {o["requisito"] for o in compito["obiezioni"]}
    return {
        "risposte": [
            {
                "obiezione": o["id"], "azione": "corregge",
                "testo": "The evidence covers a single case, so the outcome is partial.",
                "esito": "parziale", "prove": prove[o["requisito"]],
            }
            for o in compito["obiezioni"]
        ],
        "revisioni": [
            {"requisito": r, "esito": "dimostrato", "prove": p[:2],
             "motivo": "New evidence from the full text shows it."}
            for r, p in nuove.items() if r not in contestati
        ],
    }


def _percorso(dati: dict[str, Any], compito: dict[str, Any]) -> dict[str, Any]:
    ultimo = dati["storia"][0]
    ente = (ultimo["enti"] or ["unknown institution"])[0]
    tesi = next((x for x in dati["storia"] if x["tipo"] == "tesi"), None)
    in_corso = bool(tesi and tesi["in_corso"])
    fase = "dottorato_in_corso" if in_corso else "post_dottorato" if tesi else "non_chiara"
    testo = (
        "PhD in progress." if in_corso
        else f"PhD thesis defended in {tesi['data'][:4]}, then research." if tesi
        else "The public record does not state a role."
    )
    citato = (tesi or ultimo)["id"]
    return {
        "ruolo": f"Works at {ente} as of {ultimo['data'][:4]}; the role is not stated.",
        "ruolo_lavori": [ultimo["id"]], "fase": fase, "fase_testo": testo,
        "fase_lavori": [citato], "vuoti": [],
    }


def _percorso_dopo(dati: dict[str, Any], compito: dict[str, Any]) -> dict[str, Any]:
    return {
        "risposte": [
            {
                "obiezione": o["id"], "azione": "difende",
                "testo": "Institution, co-authors and dates are consistent with one person.",
                "lavori": [dati["storia"][0]["id"]], "nuovo_testo": "", "nuova_fase": None,
            }
            for o in compito["obiezioni"]
        ]
    }


def _scettico(dati: dict[str, Any], compito: dict[str, Any]) -> dict[str, Any]:
    """Contesta ciò che si regge solo su una prova "preliminary"; chiede ciò che manca."""
    esiti = {e["requisito"]: e for e in compito["esiti_attuali"]}
    requisiti = {r["id"]: r for r in compito["requisiti"]}
    primo = compito["scambio"] == 1
    pareri, obiezioni, richieste = [], [], []
    for oggetto in compito["pareri_richiesti_su"]:
        if oggetto == "identita":
            pareri.append({"oggetto": oggetto, "valore": "confermo",
                           "motivo": "Institutions, co-authors and dates fit one person."})
            continue
        e = esiti[oggetto]
        deboli = e["prove"] and all("preliminary" in p["estratto"].lower() for p in e["prove"])
        if e["esito"] == "dimostrato" and deboli and primo:
            motivo = "The validation is preliminary and covers a single case."
            pareri.append({"oggetto": oggetto, "valore": "contesto", "motivo": motivo})
            obiezioni.append({"oggetto": oggetto, "motivo": motivo, "esito_proposto": "parziale"})
        elif e["esito"] == "non_trovato":
            pareri.append({"oggetto": oggetto, "valore": "non_posso_stabilirlo",
                           "motivo": "The abstracts do not mention it."})
            if primo and len(richieste) < 3:
                richieste.append({
                    "fonte": "paper", "requisito": oggetto, "cosa": "A statement in the full text.",
                    "termini": [*_glossa(requisiti[oggetto]["testo"])[:3], "GPU"],
                })
        else:
            pareri.append({"oggetto": oggetto, "valore": "confermo",
                           "motivo": "The quoted sentence supports the outcome."})
    return {
        "pareri": pareri, "obiezioni": obiezioni, "richieste": richieste,
        "chiusure": [
            {"obiezione": o["id"], "risolta": o["risposta"] != "nessuna risposta",
             "motivo": "The answer addresses the point."
             if o["risposta"] != "nessuna risposta" else "No answer was given."}
            for o in compito["obiezioni_da_chiudere"]
        ],
    }


def _redazione(dati: dict[str, Any], compito: dict[str, Any]) -> dict[str, Any]:
    prove = dati["prove"]
    diverse = list({p["requisito"]: p for p in reversed(prove)}.values())[::-1]
    scelte = (diverse * 2)[:2]
    italiano = compito["lingua"] == "italiano"
    inizio = "Il lavoro lo mostra:" if italiano else "Published work shows it:"
    return {
        "perche_lei": [
            {"testo": f"{inizio} {' '.join(p['estratto'].split()[:18])}", "prova": p["id"]}
            for p in scelte
        ],
        "da_citare": {
            "prova": compito["da_citare_tra"][0],
            "motivo": "È il lavoro più vicino al ruolo." if italiano
            else "It is the work closest to the role.",
        },
    }
