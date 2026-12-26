"""Il dossier in Markdown: si legge senza il prodotto e si apre ovunque."""

import re
from typing import Any

TESTI: dict[str, dict[str, str]] = {
    "it": {
        "titolo": "Dossier", "creato": "Creato il", "requisiti": "Requisiti confermati",
        "indispensabile": "Indispensabile", "secondario": "Secondario",
        "non_verificabile": "non verificabile", "limiti": "Limiti", "confronto": "Confronto",
        "persona": "Persona", "posto": "Posto", "pari": "pari", "fase": "Fase di carriera",
        "perche": "Perché lei", "requisito": "Requisito", "tipo": "Tipo", "esito": "Esito",
        "paper": "Paper", "tesi": "Tesi", "scettico": "Scettico", "ingresso": "Ingresso",
        "dubbi": "Dubbi dello scettico", "nessun_dubbio": "Nessuna obiezione.",
        "da_stabilire": "Punti che non si sono potuti stabilire",
        "unione": "Unione dei profili", "mobilita": "Indizi di mobilità",
        "citare": "Lavoro da citare", "prove": "Prove", "letta": "letta il",
        "nessuno": "Nessuna persona in questo dossier.", "risposta": "Risposta",
        "dimostrato": "Dimostrato", "parziale": "Parziale", "non_trovato": "Non trovato",
        "trovato": "Trovato", "errore": "Errore della fonte", "non_cercato": "Non cercato",
        "confermo": "Confermo", "contesto": "Contesto",
        "non_posso_stabilirlo": "Non posso stabilirlo", "non_richiesto": "Non riesaminato",
        "ruolo": "Ruolo", "identita": "Identità",
        "aperta": "aperto", "risolta": "risolto",
    },
    "en": {
        "titolo": "Dossier", "creato": "Created on", "requisiti": "Confirmed requirements",
        "indispensabile": "Essential", "secondario": "Secondary",
        "non_verificabile": "not verifiable", "limiti": "Limits", "confronto": "Comparison",
        "persona": "Person", "posto": "Rank", "pari": "tied", "fase": "Career stage",
        "perche": "Why them", "requisito": "Requirement", "tipo": "Type", "esito": "Outcome",
        "paper": "Papers", "tesi": "Theses", "scettico": "Skeptic", "ingresso": "Entry",
        "dubbi": "Skeptic's doubts", "nessun_dubbio": "No objections.",
        "da_stabilire": "Points that could not be established",
        "unione": "Profile match", "mobilita": "Mobility signals",
        "citare": "Work to mention", "prove": "Evidence", "letta": "read on",
        "nessuno": "Nobody is in this dossier.", "risposta": "Answer",
        "dimostrato": "Demonstrated", "parziale": "Partial", "non_trovato": "Not found",
        "trovato": "Found", "errore": "Source error", "non_cercato": "Not searched",
        "confermo": "Confirmed", "contesto": "Contested",
        "non_posso_stabilirlo": "Cannot establish", "non_richiesto": "Not reviewed",
        "ruolo": "Role", "identita": "Identity",
        "aperta": "open", "risolta": "settled",
    },
}


def _cella(testo: str) -> str:
    return re.sub(r"\s+", " ", testo).replace("|", "\\|")


def _esito(r: dict[str, Any], t: dict[str, str]) -> str:
    return t[r["esito"]] if r["esito"] else f"- ({t[r['motivo_mancante'] or 'non_cercato']})"


def markdown(d: dict[str, Any]) -> str:
    t = TESTI.get(d["lingua"], TESTI["en"])
    righe = [f"# {t['titolo']}: {d['titolo']}", "", f"{t['creato']} {d['creato'][:10]}", "",
             f"## {t['requisiti']}", ""]
    for r in d["requisiti"]:
        nota = "" if r["verificabile"] else f" ({t['non_verificabile']}: {r['perche_no']})"
        righe.append(f"- **{t[r['tipo']]}.** {r['testo']}{nota}")
    righe += ["", f"## {t['limiti']}", "", *(f"- {x}" for x in d["limiti"]), ""]
    if not d["persone"]:
        return "\n".join([*righe, t["nessuno"], ""])
    righe += _confronto(d, t)
    for p in d["persone"]:
        righe += _scheda(p, t)
    return "\n".join(righe)


def _confronto(d: dict[str, Any], t: dict[str, str]) -> list[str]:
    essenziali = [r["testo"] for r in d["persone"][0]["requisiti"]]
    righe = [
        f"## {t['confronto']}", "",
        "| " + " | ".join([t["posto"], t["persona"], *map(_cella, essenziali)]) + " |",
        "|" + "---|" * (len(essenziali) + 2),
    ]
    for p in d["persone"]:
        posto = f"{p['posto']}" + (f" ({t['pari']})" if p["pari"] else "")
        righe.append("| " + " | ".join(
            [posto, _cella(p["nome"]), *(_esito(r, t) for r in p["requisiti"])]) + " |")
    return [*righe, ""]


def _ente(e: dict[str, Any]) -> str:
    return e["nome"] + (f" ({e['paese']})" if e.get("paese") else "")


def _scheda(p: dict[str, Any], t: dict[str, str]) -> list[str]:
    nomi = {x["id"]: x["etichetta"] for x in p["prove"]}

    def rif(ids: list[str]) -> str:
        return " ".join(f"[{e}]" for e in dict.fromkeys(nomi[i] for i in ids))

    ente = _ente(p["enti"][0]) if p["enti"] else ""
    righe = [f"## {p['posto']}. {p['nome']}", ""]
    if p["unione"]["esito"] == "probabile":
        righe += [f"> {p['unione']['testo']}", ""]
    if p["ruolo"]:
        righe += [f"{p['ruolo']['testo']} {rif(p['ruolo']['prove'])}", ""]
    elif ente:
        righe += [ente, ""]
    if p["orcid"]:
        righe += [p["orcid"], ""]
    if p["fase"]:
        righe += [f"**{t['fase']}:** {p['fase']['testo']} {rif(p['fase']['prove'])}", ""]
    if p["perche_lei"]:
        testo = " ".join(f"{x['testo']} {rif(x['prove'])}" for x in p["perche_lei"])
        righe += [f"**{t['perche']}:** {testo}", ""]
    righe += [
        "| " + " | ".join(t[k] for k in ("requisito", "tipo", "esito", "paper", "tesi",
                                         "scettico")) + " |", "|---|---|---|---|---|---|",
    ]
    for r in p["requisiti"]:
        parere = t[r["scettico"]["valore"]] if r["scettico"] else t["non_richiesto"]
        righe.append("| " + " | ".join([
            _cella(r["testo"]), t[r["tipo"]], f"{_esito(r, t)} {rif(r['prove'])}".strip(),
            t[r["fonti"]["paper"]], t[r["fonti"]["tesi"]], parere,
        ]) + " |")
    incerti = sum(
        x is not None and x["valore"] == "non_posso_stabilirlo"
        for x in [p["identita"], *(r["scettico"] for r in p["requisiti"])]
    )
    righe += ["", f"**{t['ingresso']}:** {p['ingresso']}", "", f"**{t['dubbi']}:**"
              + ("" if p["dubbi"] else f" {t['nessun_dubbio']}")
              + (f" {t['da_stabilire']}: {incerti}." if incerti and not p["dubbi"] else ""), ""]
    for x in p["dubbi"]:
        risposta = x["risposta"]["testo"] if x["risposta"] else x["senza_risposta"]
        su = x["requisito"] or t.get(x["oggetto"], x["oggetto"])
        righe.append(f"- ({t[x['stato']]}) {su}: {x['motivo']} "
                     f"{t['risposta']}: {risposta}")
    righe += [""] if p["dubbi"] else []
    righe += [f"**{t['unione']}:** {p['unione']['testo']} {' '.join(p['unione']['note'])}", ""]
    indizi = " ".join(f"{x['testo']} {rif(x['prove'])}" for x in p["mobilita"])
    righe += [f"**{t['mobilita']}:** {indizi or p['nessuna_mobilita']}", ""]
    if c := p["da_citare"]:
        righe += [f"**{t['citare']}:** \"{c['titolo']}\" ({c['data']}). {c['testo']} "
                  f"{rif(c['prove'])}", ""]
    righe += [f"**{t['prove']}**", ""]
    # Lo stesso lavoro letto da due indirizzi (scheda e testo completo) ha due righe.
    visti: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for x in p["prove"]:
        chiave = (x["etichetta"], x["url"], x["data_lettura"])
        visti.setdefault(chiave, []).append(x)
    for (etichetta, _, _), prove in visti.items():
        x = prove[0]
        estratti = " ".join(f'"{e}"' for e in dict.fromkeys(q["estratto"] for q in prove))
        righe.append(f"- **[{etichetta}]** {x['titolo']}, {x['data_fonte']}, {t['letta']} "
                     f"{x['data_lettura']}. {estratti} {x['url']}")
    return [*righe, ""]
