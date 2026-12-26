"""Avvii ripetuti, demo accanto al servizio vero, esiti, valutazioni, esportazioni."""

import asyncio
import csv
import io
import json

import httpx
import pytest

from app.api.ricerche import esito_di
from app.avvio import costruisci
from app.config import Config
from app.finto.copione import rispondi
from app.finto.fonti import trasporto
from app.llm.trasporti import TrasportoFinto
from app.main import crea_app
from app.privacy import rimuovi
from tests.api.test_api import aspetta, entra, nuova, scelti, sito  # noqa: F401
from tests.api.test_osserva import finita
from tests.conftest import TESTO, TITOLO, subito

CORPO = {"titolo": TITOLO.strip("# "), "testo": TESTO, "modo": "demo"}


async def test_lo_stesso_invio_parte_una_volta_sola(sito):  # noqa: F811
    _, http = sito
    await entra(http)
    risposte = await asyncio.gather(*(
        http.post("/api/ricerche", json=CORPO | {"chiave": "invio-1"}) for _ in range(5)
    ))
    assert {r.status_code for r in risposte} == {201}
    assert len({r.json()["id"] for r in risposte}) == 1
    assert len((await http.get("/api/ricerche")).json()["ricerche"]) == 1


async def test_una_ricerca_uguale_in_corso_si_segnala(sito):  # noqa: F811
    app, http = sito
    await entra(http)
    prima = await nuova(http, modo="demo")
    r = await http.post("/api/ricerche", json=CORPO | {"chiave": "a"})
    if r.status_code == 201:  # la prima era già arrivata alla conferma: la si rimette al lavoro
        await aspetta(http, r.json()["id"], {"da_confermare"})
    await aspetta(http, prima, {"da_confermare"})
    db = app.state.sistema.strumenti.db
    await db.aggiorna_ricerca(prima, stato="in_corso")
    r = await http.post("/api/ricerche", json=CORPO | {"chiave": "b"})
    assert r.status_code == 409
    assert r.json()["detail"] == {"codice": "gia_in_corso", "id": prima}
    # Chi la vuole davvero due volte lo dice.
    r = await http.post("/api/ricerche", json=CORPO | {"chiave": "c", "anche_se_uguale": True})
    assert r.status_code == 201


@pytest.fixture
async def vero(tmp_path):
    """Un server con il servizio vero (qui coda, con un trasporto di prova) e la demo accanto."""
    config = Config(dati=tmp_path / "dati", llm_modo="coda", fonti_modo="ripeti",
                    senza_password=True)
    modelli = TrasportoFinto(rispondi)

    async def costruttore(c):
        return await costruisci(c, modelli=modelli, http=trasporto(), dormi=subito)

    app = crea_app(config, costruttore)
    async with app.router.lifespan_context(app), httpx.AsyncClient(
        transport=httpx.ASGITransport(app), base_url="http://prova"
    ) as http:
        yield app, http, modelli


async def test_la_demo_accanto_al_vero_non_usa_i_suoi_servizi(vero):
    _app, http, modelli = vero
    s = (await http.get("/api/sistema")).json()
    assert s["reale"] is True and s["giorno"]["resto_usd"] == s["giorno"]["tetto_usd"]
    _rid, fine = await finita(http, modo="demo", dimostrativa=True)
    assert fine["finto"] is True and fine["esito"] == "completa"
    assert modelli.chiamate == []
    # Nessuna spesa finta nel tetto vero.
    s = (await http.get("/api/sistema")).json()
    assert s["giorno"]["resto_usd"] == s["giorno"]["tetto_usd"]
    # Quella vera passa dai suoi modelli.
    altra = await nuova(http, modo="demo", dimostrativa=False)
    r = await aspetta(http, altra, {"da_confermare", "non_partita", "senza_fonti", "guasta"})
    assert modelli.chiamate and r["finto"] is False


async def test_senza_servizi_una_ricerca_vera_non_parte_e_non_prosegue(sito):  # noqa: F811
    app, http = sito
    await entra(http)
    s = (await http.get("/api/sistema")).json()
    assert s["reale"] is False and "ANTHROPIC_API_KEY" in s["mancano"] and s["giorno"] is None
    r = await http.post("/api/ricerche", json=CORPO | {"dimostrativa": False})
    assert r.status_code == 409 and "simulated" in r.json()["detail"]
    # Una ricerca vera arrivata da un altro server: né conferma né ripresa con risposte inventate.
    rid = await nuova(http)
    r = await aspetta(http, rid, {"da_confermare"})
    db, esecutore = app.state.sistema.strumenti.db, app.state.sistema.esecutore
    await db.aggiorna_ricerca(rid, dati={"finta": False})
    no = await http.post(f"/api/ricerche/{rid}/conferma", json={"requisiti": scelti(r)})
    assert no.status_code == 409
    await db.aggiorna_ricerca(rid, stato="in_corso")
    await esecutore.riprendi_tutte()
    await esecutore.aspetta(rid)
    r = (await http.get(f"/api/ricerche/{rid}")).json()
    assert (r["stato"], r["esito"], r["motivo_stop"]) == ("guasta", "fallita", "servizi_assenti")
    assert r["servizi_assenti"] is True and not r["persone"]
    assert (await http.post(f"/api/ricerche/{rid}/riprova")).status_code == 409


async def test_lo_stato_del_servizio_non_dice_le_chiavi(tmp_path):
    config = Config(dati=tmp_path, llm_modo="coda", fonti_modo="ripeti", senza_password=True,
                    chiave_anthropic="valore-segreto-1", chiave_openalex="valore-segreto-2")
    app = crea_app(config)
    async with app.router.lifespan_context(app), httpx.AsyncClient(
        transport=httpx.ASGITransport(app), base_url="http://prova"
    ) as http:
        r = await http.get("/api/sistema")
    assert r.json()["chiavi"] == {"anthropic": True, "openalex": True}
    assert "segreto" not in r.text


async def test_esiti_distinti(crea):
    m = await crea()
    assert (await m.dossier(await m.ricerca("demo")))["parziale"] == []
    m = await crea(cartella="b", guaste=("openalex_paper",))
    rid = await m.ricerca("demo")
    assert "fonte_paper" in (await m.dossier(rid))["parziale"]
    m = await crea(cartella="c", ricerca__demo__usd=0.6)
    rid = await m.ricerca("demo")
    assert "tetto_ricerca" in (await m.dossier(rid))["parziale"]


async def test_fermata_in_corso_da_un_parziale(sito):  # noqa: F811
    _app, http = sito
    await entra(http)
    rid = await nuova(http)
    r = await aspetta(http, rid, {"da_confermare"})
    await http.post(f"/api/ricerche/{rid}/conferma", json={"requisiti": scelti(r)})
    for _ in range(400):  # si ferma quando c'è già qualcuno in lista
        if (await http.get(f"/api/ricerche/{rid}")).json()["persone"]:
            break
        await asyncio.sleep(0.01)
    assert (await http.post(f"/api/ricerche/{rid}/ferma")).json()["stato"] == "in_chiusura"
    fine = await aspetta(http, rid, {"finita"})
    assert fine["esito"] == "parziale" and "fermata" in fine["parziale"]
    # Fermata prima della conferma: annullata, senza dossier.
    altra = await nuova(http)
    await aspetta(http, altra, {"da_confermare"})
    await http.post(f"/api/ricerche/{altra}/ferma")
    elenco = {x["id"]: x["esito"] for x in (await http.get("/api/ricerche")).json()["ricerche"]}
    assert elenco == {rid: "parziale", altra: "annullata"}
    # Fermata mentre cerca nelle fonti: annullata, non "nessuna fonte".
    assert esito_di("senza_fonti", [], "fermata") == "annullata"
    assert esito_di("senza_fonti", [], "nessuna_fonte") == "senza_fonti"


async def test_valutazioni_separate_dal_dossier(sito):  # noqa: F811
    app, http = sito
    await entra(http)
    rid, _ = await finita(http)
    via = f"/api/ricerche/{rid}"
    prima = (await http.get(f"{via}/dossier")).text
    d = json.loads(prima)
    p, q = d["persone"][0], d["requisiti"][0]
    corpo = {"decisione": "contattare", "nota": "Read the thesis first.",
             "requisiti": {q["id"]: {"parere": "dubbio", "nota": "Only one paper"},
                           d["requisiti"][1]["id"]: {"parere": "", "nota": "  "}}}
    r = await http.put(f"{via}/valutazioni/{p['id']}", json=corpo)
    assert r.status_code == 200 and list(r.json()["requisiti"]) == [q["id"]]
    note = (await http.get(f"{via}/valutazioni")).json()["valutazioni"]
    assert note[p["id"]]["nota"] == "Read the thesis first."
    # Il dossier non cambia: il giudizio umano sta a parte.
    assert (await http.get(f"{via}/dossier")).text == prima
    assert (await http.get("/api/ricerche")).json()["ricerche"][0]["valutate"] == 1
    senza = (await http.get(f"{via}/dossier.md")).text
    con = (await http.get(f"{via}/dossier.md?con_valutazioni=true")).text
    assert "Read the thesis" not in senza and con.startswith(senza)
    assert "## Reviewer notes" in con and "Worth contacting" in con and "invented" in senza
    # Un tema vietato si segnala senza cancellare la nota.
    r = await http.put(f"{via}/valutazioni/{p['id']}", json={"nota": "Is this person married?"})
    assert r.json()["temi"] == ["famiglia"]
    # Fuori dal dossier o su requisiti che non esistono: no.
    assert (await http.put(f"{via}/valutazioni/nessuno", json={})).status_code == 404
    r = await http.put(f"{via}/valutazioni/{p['id']}", json={"requisiti": {"x": {"nota": "a"}}})
    assert r.status_code == 422
    assert (await http.put(f"{via}/valutazioni/{p['id']}",
                           json={"decisione": "rifiutare"})).status_code == 422
    # Ogni ruolo ha le sue note.
    await entra(http, "demo-finta")
    await app.state.sistema.strumenti.db.aggiorna_ricerca(rid, pronta=1)
    assert (await http.get(f"{via}/valutazioni")).json()["valutazioni"] == {}
    await entra(http)
    await http.put(f"{via}/valutazioni/{p['id']}", json={})
    assert (await http.get(f"{via}/valutazioni")).json()["valutazioni"] == {}


async def test_tabella_senza_formule(sito):  # noqa: F811
    _app, http = sito
    await entra(http)
    rid, _ = await finita(http)
    d = (await http.get(f"/api/ricerche/{rid}/dossier")).json()
    p = d["persone"][0]
    await http.put(f"/api/ricerche/{rid}/valutazioni/{p['id']}",
                   json={"nota": "=HYPERLINK(1)", "decisione": "da_valutare"})
    r = await http.get(f"/api/ricerche/{rid}/dossier.csv?con_valutazioni=true")
    righe = list(csv.DictReader(io.StringIO(r.text.lstrip("\ufeff"))))
    assert len(righe) == sum(len(x["requisiti"]) for x in d["persone"])
    assert righe[0]["reviewer_note"] == "'=HYPERLINK(1)"
    assert righe[0]["data"] == "invented demo data"
    senza = await http.get(f"/api/ricerche/{rid}/dossier.csv")
    assert "reviewer" not in senza.text and "HYPERLINK" not in senza.text


@pytest.mark.regola("R28")
async def test_la_rimozione_vale_anche_per_le_note(sito):  # noqa: F811
    app, http = sito
    s = app.state.sistema.strumenti
    await entra(http)
    rid, _ = await finita(http)
    persone = (await http.get(f"/api/ricerche/{rid}/dossier")).json()["persone"]
    suo = next(p["id"] for p in persone if p["nome"] == "Ugo Cancellato")
    altro = next(p["id"] for p in persone if p["id"] != suo)
    await http.put(f"/api/ricerche/{rid}/valutazioni/{suo}", json={"nota": "Good fit"})
    await http.put(f"/api/ricerche/{rid}/valutazioni/{altro}",
                   json={"nota": "Works with Ugo Cancellato", "decisione": "da_valutare"})
    await rimuovi(s.db, s.config.dati, "Ugo Cancellato")
    righe = await s.db.righe("SELECT * FROM valutazioni")
    assert [r["persona_id"] for r in righe] == [altro]
    assert "Cancellato" not in righe[0]["dati"] and "da_valutare" in righe[0]["dati"]
    assert (await http.get(f"/api/ricerche/{rid}/valutazioni")).status_code == 200
