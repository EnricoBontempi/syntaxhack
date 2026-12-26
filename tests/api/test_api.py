"""Il prodotto usato da fuori: accesso, conferma, eventi, dossier, rimozione."""

import asyncio
import json
import time

import httpx
import pytest

from app.api.accesso import COOKIE, crea_cookie
from app.api.link import ControlloLink
from app.avvio import costruisci
from app.config import Config, ErroreConfigurazione
from app.finto.copione import rispondi
from app.finto.fonti import trasporto
from app.llm.trasporti import TrasportoFinto
from app.main import crea_app
from app.modelli import Requisito
from app.privacy import rimuovi
from tests.conftest import TESTO, TITOLO, subito

PASSWORD = {"demo_password": "demo-finta", "team_password": "team-finta",
            "segreto_cookie": "s" * 40}


@pytest.fixture
async def sito(tmp_path):
    config = Config(dati=tmp_path / "dati", contatto_rimozione="privacy@esempio.invalid",
                    **PASSWORD)

    async def costruttore(c):
        return await costruisci(c, modelli=TrasportoFinto(rispondi), http=trasporto(),
                                dormi=subito)

    app = crea_app(config, costruttore)
    async with app.router.lifespan_context(app):
        http = httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://prova")
        async with http:
            yield app, http


async def entra(http, password="team-finta"):
    r = await http.post("/api/accesso", json={"password": password})
    assert r.status_code == 200
    return r


async def aspetta(http, rid, stati):
    for _ in range(600):
        r = (await http.get(f"/api/ricerche/{rid}")).json()
        if r["stato"] in stati:
            return r
        await asyncio.sleep(0.05)
    raise AssertionError(r["stato"])


async def nuova(http, **altro):
    corpo = {"titolo": TITOLO.strip("# "), "testo": TESTO, "modo": "completa"} | altro
    r = await http.post("/api/ricerche", json=corpo)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def scelti(r):
    return [{k: q[k] for k in ("id", "testo", "tipo", "termini")}
            for q in r["requisiti"] if not q["rifiutato"]]


async def test_senza_password_non_si_vede_nulla(sito):
    _, http = sito
    for via in ("/api/ricerche", "/api/ricerche/x", "/api/ricerche/x/dossier",
                "/api/ricerche/x/eventi", "/api/ricerche/x/escluse"):
        assert (await http.get(via)).status_code == 401, via
    assert (await http.post("/api/ricerche", json={})).status_code == 401
    for via in ("/salute", "/api/rimozione", "/api/accesso"):
        r = await http.get(via)
        assert r.status_code == 200 and "noindex" in r.headers["x-robots-tag"]
    assert (await http.get("/api/rimozione")).json()["contatto"] == "privacy@esempio.invalid"
    assert (await http.get("/docs")).status_code in (200, 404)
    assert "openapi" not in (await http.get("/openapi.json")).text.lower()[:50]


async def test_password_sbagliate_limitate(sito):
    _, http = sito
    codici = [(await http.post("/api/accesso", json={"password": "no"})).status_code
              for _ in range(12)]
    assert codici[:10] == [401] * 10 and codici[10:] == [429] * 2
    r = await http.post("/api/accesso", json={"password": "team-finta"})
    assert r.status_code == 429


async def test_cookie_falso_o_scaduto(sito):
    app, http = sito
    config = app.state.sistema.config
    buono = crea_cookie(config, "demo")
    for cookie in ("team." + buono.split(".", 1)[1], "team.9999999999.abc", "x",
                   crea_cookie(config, "team", time.time() - 40 * 24 * 3600)):
        r = await http.get("/api/ricerche", headers={"Cookie": f"{COOKIE}={cookie}"})
        assert r.status_code == 401


async def test_senza_password_il_server_non_parte(tmp_path):
    with pytest.raises(ErroreConfigurazione):
        crea_app(Config(dati=tmp_path))
    with pytest.raises(ErroreConfigurazione):
        crea_app(Config(dati=tmp_path, **PASSWORD | {"segreto_cookie": "corto"}))


@pytest.mark.regola("R1", "R2", "R5")
async def test_percorso_intero(sito):
    _, http = sito
    await entra(http)
    rid = await nuova(http)
    r = await aspetta(http, rid, {"da_confermare"})
    assert r["persone"] == [] and r["giudizio"]["giudizio"] == "adatte"
    assert {q["tipo"] for q in r["requisiti"]} == {"indispensabile", "secondario"}
    assert {q["verificabile"] for q in r["requisiti"]} == {True, False}
    assert (await http.get(f"/api/ricerche/{rid}/dossier")).status_code == 404
    corpo = {"requisiti": scelti(r)}
    assert (await http.post(f"/api/ricerche/{rid}/conferma", json=corpo)).status_code == 200
    # Vale solo la prima conferma.
    assert (await http.post(f"/api/ricerche/{rid}/conferma", json=corpo)).status_code == 409
    fine = await aspetta(http, rid, {"finita"})
    assert len(fine["persone"]) == 20 and fine["spesa"]["speso_usd"] > 0
    d = (await http.get(f"/api/ricerche/{rid}/dossier")).json()
    assert d["persone"]
    md = await http.get(f"/api/ricerche/{rid}/dossier.md")
    assert "## Comparison" in md.text and d["persone"][0]["nome"] in md.text
    fuori = (await http.get(f"/api/ricerche/{rid}/escluse")).json()
    assert fuori["totale"] and all(p["motivo"] for p in fuori["persone"])
    elenco = (await http.get("/api/ricerche")).json()["ricerche"]
    assert elenco[0]["persone"] == len(d["persone"])


@pytest.mark.regola("R4")
async def test_un_requisito_vietato_aggiunto_a_mano(sito):
    _, http = sito
    await entra(http)
    rid = await nuova(http)
    r = await aspetta(http, rid, {"da_confermare"})
    for testo in ("Under 35 years old", "No children", "Italian nationality"):
        corpo = {"requisiti": [*scelti(r), {"testo": testo, "tipo": "secondario",
                                            "termini": ["youth"]}]}
        risposta = await http.post(f"/api/ricerche/{rid}/conferma", json=corpo)
        assert risposta.status_code == 422, testo
        assert risposta.json()["detail"]["errori"][0]["requisito"] == testo
        assert len(risposta.json()["detail"]["errori"][0]["motivo"]) > 20
    # Anche nei termini di ricerca.
    corpo = {"requisiti": [*scelti(r), {"testo": "Something", "tipo": "secondario",
                                        "termini": ["under 30 years old"]}]}
    assert (await http.post(f"/api/ricerche/{rid}/conferma", json=corpo)).status_code == 422
    assert (await http.get(f"/api/ricerche/{rid}")).json()["stato"] == "da_confermare"


@pytest.mark.regola("R2")
async def test_serve_un_indispensabile_verificabile(sito):
    _, http = sito
    await entra(http)
    rid = await nuova(http)
    r = await aspetta(http, rid, {"da_confermare"})
    corpo = {"requisiti": [{**q, "tipo": "secondario"} for q in scelti(r)]}
    risposta = await http.post(f"/api/ricerche/{rid}/conferma", json=corpo)
    assert risposta.status_code == 422
    assert "must be verifiable" in risposta.text


async def test_i_requisiti_corretti_dall_utente_contano(sito):
    _, http = sito
    await entra(http)
    rid = await nuova(http)
    r = await aspetta(http, rid, {"da_confermare"})
    miei = [*scelti(r)[:2], {"testo": "Spectral element codes", "tipo": "indispensabile",
                             "termini": ["spectral element"]}]
    assert (await http.post(f"/api/ricerche/{rid}/conferma",
                            json={"requisiti": miei})).status_code == 200
    fine = await aspetta(http, rid, {"finita"})
    assert [q["testo"] for q in fine["requisiti"]] == [q["testo"] for q in miei]
    assert set(fine["giudizio"]["conteggi"]) == {q["id"] for q in fine["requisiti"]}


async def _leggi_eventi(http, rid, **intestazioni):
    trovati = []
    async with http.stream("GET", f"/api/ricerche/{rid}/eventi", headers=intestazioni) as r:
        assert r.headers["content-type"].startswith("text/event-stream")
        async for riga in r.aiter_lines():
            if riga.startswith("id:"):
                trovati.append(int(riga[3:]))
            if riga.startswith("event: fine"):
                break
    return trovati


async def test_eventi_senza_buchi_dopo_una_riconnessione(sito):
    app, http = sito
    await entra(http)
    rid = await nuova(http)
    r = await aspetta(http, rid, {"da_confermare"})
    await http.post(f"/api/ricerche/{rid}/conferma", json={"requisiti": scelti(r)})
    await aspetta(http, rid, {"finita"})
    tutti = await _leggi_eventi(http, rid)
    veri = [x["id"] for x in await app.state.sistema.strumenti.db.righe(
        "SELECT id FROM eventi WHERE ricerca_id=? ORDER BY id", rid)]
    assert tutti == veri and len(veri) > 50
    meta = veri[len(veri) // 2]
    assert await _leggi_eventi(http, rid, **{"Last-Event-ID": str(meta)}) == [
        i for i in veri if i > meta
    ]


@pytest.mark.regola("R27")
async def test_gli_eventi_non_contengono_nomi(sito):
    app, http = sito
    await entra(http)
    rid = await nuova(http)
    r = await aspetta(http, rid, {"da_confermare"})
    await http.post(f"/api/ricerche/{rid}/conferma", json={"requisiti": scelti(r)})
    await aspetta(http, rid, {"finita"})
    righe = await app.state.sistema.strumenti.db.righe("SELECT dati FROM eventi")
    assert "Inventati" not in " ".join(x["dati"] for x in righe)


async def test_la_demo_e_limitata(sito):
    app, http = sito
    await entra(http)
    completa = await nuova(http)
    await aspetta(http, completa, {"da_confermare"})
    await entra(http, "demo-finta")
    assert (await http.get(f"/api/ricerche/{completa}")).status_code == 404
    demo = await nuova(http, modo="completa")
    r = await aspetta(http, demo, {"da_confermare"})
    assert r["modo"] == "demo" and r["spesa"]["tetto_usd"] == 5
    await http.post(f"/api/ricerche/{demo}/conferma", json={"requisiti": scelti(r)})
    await aspetta(http, demo, {"finita"})
    d = (await http.get(f"/api/ricerche/{demo}/dossier")).json()
    assert d["numeri"]["esaminate"] <= 5
    assert (await http.delete(f"/api/ricerche/{demo}")).status_code == 403
    # Una ricerca pronta si vede anche con la password della demo.
    await app.state.sistema.strumenti.db.aggiorna_ricerca(completa, pronta=1)
    assert (await http.get(f"/api/ricerche/{completa}")).status_code == 200


@pytest.mark.regola("R21")
async def test_senza_budget_nel_giorno_niente_ricerche_nuove(sito):
    app, http = sito
    await entra(http)
    app.state.sistema.config.limiti["giorno"]["usd"] = 13.0
    rid = await nuova(http)
    await aspetta(http, rid, {"da_confermare"})
    corpo = {"titolo": "Altro ruolo", "testo": TESTO, "modo": "completa"}
    # Una bozza mai confermata non blocca nessuno: il conto si rifà alla conferma.
    altra = (await http.post("/api/ricerche", json=corpo)).json()["id"]
    r = await aspetta(http, altra, {"da_confermare"})
    db = app.state.sistema.strumenti.db
    await db.aggiorna_ricerca(rid, stato="in_corso")
    # Una ricerca in corso tiene impegnati i suoi 12 $: un'altra potrebbe restare a metà.
    for via, dati in (("", corpo), (f"/{altra}/conferma", {"requisiti": scelti(r)})):
        no = await http.post(f"/api/ricerche{via}", json=dati)
        assert no.status_code == 429 and "budget" in no.json()["detail"]
    assert (await http.get(f"/api/ricerche/{altra}")).json()["stato"] == "da_confermare"
    await db.aggiorna_ricerca(rid, stato="annullata")
    assert (await http.post("/api/ricerche", json=corpo)).status_code == 201


@pytest.mark.regola("R28")
async def test_chi_e_rimosso_sparisce_ovunque(sito):
    app, http = sito
    s = app.state.sistema.strumenti
    await entra(http)
    rid = await nuova(http)
    r = await aspetta(http, rid, {"da_confermare"})
    await http.post(f"/api/ricerche/{rid}/conferma", json={"requisiti": scelti(r)})
    await aspetta(http, rid, {"finita"})
    d = (await http.get(f"/api/ricerche/{rid}/dossier")).json()
    assert "Ugo Cancellato" in {p["nome"] for p in d["persone"]}
    conti = await rimuovi(s.db, s.config.dati, "Ugo Cancellato")
    assert conti["persone"] == 1 and conti["dossier"] == 1
    for via in ("dossier", "dossier.md", "escluse", ""):
        assert "Cancellato" not in (await http.get(f"/api/ricerche/{rid}/{via}".rstrip("/"))).text
    for tabella in ("persone", "lavori", "prove", "dossier", "risposte_modello", "cache_http",
                    "eventi", "affermazioni"):
        righe = await s.db.righe(f"SELECT * FROM {tabella}")
        assert "Cancellato" not in json.dumps([[str(v) for v in x] for x in righe]), tabella
    # E non torna in una ricerca nuova.
    altra = await nuova(http)
    r = await aspetta(http, altra, {"da_confermare"})
    await http.post(f"/api/ricerche/{altra}/conferma", json={"requisiti": scelti(r)})
    await aspetta(http, altra, {"finita"})
    for via in ("/dossier", "/escluse", ""):
        assert "Cancellato" not in (await http.get(f"/api/ricerche/{altra}{via}")).text


async def test_job_description_vaga_o_in_un_altra_lingua(sito):
    _, http = sito
    await entra(http)
    rid = await nuova(http, testo="We want a great person who loves challenges. " * 3)
    r = await aspetta(http, rid, {"non_partita"})
    assert r["motivo_stop"] == "vago" and r["cosa_manca"]
    assert (await http.post("/api/ricerche",
                            json={"titolo": "abc", "testo": "corto"})).status_code == 422


async def test_link():
    def servi(r):
        stati = {"/api/handles/10.1/ok": 200, "/api/handles/10.1/no": 404, "/chiuso": 403,
                 "/sparito": 410}
        return httpx.Response(stati[r.url.path])

    c = ControlloLink(httpx.AsyncClient(transport=httpx.MockTransport(servi)))
    assert await c.controlla("https://doi.org/10.1/ok") == "attivo"
    assert await c.controlla("https://doi.org/10.1/no") == "non_attivo"
    assert await c.controlla("https://editore.example.com/chiuso") == "da_verificare"
    assert await c.controlla("https://editore.example.com/sparito") == "non_attivo"
    for interno in ("http://127.0.0.1/x", "http://169.254.169.254/x", "http://localhost/x",
                    "file:///etc/passwd", "https://esempio.invalid/x"):
        assert await c.controlla(interno) == "da_verificare"


async def test_i_requisiti_rifiutati_restano_leggibili(sito):
    app, http = sito
    await entra(http)
    rid = await nuova(http, testo=TESTO + "\n- Maximum age 35 years\n")
    r = await aspetta(http, rid, {"da_confermare"})
    rifiutati = [q for q in r["requisiti"] if q["rifiutato"]]
    assert len(rifiutati) == 1 and "age" in rifiutati[0]["motivo_rifiuto"]
    await http.post(f"/api/ricerche/{rid}/conferma", json={"requisiti": scelti(r)})
    db = app.state.sistema.strumenti.db
    assert any(q.rifiutato for q in await db.leggi(Requisito, rid))


async def test_l_avviso_di_dati_finti_segue_la_ricerca(sito):
    """Un dossier di persone vere, aperto su un server dimostrativo, non le dice inventate."""
    app, http = sito
    await entra(http)
    rid = await nuova(http)
    assert (await http.get(f"/api/ricerche/{rid}")).json()["finto"] is True
    await aspetta(http, rid, ("da_confermare",))
    await app.state.sistema.strumenti.db.aggiorna_ricerca(rid, dati={"finta": False})
    assert (await http.get(f"/api/ricerche/{rid}")).json()["finto"] is False
