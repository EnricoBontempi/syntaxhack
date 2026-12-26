"""Fonti: riprove, quote, segreti, cache e lettura dei formati veri."""

import asyncio

import httpx
import pytest

from app.agenti.base import tocca
from app.budget.registro import Registro
from app.config import Config
from app.db import Database, adesso
from app.fonti.http import Chi, ClienteFonti, ErroreFonte, NonCercato
from app.fonti.openalex import OpenAlex, espressione, leggi_lavoro
from app.fonti.strumenti import Compito, esegui
from app.fonti.testo_completo import paragrafi_arxiv
from app.modelli import Autore, Lavoro, Requisito

CHI = Chi("r", "fonte_paper")
URL = "https://api.openalex.org/works"


@pytest.fixture
async def prova(tmp_path):
    db = await Database.apri(tmp_path / "t.db")
    await db.esegui("INSERT INTO ricerche(id,creata,stato,modo,titolo,testo) "
                    "VALUES('r',?,'x','completa','t','t')", adesso())

    class Prova:
        def __init__(self) -> None:
            self.db, self.richieste, self.attese = db, [], []
            self.registro = Registro(db, Config(dati=tmp_path))

        def con(self, *risposte, modo="vivo"):
            coda = list(risposte)

            def servi(r):
                self.richieste.append(r)
                x = coda.pop(0)
                if isinstance(x, BaseException):
                    raise x
                return x

            async def dormi(s):
                self.attese.append(s)

            return ClienteFonti(db, self.registro, modo=modo, cassette=tmp_path / "cassette",
                                chiave_openalex="chiave-segreta", dormi=dormi,
                                trasporto=httpx.MockTransport(servi))

    yield Prova()
    await db.chiudi()


def ok(**dati):
    return httpx.Response(200, json={"meta": {"count": 1, "cost_usd": 0.001}, **dati})


async def test_la_seconda_lettura_viene_dalla_cache(prova):
    c = prova.con(ok())
    prima = await c.leggi(CHI, "openalex", URL, {"q": "a"}, costo=0.001)
    dopo = await c.leggi(CHI, "openalex", URL, {"q": "a"}, costo=0.001)
    assert len(prova.richieste) == 1 and dopo.dati == prima.dati and dopo.letta == prima.letta
    assert (await prova.registro.riepilogo("r"))["speso_usd"] == pytest.approx(0.001)


async def test_due_letture_uguali_insieme_si_pagano_una_volta(prova):
    c = prova.con(ok())
    await asyncio.gather(*(c.leggi(CHI, "openalex", URL, {"q": "a"}) for _ in range(5)))
    assert len(prova.richieste) == 1


@pytest.mark.regola("R26")
async def test_la_chiave_non_finisce_nei_file(prova, tmp_path):
    c = prova.con(ok(), httpx.ConnectError("https://x?api_key=chiave-segreta"),
                  *[httpx.Response(400)] * 3, modo="registra")
    await c.leggi(CHI, "openalex", URL, {"q": "a"})
    assert prova.richieste[0].headers["authorization"] == "Bearer chiave-segreta"
    assert "talent-dossier" in prova.richieste[0].headers["user-agent"]
    with pytest.raises(ErroreFonte) as errore:
        await c.leggi(CHI, "openalex", URL, {"q": "b"})
    assert "chiave-segreta" not in str(errore.value)
    await prova.db.conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    for f in tmp_path.rglob("*"):
        assert not f.is_file() or b"chiave-segreta" not in f.read_bytes(), f


async def test_riprova_e_rispetta_l_attesa(prova):
    c = prova.con(httpx.Response(429, headers={"Retry-After": "9"}), httpx.Response(503), ok())
    await c.leggi(CHI, "openalex", URL)
    assert 9 in prova.attese and len(prova.richieste) == 3


async def test_quota_giornaliera_finita_non_si_riprova(prova):
    c = prova.con(httpx.Response(429, json={"error": "daily_budget exceeded"}))
    with pytest.raises(ErroreFonte, match="quota"):
        await c.leggi(CHI, "openalex", URL)
    assert len(prova.richieste) == 1


@pytest.mark.regola("R21", "R9")
async def test_senza_budget_non_cercato(prova):
    prova.registro.limiti["agenti"]["fonte_paper"] = 0.0
    c = prova.con()
    with pytest.raises(NonCercato):
        await c.leggi(CHI, "openalex", URL, costo=0.001)
    e = (await esegui([Compito("a", lambda: c.leggi(CHI, "openalex", URL, costo=0.001))]))[0]
    assert (e.stato, e.motivo) == ("non_cercato", "tetto_agente")


@pytest.mark.regola("R8")
async def test_ogni_guasto_diventa_uno_stato():
    async def lenta():
        await asyncio.sleep(5)

    async def rotta():
        raise ErroreFonte("hal: HTTP 500")

    async def strana():
        return {}["manca"]

    async def buona():
        return [1]

    esiti = await esegui([Compito("a", lenta, 0.01), Compito("b", rotta), Compito("c", strana),
                          Compito("d", buona)])
    assert [e.stato for e in esiti] == ["errore", "errore", "errore", "ok"]
    assert esiti[0].motivo == "tempo scaduto"


@pytest.mark.regola("R23")
@pytest.mark.parametrize(("fonte", "ignote"), [("openalex", 1), ("theses_fr", 0)])
async def test_costo_di_una_lettura_interrotta(prova, fonte, ignote):
    c = prova.con(asyncio.CancelledError())
    with pytest.raises(asyncio.CancelledError):
        await c.leggi(CHI, fonte, URL, costo=0.001 if fonte == "openalex" else 0.0)
    assert (await prova.registro.riepilogo("r"))["sconosciute"] == ignote


async def test_le_registrazioni_si_ripetono_senza_rete(prova):
    prima = await prova.con(ok(results=[]), modo="registra").leggi(CHI, "openalex", URL)
    await prova.db.esegui("DELETE FROM cache_http")
    dopo = await prova.con(modo="ripeti").leggi(CHI, "openalex", URL)
    assert dopo.dati == prima.dati and len(prova.richieste) == 1
    with pytest.raises(ErroreFonte):
        await prova.con(modo="ripeti").leggi(CHI, "openalex", URL, {"mai": "vista"})


def test_un_termine_non_puo_contenere_operatori():
    assert espressione(["flow"], ['a" OR "b', "GPU (new)"], []) == (
        '("flow") AND ("a  OR  b" OR "GPU  new")')


def test_lettura_di_un_lavoro_openalex():
    grezzo = {
        "id": "https://openalex.org/W1", "doi": "https://doi.org/10.0/ABC", "type": "article",
        "display_name": "A <i>title</i>", "publication_date": "2025-01-02", "language": "en",
        "abstract_inverted_index": {"We": [0], "flow": [2], "study": [1]},
        "locations": [{"landing_page_url": "http://arxiv.org/abs/0000.00001"}],
        "topics": [{"id": "https://openalex.org/T1"}],
        "authorships": [{
            "author": {"id": "https://openalex.org/A0001", "display_name": "Ada Inventati",
                       "orcid": "https://orcid.org/0000-0000-0000-0009"},
            "raw_author_name": "A. Inventati", "raw_orcid": None, "author_position": "first",
            "is_corresponding": True, "institutions": [], "raw_affiliation_strings": ["Prova"],
        }],
    }
    x = leggi_lavoro(grezzo, "r", adesso())
    assert (x.id, x.titolo, x.testo, x.doi, x.arxiv) == (
        "W1", "A title", "We study flow", "10.0/abc", "0000.00001")
    a = x.autori[0]
    # L'ORCID del profilo è un raggruppamento automatico: non basta per un'unione certa.
    assert (a.nome, a.id_autore, a.orcid, a.posizione) == ("A. Inventati", "A0001", "", "primo")
    assert leggi_lavoro(grezzo | {"is_retracted": True}, "r", adesso()) is None
    assert leggi_lavoro(grezzo | {"authorships": []}, "r", adesso()) is None


async def test_il_testo_malformato_non_ferma_la_ricerca(prova):
    c = prova.con(ok(results=[{"id": "https://openalex.org/W2", "display_name": None}]))
    assert await OpenAlex(c, Config(dati=prova.db.conn and ".").prezzi).cerca(
        CHI, "paper", [], ["x"]) == []


def test_arxiv_senza_formule_ripetute():
    pagina = '<p class="ltx_p">Speed <math alt="x"><mi>x</mi></math> grows.</p><p>no</p>'
    assert paragrafi_arxiv(pagina) == ["Speed grows."]


@pytest.mark.regola("R3")
def test_un_termine_vale_solo_nel_campo_del_ruolo():
    def lavoro(testo, requisiti=()):
        return Lavoro(ricerca_id="r", id="W", fonte="paper", titolo="T", data="2025-01-01",
                      url="https://esempio.invalid", testo=testo, requisiti=list(requisiti),
                      autori=[Autore(nome="Ada Inventati")], data_lettura="2026-12-26")

    r = Requisito(ricerca_id="r", id="q", testo="GPU solvers", tipo="indispensabile",
                  verificabile=True, termini=["GPU"], contesto=["flow"], ordine=0)
    assert tocca(lavoro("A GPU code for turbulent flow."), r)
    assert not tocca(lavoro("A GPU code for graph search."), r)
    assert tocca(lavoro("Un code de calcul.", ["q"]), r)
