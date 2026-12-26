"""Compone il dossier dai dati salvati (contratto, sezione 5). Un'affermazione senza prova non
si scrive: qui non c'è nessun modello."""

import json
from collections import Counter
from typing import Any

from app.agenti import redazione
from app.agenti.base import Strumenti, lingua_di
from app.agenti.esame import sciogli_rimandi
from app.agenti.giudizio import Esame, leggi_esame
from app.agenti.percorso import data_leggibile
from app.agenti.unione import tesi_possibili
from app.db import adesso
from app.frasi import frase
from app.modelli import (
    FONTI,
    Lavoro,
    Persona,
    Prova,
    Requisito,
    Richiesta,
    StatoRequisito,
    Turno,
    Unione,
)
from app.regole.ingresso import ordina

ARCHIVI = {"openalex": "OpenAlex", "hal": "HAL", "theses_fr": "theses.fr"}


async def componi(s: Strumenti, ricerca_id: str) -> dict[str, Any]:
    """Scrive il dossier e lo salva. Vale anche per una ricerca interrotta."""
    ricerca = await s.db.ricerca(ricerca_id)
    assert ricerca is not None
    lingua = ricerca["lingua"]
    persone = await s.db.leggi(Persona, ricerca_id)
    esami = {
        p.id: await leggi_esame(s, ricerca_id, p.id)
        for p in persone if p.stato in ("valida", "non_valida")
    }
    valide = [e.valutazione for e in esami.values() if e.persona.stato == "valida"]
    in_ordine = ordina([v for v in valide if v])[
        : s.config.limiti["valide"]["massimo_nel_dossier"]
    ]
    ids = [v.persona_id for _, v in in_ordine]
    await redazione.scrivi(s, ricerca_id, ids, lingua)
    schede = []
    for posto, v in in_ordine:
        esame = await leggi_esame(s, ricerca_id, v.persona_id)
        pari = sum(p == posto for p, _ in in_ordine) > 1
        schede.append(await _scheda(s, esame, posto, pari, lingua))
    requisiti = sorted(await s.db.leggi(Requisito, ricerca_id), key=lambda r: r.ordine)
    dossier = {
        "ricerca_id": ricerca_id,
        "creato": adesso(),
        "lingua": lingua,
        "titolo": ricerca["titolo"],
        "modo": ricerca["modo"],
        "requisiti": [
            {
                "id": r.id, "testo": r.testo, "tipo": r.tipo, "verificabile": r.verificabile,
                "perche_no": r.perche_no,
            }
            for r in requisiti if not r.rifiutato
        ],
        "fonti": await _fonti(s, ricerca_id, ricerca),
        "limiti": await _limiti(s, ricerca, persone, esami, requisiti, len(schede), lingua),
        "numeri": _numeri(persone, esami, ricerca),
        "persone": schede,
        "parziale": await _parziale(s, ricerca),
        "escluse_dopo_esame": _escluse(esami),
        "spesa": await s.registro.riepilogo(ricerca_id),
    }
    async with s.db.transazione() as conn:
        await conn.execute(
            "INSERT OR REPLACE INTO dossier VALUES(?,?,?)",
            (ricerca_id, dossier["creato"], json.dumps(dossier, ensure_ascii=False)),
        )
    return dossier


async def _parziale(s: Strumenti, ricerca: dict[str, Any]) -> list[str]:
    """Perché manca una parte del lavoro previsto. Vuoto se è arrivato in fondo."""
    rid, motivi = ricerca["id"], []
    if ricerca["fermata"]:
        motivi.append("fermata")
    turni = [t for t in await s.db.leggi(Turno, rid) if t.stato == "non_svolto"]
    tetti = {str(t.motivo) for t in turni if t.motivo in ("tetto_ricerca", "tetto_giorno")}
    motivi += sorted(tetti)
    stati = await s.db.leggi(StatoRequisito, rid)
    for fonte in FONTI:
        suoi = [x for x in stati if x.fonte == fonte]
        if suoi and all(x.stato in ("errore", "non_cercato") for x in suoi):
            motivi.append(f"fonte_{fonte}")
    if any(t.persona_id and t.motivo not in ("fermata", *tetti) for t in turni):
        motivi.append("esami")
    return motivi


def motivi_parziale(d: dict[str, Any], fermata: bool) -> list[str]:
    """I dossier scritti prima di questo campo lo dicono solo nei limiti."""
    if "parziale" in d:
        return d["parziale"]
    detto = any(x.startswith(("Partial dossier", "Dossier parziale")) for x in d["limiti"])
    return ["fermata"] if fermata or detto else []


async def scheda_in_corso(s: Strumenti, ricerca_id: str, persona_id: str) -> dict[str, Any]:
    """La stessa scheda del dossier, con ciò che si sa in questo momento."""
    esame = await leggi_esame(s, ricerca_id, persona_id)
    lingua = await lingua_di(s, ricerca_id)
    return await _scheda(s, esame, esame.persona.ordine or 0, False, lingua)


def _numeri(
    persone: list[Persona], esami: dict[str, Esame], ricerca: dict[str, Any]
) -> dict[str, int]:
    letti = [ricerca["dati"].get(f"lettura_{f}", {}).get("lavori", 0) for f in FONTI]
    return {
        "persone_trovate": len(persone),
        "lavori_letti": sum(letti),
        "in_lista": sum(p.stato in ("in_lista", "valida", "non_valida") for p in persone),
        "esaminate": sum(e.turno_non_svolto() is None for e in esami.values()),
        "valide": sum(p.stato == "valida" for p in persone),
    }


def _escluse(esami: dict[str, Esame]) -> list[dict[str, Any]]:
    """Senza nomi: chi non supera la soglia non deve essere esposto nel dossier."""
    conta = Counter(e.persona.motivo for e in esami.values() if e.persona.stato == "non_valida")
    return [{"motivo": m, "persone": n} for m, n in conta.most_common()]


async def _fonti(
    s: Strumenti, ricerca_id: str, ricerca: dict[str, Any]
) -> dict[str, Any]:
    stati = await s.db.leggi(StatoRequisito, ricerca_id)
    return {
        "stati": {
            r: {x.fonte: {"stato": x.stato, "motivo": x.motivo, "lavori": x.lavori}
                for x in stati if x.requisito_id == r}
            for r in sorted({x.requisito_id for x in stati})
        },
        "archivi": {"paper": ["OpenAlex"], "tesi": ["OpenAlex", "HAL", "theses.fr"]},
        "guasti": [ARCHIVI[a] for a in ricerca["dati"].get("archivi_guasti", [])],
        "giudizio": ricerca["dati"].get("fonti", {}).get("giudizio", "sconosciuto"),
    }


async def _limiti(
    s: Strumenti, ricerca: dict[str, Any], persone: list[Persona], esami: dict[str, Esame],
    requisiti: list[Requisito], nel_dossier: int, lingua: str,
) -> list[str]:
    limiti: list[str] = []

    def aggiungi(chiave: str, **valori: Any) -> None:
        limiti.append(frase(chiave, lingua, **valori))

    fermata = ricerca["dati"].get("arresto") or ("fermata" if ricerca["fermata"] else "")
    if fermata:
        aggiungi("limite_parziale", perche=frase(fermata, lingua))
    svolti = [e for e in esami.values() if e.turno_non_svolto() is None]
    if nel_dossier == 0 and esami:
        motivi = Counter(e.persona.motivo for e in esami.values() if e.persona.motivo)
        aggiungi("nessuno", n=len(svolti), perche=motivi.most_common(1)[0][0] if motivi else "")
    elif nel_dossier < s.config.limiti["valide"]["minimo_per_fermarsi"]:
        aggiungi("pochi", n=nel_dossier, m=len(svolti))
    non_verificabili = [r.testo for r in requisiti if not r.verificabile and not r.rifiutato]
    if non_verificabili:
        aggiungi("limite_non_verificabili", elenco="; ".join(non_verificabili))
    giudizio = ricerca["dati"].get("fonti", {}).get("giudizio", "sconosciuto")
    if giudizio != "adatte":
        aggiungi(f"limite_{giudizio}")
    if guasti := ricerca["dati"].get("archivi_guasti"):
        aggiungi("limite_copertura", archivi=", ".join(ARCHIVI[a] for a in guasti))
    stati = await s.db.leggi(StatoRequisito, ricerca["id"])
    for fonte in FONTI:
        mancanti = [x for x in stati if x.fonte == fonte and x.stato in ("errore", "non_cercato")]
        if mancanti:
            perche = Counter(x.stato for x in mancanti).most_common(1)[0][0]
            motivo = next((x.motivo for x in mancanti if x.motivo), "")
            codice = motivo if motivo.startswith("tetto") or motivo == "fermata" else "errore"
            if perche == "non_cercato" and codice == "errore":
                codice = "interrotto"
            aggiungi("limite_fonte", fonte=fonte if lingua == "it" else
                     {"paper": "papers", "tesi": "theses"}[fonte],
                     n=len(mancanti), perche=frase(codice, lingua))
    mai_iniziate = [p for p in persone if p.stato == "in_lista"]
    if mai_iniziate:
        motivo = fermata or ricerca["dati"].get("motivo_fine_gruppo") or "limite_abbastanza"
        aggiungi("limite_non_esaminate", n=len(mai_iniziate), perche=frase(motivo, lingua))
    a_meta = Counter(
        (t.motivo or "interrotto") for e in esami.values() if (t := e.turno_non_svolto())
    )
    for motivo, n in a_meta.most_common():
        aggiungi("limite_non_esaminate", n=n, perche=frase(motivo, lingua))
    aggiungi("limite_pubblicazioni")
    aggiungi("limite_testo_completo")
    return limiti


async def _scheda(
    s: Strumenti, esame: Esame, posto: int, pari: bool, lingua: str
) -> dict[str, Any]:
    p = esame.persona
    lavori = {x.id: x for x in await s.db.leggi_molti(Lavoro, p.ricerca_id, p.firme)}
    etichette = _Etichette(lavori)
    richieste = await s.db.leggi(Richiesta, p.ricerca_id, persona_id=p.id)
    pareri = esame.ultimi_pareri()

    def voce(tipo: str) -> list[dict[str, Any]]:
        trovate = [
            a for a in esame.affermazioni if a.tipo == tipo and a.stato != "ritirata"
        ]
        return [
            {
                "testo": a.testo, "valore": a.valore, "stato": a.stato,
                "prove": [etichette.usa(esame.prove[i]) for i in a.prove if i in esame.prove],
            }
            for a in sorted(trovate, key=lambda a: (a.valore, a.id)) if a.prove
        ]

    # "perché lei" e percorso prima: così le etichette seguono l'ordine di lettura.
    ruolo, fase, perche = voce("ruolo"), voce("fase"), voce("perche_lei")
    righe = []
    for r in esame.requisiti:
        a, finale = esame.esito_di(r.id), esame.finali[r.id]
        parere = pareri.get(r.id)
        righe.append(
            {
                "requisito_id": r.id, "testo": r.testo, "tipo": r.tipo, "esito": finale.esito,
                "motivo_mancante": finale.motivo_mancante, "motivo": a.testo if a else "",
                "abbassato": finale.abbassato,
                "nota": frase("esito_abbassato", lingua) if finale.abbassato else "",
                "prove": [etichette.usa(esame.prove[i]) for i in (a.prove if a else [])
                          if i in esame.prove],
                "fonti": esame.stati[r.id],
                "scettico": {"valore": parere.valore, "motivo": parere.motivo}
                if parere else None,
            }
        )
    v = esame.valutazione
    assert v is not None
    da_citare = voce("da_citare")
    if da_citare:
        citato = lavori[da_citare[0]["valore"]]
        da_citare[0] |= {
            "titolo": citato.titolo, "data": data_leggibile(citato.data), "url": citato.url,
        }
    mobilita = voce("mobilita")
    basi = {
        esame.prove[i].lavoro_id for r in esame.requisiti
        if r.tipo == "indispensabile" and esame.finali[r.id].esito == "dimostrato"
        and (a := esame.esito_di(r.id)) for i in a.prove if i in esame.prove
    }
    ingresso = frase("ingresso", lingua, n=v.dimostrati, m=len(v.indispensabili))
    if len(basi) == 1 and v.dimostrati > 1:
        ingresso += " " + frase("una_sola_fonte", lingua)
    unione = _unione(await s.db.leggi(Unione, p.ricerca_id, persona_id=p.id), p, lavori, lingua)
    for x in await tesi_possibili(s, p):
        enti = ", ".join(e.nome for e in x.autori[0].enti[:1] if e.nome)
        unione["note"].append(frase(
            "tesi_possibile", lingua, titolo=x.titolo, anno=x.data[:4],
            ente=f", {enti}" if enti else "", url=x.url,
        ))
    scheda = {
        "id": p.id, "nome": p.nome, "posto": posto, "pari": pari,
        "orcid": f"https://orcid.org/{p.orcid}" if p.orcid else "",
        "enti": [e.model_dump() for e in p.enti[:3]],
        "ruolo": ruolo[0] if ruolo else None,
        "fase": fase[0] if fase else None,
        "perche_lei": perche,
        "requisiti": righe,
        "ingresso": ingresso,
        "identita": {"valore": pareri["identita"].valore, "motivo": pareri["identita"].motivo}
        if "identita" in pareri else None,
        "dubbi": _dubbi(esame, etichette, lingua),
        "richieste": [
            {"fonte": q.fonte, "cosa": q.cosa, "stato": q.stato, "requisito_id": q.requisito_id}
            for q in richieste
        ],
        "unione": unione,
        "mobilita": mobilita,
        "nessuna_mobilita": "" if mobilita else frase("nessun_indizio", lingua),
        "da_citare": da_citare[0] if da_citare else None,
    }
    scheda = sciogli_rimandi(scheda, etichette.nomi, lavori)
    scheda["prove"] = etichette.elenco()
    return scheda


class _Etichette:
    """[P1], [T1]: una per lavoro, come nell'esempio del contratto."""

    def __init__(self, lavori: dict[str, Lavoro]) -> None:
        self._lavori = lavori
        self._nomi: dict[str, str] = {}
        self._prove: dict[str, dict[str, Any]] = {}

    @property
    def nomi(self) -> dict[str, str]:
        return self._nomi

    def usa(self, prova: Prova) -> str:
        lavoro = self._lavori[prova.lavoro_id]
        if prova.lavoro_id not in self._nomi:
            lettera = "T" if lavoro.fonte == "tesi" else "P"
            n = sum(x.startswith(lettera) for x in self._nomi.values()) + 1
            self._nomi[prova.lavoro_id] = f"{lettera}{n}"
        nome = self._nomi[prova.lavoro_id]
        if prova.id not in self._prove:
            self._prove[prova.id] = {
                "id": prova.id, "etichetta": nome, "tipo": lavoro.fonte,
                "titolo": lavoro.titolo, "in_corso": lavoro.in_corso,
                "estratto": prova.estratto, "campo": prova.campo, "url": prova.url,
                "data_fonte": data_leggibile(prova.data_fonte),
                "data_lettura": prova.data_lettura[:10], "posizione": prova.posizione,
            }
        return prova.id

    def elenco(self) -> list[dict[str, Any]]:
        return sorted(
            self._prove.values(), key=lambda p: (p["etichetta"][0], int(p["etichetta"][1:]))
        )


def _dubbi(esame: Esame, etichette: _Etichette, lingua: str) -> list[dict[str, Any]]:
    """Le obiezioni con la risposta e come sono finite: aperte prima."""
    per_affermazione = {a.id: a for a in esame.affermazioni}
    testi = {r.id: r.testo for r in esame.requisiti}
    motivi = {
        t.giro: t.motivo for t in esame.turni
        if t.stato == "non_svolto" and t.giro.startswith("dopo")
    }
    dubbi = []
    for o in sorted(esame.obiezioni, key=lambda o: (o.stato != "aperta", o.scambio, o.id)):
        a = per_affermazione.get(o.oggetto)
        dubbi.append(
            {
                "oggetto": "identita" if o.oggetto == "identita" else (a.tipo if a else ""),
                "requisito": testi.get(a.requisito_id or "", "") if a else "",
                "motivo": o.motivo, "stato": o.stato, "chiusura": o.chiusura,
                "risposta": {
                    "azione": o.risposta.azione, "testo": o.risposta.testo,
                    "prove": [etichette.usa(esame.prove[i]) for i in o.risposta.prove
                              if i in esame.prove],
                }
                if o.risposta else None,
                "senza_risposta": "" if o.risposta else frase(
                    "senza_risposta", lingua,
                    perche=frase(motivi.get(f"dopo-{o.scambio}") or "interrotto", lingua),
                ),
            }
        )
    return dubbi


def _unione(
    unioni: list[Unione], p: Persona, lavori: dict[str, Lavoro], lingua: str
) -> dict[str, Any]:
    probabili = [u for u in unioni if u.esito == "probabile"]
    certe = [u for u in unioni if u.esito == "certa"]
    dubbie = [u for u in unioni if u.esito == "separati" and u.segnalata]
    note = []
    if dubbie:
        codici = Counter(u.nota for u in dubbie if u.nota)
        perche = " ".join(frase(c, lingua) for c, _ in codici.most_common(2))
        note.append(frase("profili_dubbi", lingua, n=len(dubbie), note=perche))
    if p.lavori_dubbi:
        note.append(frase("lavori_dubbi", lingua, n=len(p.lavori_dubbi)))
        if len(p.lavori_dubbi) >= len(p.firme):
            note.append(frase("profilo_misto", lingua))
    if probabili:
        indizi: dict[str, str] = {}
        for u in probabili:
            for i in u.indizi:
                indizi.setdefault(i.tipo, frase(f"indizio_{i.tipo}", lingua, a=i.a, b=i.b))
        elenco = list(indizi.values())
        congiunzione = " e " if lingua == "it" else " and "
        unito = congiunzione.join(filter(None, [", ".join(elenco[:-1]), elenco[-1]]))
        return {
            "esito": "probabile", "testo": frase("avviso_unione", lingua, indizi=unito),
            "indizi": elenco, "note": note,
        }
    if certe:
        indizio = certe[0].indizi[0]
        testo = (
            frase("unione_certa_orcid", lingua) if indizio.tipo == "orcid"
            else frase("unione_certa_lavoro", lingua, titolo=indizio.b)
        )
        return {"esito": "certa", "testo": testo, "indizi": [], "note": note}
    return {
        "esito": "nessuna", "testo": frase("unione_nessuna", lingua), "indizi": [], "note": note,
    }
