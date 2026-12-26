"""La demo che si guarda: le stesse risposte di `copione`, con qualche obiezione in più, così si
vedono anche gli scambi fra agenti. È un copione, e l'interfaccia lo dichiara sempre."""

from typing import Any

from app.finto.copione import _competenza, _compito, _dati, rispondi
from app.llm.trasporti import Domanda

UNA_SOLA = "Only one publication supports this. Is it this person's own work or the group's?"
STESSA = "The thesis and the papers are linked by name and institution only."


def recita(d: Domanda) -> Any:
    risposta = rispondi(d)
    if d.agente == "scettico" and d.giro == "1":
        _obietta(risposta, _dati(d))
    elif d.agente == "competenza" and d.giro.startswith("dopo"):
        _difendi(risposta, _dati(d), _compito(d))
    return risposta


def _obietta(r: dict[str, Any], dati: dict[str, Any]) -> None:
    pareri = {p["oggetto"]: p for p in r["pareri"]}
    deboli = [
        e["requisito"] for e in dati["esiti_attuali"]
        if e["esito"] == "dimostrato" and len({p["lavoro"] for p in e["prove"]}) == 1
        and pareri.get(e["requisito"], {}).get("valore") == "confermo"
    ]
    if deboli and len(r["obiezioni"]) < 2:
        pareri[deboli[0]].update(valore="contesto", motivo=UNA_SOLA)
        r["obiezioni"].append(
            {"oggetto": deboli[0], "motivo": UNA_SOLA, "esito_proposto": "parziale"}
        )
    if any(u["esito"] == "probabile" for u in dati["identita"]["unioni"]):
        pareri["identita"].update(valore="contesto", motivo=STESSA)
        r["obiezioni"].append({"oggetto": "identita", "motivo": STESSA, "esito_proposto": None})


def _difendi(r: dict[str, Any], dati: dict[str, Any], compito: dict[str, Any]) -> None:
    """Una prima firma con altri lavori difende l'esito; altrimenti resta la correzione."""
    firme = {x["id"]: x["firma"] for x in dati["lavori"]}
    esiti = {e["requisito"]: e["esito"] for e in compito["esiti_attuali"]}
    prime = {e["requisito"]: e["prove"] for e in _competenza(dati, compito)["esiti"]}
    di_quale = {o["id"]: o for o in compito["obiezioni"]}
    for x in r["risposte"]:
        o = di_quale[x["obiezione"]]
        prove = [p for p in prime[o["requisito"]] if firme.get(p["lavoro"]) == "primo"]
        solida = bool(prove) and len(firme) > 2 and esiti[o["requisito"]] == "dimostrato"
        if o["motivo"] == UNA_SOLA and solida:
            x.update(azione="difende", esito="dimostrato", prove=prove,
                     testo="First author of the quoted work, with other works on the same subject.")
