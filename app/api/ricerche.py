"""Ricerche: nuova, conferma, avanzamento, fermata, dossier."""

import json
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from app import esporta, valutazioni
from app.agenti.requisiti import MASSIMO, MASSIMO_INDISPENSABILI
from app.api.accesso import Accesso, sistema
from app.avvio import Sistema
from app.dossier import motivi_parziale
from app.grafo.esecutore import CONCLUSE, GiaInCorso, ServiziAssenti
from app.ids import id_stabile
from app.modelli import Persona, Requisito, StatoRequisito, TipoRequisito, Turno
from app.privacy import Esclusi
from app.regole.ammissibili import motivo_rifiuto

rotte = APIRouter(prefix="/api/ricerche")
Uso = Annotated[Sistema, Depends(sistema)]


class NuovaRicerca(BaseModel):
    titolo: str = Field(min_length=3, max_length=200)
    testo: str = Field(min_length=80, max_length=20_000)
    modo: Literal["demo", "completa"] = "demo"
    dimostrativa: bool | None = None  # vuoto: come il server
    chiave: str = Field(default="", max_length=80)  # lo stesso invio non parte due volte
    anche_se_uguale: bool = False


class RequisitoConfermato(BaseModel):
    id: str = ""  # vuoto se l'ha aggiunto l'utente
    testo: str = Field(min_length=3, max_length=300)
    tipo: TipoRequisito
    termini: list[Annotated[str, Field(max_length=80)]] = Field(default=[], max_length=8)


class Conferma(BaseModel):
    requisiti: list[RequisitoConfermato] = Field(max_length=30)


async def trova(s: Sistema, ricerca_id: str, ruolo: str) -> dict[str, Any]:
    ricerca = await s.strumenti.db.ricerca(ricerca_id)
    # Con la password della demo si vedono solo le ricerche pronte e quelle della demo.
    if ricerca is None or (
        ruolo == "demo" and ricerca["modo"] != "demo" and not ricerca["pronta"]
    ):
        raise HTTPException(404, "This search does not exist.")
    return ricerca


ESITI = {
    "annullata": "annullata", "guasta": "fallita", "non_partita": "non_avviata",
    "senza_fonti": "senza_fonti",
}
SENZA_SERVIZI = (
    "This server has no access to the real models and sources, so real searches cannot run here. "
    "Nothing was simulated in their place."
)


def esito_di(stato: str, parziale: list[str], motivo: str = "") -> str | None:
    """Come è andata a finire. Vuoto se la ricerca è ancora aperta."""
    if stato == "finita":
        return "parziale" if parziale else "completa"
    # Fermata prima di avere qualcosa da leggere: non è vero che le fonti non hanno risposto.
    return "annullata" if motivo == "fermata" else ESITI.get(stato)


def inventata(dati: dict[str, Any]) -> bool:
    """Modelli o fonti finti: ciò che si legge non riguarda persone vere."""
    return bool(dati.get("finta")) or dati.get("modo_fonti") == "finto"


@rotte.get("")
async def elenco(ruolo: Accesso, s: Uso) -> dict[str, Any]:
    righe = await s.strumenti.db.righe(
        "SELECT r.*, json_array_length(d.dati,'$.persone') AS persone, "
        "json_extract(d.dati,'$.numeri') AS numeri, json_extract(d.dati,'$.limiti') AS limiti, "
        "json_extract(d.dati,'$.parziale') AS parziale, "
        "(SELECT json_extract(e.dati,'$.passo') FROM eventi e WHERE e.ricerca_id=r.id "
        " AND e.tipo='passo' ORDER BY e.id DESC LIMIT 1) AS passo, "
        "(SELECT COUNT(*) FROM valutazioni v WHERE v.ricerca_id=r.id AND v.ruolo=?) AS valutate "
        "FROM ricerche r LEFT JOIN dossier d ON d.ricerca_id=r.id "
        "ORDER BY r.pronta DESC, r.creata DESC LIMIT 500", ruolo,
    )
    voci = []
    for r in righe:
        if ruolo == "demo" and r["modo"] != "demo" and not r["pronta"]:
            continue
        numeri, dati = json.loads(r["numeri"] or "{}"), json.loads(r["dati"])
        parziale = motivi_parziale({
            "limiti": json.loads(r["limiti"] or "[]"),
            **({"parziale": json.loads(r["parziale"])} if r["parziale"] else {}),
        }, bool(r["fermata"]))
        voci.append({
            "id": r["id"], "titolo": r["titolo"], "creata": r["creata"], "stato": r["stato"],
            "modo": r["modo"], "pronta": bool(r["pronta"]),
            "nota": dati.get("nota", ""), "finto": inventata(dati),
            "persone": r["persone"], "esaminate": numeri.get("esaminate"),
            "trovate": numeri.get("persone_trovate"),
            "passo": r["passo"] or "requisiti", "finita": r["finita"],
            "confermata": r["confermata"], "valutate": r["valutate"],
            "fermata": bool(r["fermata"]),
            "esito": esito_di(r["stato"], parziale, dati.get("motivo_stop", "")),
        })
    return {"ricerche": voci, "ruolo": ruolo, "finto": s.config.llm_modo == "finto"}


async def impegnato(s: Sistema, finta: bool) -> float:
    """Quanto possono ancora spendere le ricerche in corso.

    Chi aspetta la conferma non impegna nulla: potrebbe non arrivare mai. Il conto si rifà lì.
    """
    totale = 0.0
    strumenti = s.esecutore.strumenti_per(finta)
    if strumenti is None:
        return totale
    for r in await s.strumenti.db.righe(
        "SELECT id, modo FROM ricerche WHERE stato IN ('requisiti','in_corso') "
        "AND COALESCE(json_extract(dati,'$.finta'),0)=?", int(finta),
    ):
        speso = (await strumenti.registro.riepilogo(r["id"]))["speso_usd"]
        totale += max(s.config.limiti["ricerca"][r["modo"]]["usd"] - speso, 0.0)
    return totale


async def _serve_budget(s: Sistema, usd: float, finta: bool) -> None:
    """La demo ha un conto suo: non toglie nulla alle ricerche vere."""
    strumenti = s.esecutore.strumenti_per(finta)
    if strumenti is None:
        raise HTTPException(409, SENZA_SERVIZI)
    if await strumenti.registro.resto_del_giorno() - await impegnato(s, finta) < usd:
        raise HTTPException(
            429,
            "Today's budget is used up or reserved by running searches. New searches open again "
            "tomorrow; finished dossiers stay available.",
        )


@rotte.post("", status_code=201)
async def nuova(corpo: NuovaRicerca, ruolo: Accesso, s: Uso) -> dict[str, str]:
    modo = "demo" if ruolo == "demo" else corpo.modo
    finta = corpo.dimostrativa
    if finta is None:
        finta = s.config.llm_modo == "finto"
    # Un invio ripetuto ritrova la sua ricerca anche se nel frattempo il budget è finito.
    if corpo.chiave and (gia := await s.strumenti.db.riga(
        "SELECT ricerca_id FROM avvii WHERE chiave=?", corpo.chiave
    )):
        return {"id": gia["ricerca_id"]}
    await _serve_budget(s, s.config.limiti["ricerca"][modo]["usd"], finta)
    try:
        return {"id": await s.esecutore.nuova(
            corpo.titolo.strip(), corpo.testo.strip(), modo, finta=finta, chiave=corpo.chiave,
            ripeti=corpo.anche_se_uguale,
        )}
    except GiaInCorso as uguale:
        raise HTTPException(409, {"codice": "gia_in_corso", "id": uguale.ricerca_id}) from None


@rotte.get("/{ricerca_id}")
async def una(ricerca_id: str, ruolo: Accesso, s: Uso) -> dict[str, Any]:
    r = await trova(s, ricerca_id, ruolo)
    db = s.strumenti.db
    requisiti = sorted(await db.leggi(Requisito, ricerca_id), key=lambda q: q.ordine)
    esclusi = await Esclusi.carica(db)
    in_lista = sorted(
        (p for p in await db.leggi(Persona, ricerca_id)
         if p.stato in ("in_lista", "valida", "non_valida") and not esclusi.comprende(p)),
        key=lambda p: (p.ordine is None, p.ordine or 0),
    )
    turni: dict[str, list[dict[str, Any]]] = {}
    generali = []
    for t in sorted(await db.leggi(Turno, ricerca_id), key=lambda t: (t.inizio, t.fine)):
        voce = {"agente": t.agente, "giro": t.giro, "stato": t.stato, "motivo": t.motivo,
                "inizio": t.inizio, "fine": t.fine}
        if t.persona_id:
            turni.setdefault(t.persona_id, []).append(voce)
        else:
            generali.append(voce)
    ultimo = await db.riga("SELECT MAX(id) n FROM eventi WHERE ricerca_id=?", ricerca_id)
    passo = await db.riga(
        "SELECT dati FROM eventi WHERE ricerca_id=? AND tipo='passo' ORDER BY id DESC LIMIT 1",
        ricerca_id,
    )
    scritto = await db.riga(
        "SELECT json_extract(dati,'$.limiti') AS limiti, json_extract(dati,'$.parziale') "
        "AS parziale FROM dossier WHERE ricerca_id=?", ricerca_id,
    )
    parziale = motivi_parziale({
        "limiti": json.loads(scritto["limiti"]),
        **({"parziale": json.loads(scritto["parziale"])} if scritto["parziale"] else {}),
    }, bool(r["fermata"])) if scritto else []
    finta = bool(r["dati"].get("finta"))
    return {
        "esito": esito_di(r["stato"], parziale, r["dati"].get("motivo_stop", "")),
        "parziale": parziale,
        "servizi_assenti": s.esecutore.strumenti_per(finta) is None,
        "modo_fonti": r["dati"].get("modo_fonti", ""),
        "id": r["id"], "titolo": r["titolo"], "testo": r["testo"], "stato": r["stato"],
        "modo": r["modo"], "lingua": r["lingua"], "creata": r["creata"],
        "confermata": r["confermata"], "finita": r["finita"], "fermata": bool(r["fermata"]),
        "passo": json.loads(passo["dati"])["passo"] if passo else "requisiti",
        "motivo_stop": r["dati"].get("motivo_stop", ""),
        "cosa_manca": r["dati"].get("cosa_manca", ""),
        "requisiti": [q.model_dump(exclude={"ricerca_id"}) for q in requisiti],
        "giudizio": r["dati"].get("fonti"),
        "stati": [x.model_dump(exclude={"ricerca_id", "id"})
                  for x in await db.leggi(StatoRequisito, ricerca_id)],
        "archivi_guasti": r["dati"].get("archivi_guasti", []),
        "unione": r["dati"].get("unione"),
        "letture": {f: r["dati"].get(f"lettura_{f}") for f in ("paper", "tesi")},
        "persone": [
            {"id": p.id, "nome": p.nome, "stato": p.stato, "motivo": p.motivo,
             "ordine": p.ordine, "ente": p.enti[0].nome if p.enti else "",
             "turni": turni.get(p.id, [])}
            for p in in_lista
        ],
        "turni": generali,
        "spesa": await s.strumenti.registro.riepilogo(ricerca_id),
        "per_gruppo": s.config.limiti["ricerca"][r["modo"]]["per_gruppo"],
        "ultimo_evento": ultimo["n"] if ultimo and ultimo["n"] else 0,
        "finto": inventata(r["dati"]),
    }


@rotte.post("/{ricerca_id}/conferma")
async def conferma(
    ricerca_id: str, corpo: Conferma, ruolo: Accesso, s: Uso
) -> dict[str, str]:
    r = await trova(s, ricerca_id, ruolo)
    if r["stato"] != "da_confermare":
        raise HTTPException(409, "These requirements were already confirmed.")
    vecchi = {q.id: q for q in await s.strumenti.db.leggi(Requisito, ricerca_id)}
    nuovi, cambiati = _requisiti_confermati(ricerca_id, corpo.requisiti, vecchi, r["lingua"])
    speso = (await s.strumenti.registro.riepilogo(ricerca_id))["speso_usd"]
    await _serve_budget(s, s.config.limiti["ricerca"][r["modo"]]["usd"] - speso,
                        bool(r["dati"].get("finta")))
    if cambiati:
        await s.strumenti.db.aggiorna_ricerca(ricerca_id, dati={"requisiti_cambiati": True})
    if not await s.esecutore.conferma(ricerca_id, nuovi):
        raise HTTPException(409, "These requirements were already confirmed.")
    return {"stato": "in_corso"}


def _requisiti_confermati(
    ricerca_id: str, scelti: list[RequisitoConfermato], vecchi: dict[str, Requisito], lingua: str
) -> tuple[list[Requisito], bool]:
    """Riapplica le regole: la conferma dell'utente non può aggirarle (R4)."""
    errori: list[dict[str, str]] = []
    nuovi: list[Requisito] = []
    contesto = next((q.contesto for q in vecchi.values() if q.contesto), [])
    for n, q in enumerate(scelti):
        testo = q.testo.strip()
        termini = list(dict.fromkeys(t.strip() for t in q.termini if t.strip()))
        if rifiuto := motivo_rifiuto(" ".join([testo, *termini]), "en"):
            errori.append({"requisito": testo, "motivo": rifiuto})
            continue
        vecchio = vecchi.get(q.id)
        if vecchio and vecchio.rifiutato:
            errori.append({"requisito": testo, "motivo": vecchio.motivo_rifiuto})
            continue
        verificabile = bool(termini)
        nuovi.append(Requisito(
            ricerca_id=ricerca_id, id=vecchio.id if vecchio else
            id_stabile("req", ricerca_id, "utente", testo), ordine=n, testo=testo,
            citazione=vecchio.citazione if vecchio else "", tipo=q.tipo,
            verificabile=verificabile,
            perche_no="" if verificabile else (vecchio.perche_no if vecchio else "")
            or ("No search terms." if lingua == "en" else "Nessun termine di ricerca."),
            termini=termini,
            contesto=((vecchio.contesto if vecchio else []) or contesto) if verificabile else [],
        ))
    if len({q.id for q in nuovi}) != len(nuovi):
        errori.append({"requisito": "", "motivo": "The same requirement appears twice."})
    indispensabili = [q for q in nuovi if q.tipo == "indispensabile"]
    if not any(q.verificabile for q in indispensabili):
        errori.append({
            "requisito": "",
            "motivo": "At least one essential requirement must be verifiable in papers or theses. "
            "Add search terms or change a requirement.",
        })
    if len(nuovi) > MASSIMO or len(indispensabili) > MASSIMO_INDISPENSABILI:
        errori.append({
            "requisito": "",
            "motivo": f"Keep at most {MASSIMO} requirements, {MASSIMO_INDISPENSABILI} essential.",
        })
    if errori:
        raise HTTPException(422, {"errori": errori})
    # I rifiutati restano scritti: l'utente deve poter rileggere perché non si usano.
    nuovi += [q for q in vecchi.values() if q.rifiutato]
    prima = {(q.id, q.tipo, tuple(q.termini)) for q in vecchi.values() if q.verificabile}
    dopo = {(q.id, q.tipo, tuple(q.termini)) for q in nuovi if q.verificabile}
    return nuovi, prima != dopo


@rotte.post("/{ricerca_id}/ferma")
async def ferma(ricerca_id: str, ruolo: Accesso, s: Uso) -> dict[str, str]:
    await trova(s, ricerca_id, ruolo)
    return {"stato": await s.esecutore.ferma(ricerca_id)}


@rotte.post("/{ricerca_id}/riprova")
async def riprova(ricerca_id: str, ruolo: Accesso, s: Uso) -> dict[str, str]:
    await trova(s, ricerca_id, ruolo)
    try:
        ripartita = await s.esecutore.riprova(ricerca_id)
    except ServiziAssenti:
        raise HTTPException(409, SENZA_SERVIZI) from None
    if not ripartita:
        raise HTTPException(409, "Only a search that failed can be resumed.")
    return {"stato": "in_corso"}


@rotte.delete("/{ricerca_id}", status_code=204)
async def cancella(ricerca_id: str, ruolo: Accesso, s: Uso) -> None:
    r = await trova(s, ricerca_id, ruolo)
    if ruolo != "team":
        raise HTTPException(403, "Only the team can delete a search.")
    if r["stato"] not in (*CONCLUSE, "da_confermare"):
        raise HTTPException(409, "Stop the search before deleting it.")
    await s.strumenti.db.esegui("DELETE FROM ricerche WHERE id=?", ricerca_id)


async def leggi_dossier(s: Sistema, ricerca_id: str) -> dict[str, Any]:
    """Il dossier salvato, senza chi nel frattempo ha chiesto la rimozione (R28)."""
    db = s.strumenti.db
    riga = await db.riga("SELECT dati FROM dossier WHERE ricerca_id=?", ricerca_id)
    if riga is None:
        raise HTTPException(404, "The dossier is not ready yet.")
    dossier = json.loads(riga["dati"])
    esclusi = await Esclusi.carica(db)
    if esclusi.voci:
        persone = {
            p.id: p for p in await db.leggi_molti(
                Persona, ricerca_id, [x["id"] for x in dossier["persone"]]
            )
        }
        dossier["persone"] = [
            x for x in dossier["persone"]
            if x["id"] in persone and not esclusi.comprende(persone[x["id"]])
        ]
    return dossier


@rotte.get("/{ricerca_id}/dossier")
async def dossier(ricerca_id: str, ruolo: Accesso, s: Uso) -> dict[str, Any]:
    await trova(s, ricerca_id, ruolo)
    return await leggi_dossier(s, ricerca_id)


@rotte.get("/{ricerca_id}/dossier.md", response_class=PlainTextResponse)
async def in_markdown(
    ricerca_id: str, ruolo: Accesso, s: Uso, con_valutazioni: bool = False
) -> PlainTextResponse:
    r = await trova(s, ricerca_id, ruolo)
    d = await leggi_dossier(s, ricerca_id)
    testo = esporta.markdown(d, inventato=inventata(r["dati"]))
    if con_valutazioni:
        testo += esporta.valutazioni(
            d, await valutazioni.leggi(s.strumenti.db, ricerca_id, ruolo, d)
        )
    return _da_salvare(testo, "text/markdown", f"dossier-{ricerca_id}.md")


@rotte.get("/{ricerca_id}/dossier.csv", response_class=PlainTextResponse)
async def in_csv(
    ricerca_id: str, ruolo: Accesso, s: Uso, con_valutazioni: bool = False
) -> PlainTextResponse:
    r = await trova(s, ricerca_id, ruolo)
    d = await leggi_dossier(s, ricerca_id)
    note = await valutazioni.leggi(s.strumenti.db, ricerca_id, ruolo, d)
    return _da_salvare(
        esporta.tabella(d, note if con_valutazioni else None, inventato=inventata(r["dati"])),
        "text/csv", f"dossier-{ricerca_id}.csv",
    )


def _da_salvare(testo: str, tipo: str, nome: str) -> PlainTextResponse:
    return PlainTextResponse(
        testo, media_type=f"{tipo}; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{nome}"'},
    )


@rotte.get("/{ricerca_id}/escluse")
async def escluse(ricerca_id: str, ruolo: Accesso, s: Uso) -> dict[str, Any]:
    """Chi è rimasto fuori, con il motivo scritto (R12)."""
    await trova(s, ricerca_id, ruolo)
    esclusi = await Esclusi.carica(s.strumenti.db)
    fuori = [
        {"id": p.id, "nome": p.nome, "stato": p.stato, "motivo": p.motivo,
         "ente": p.enti[0].nome if p.enti else "", "ultimo": p.ultimo_lavoro[:4]}
        for p in await s.strumenti.db.leggi(Persona, ricerca_id)
        if p.stato in ("esclusa", "non_valida") and not esclusi.comprende(p)
    ]
    fuori.sort(key=lambda p: (p["stato"] != "non_valida", p["motivo"], p["nome"]))
    return {"totale": len(fuori), "persone": fuori[:500]}


@rotte.get("/{ricerca_id}/prove/{prova_id}/link")
async def link(
    ricerca_id: str, prova_id: str, ruolo: Accesso, s: Uso, request: Request
) -> dict[str, str]:
    """Il link funziona ancora? Si controlla al massimo una volta al giorno."""
    from app.modelli import Prova

    await trova(s, ricerca_id, ruolo)
    prova = await s.strumenti.db.leggi_uno(Prova, ricerca_id, prova_id)
    if prova is None:
        raise HTTPException(404, "This evidence does not exist.")
    return {"url": prova.url, "stato": await request.app.state.link.controlla(prova.url)}
