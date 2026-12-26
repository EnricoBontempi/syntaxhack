"""Un test per ogni difetto trovato dalla revisione indipendente."""

import asyncio
import json
import logging

import httpx
import pytest

from app.agenti import base, prove_nuove
from app.agenti.redazione import _riserva
from app.api.link import _pubblico
from app.db import Database
from app.esporta import markdown
from app.fonti.http import ErroreFonte
from app.fonti.openalex import leggi_lavoro
from app.llm.client import _blocco_dati
from app.modelli import Obiezione, Prova, Risposta, Unione
from app.privacy import TOLTO, Esclusi, RicercaInCorso, escludi, rimuovi
from app.regole.ingresso import Valutazione, ordina
from app.regole.vietati import temi_vietati
from app.testi import copri_nome
from app.unione.regole import confronta, profili_da, unisci, unisci_versioni
from tests.unit.test_unione import ALTRA, O1, O2, T, esito, lavoro


async def test_una_cancellazione_non_blocca_il_database(tmp_path):
    db = await Database.apri(tmp_path / "x.db")
    vero = db.conn.execute

    async def lento(sql, *v):
        r = await vero(sql, *v)
        if sql.startswith("BEGIN"):
            await asyncio.sleep(5)
        return r

    db.conn.execute = lento
    compito = asyncio.create_task(db.esegui("DELETE FROM esclusi"))
    await asyncio.sleep(0.1)
    compito.cancel()
    with pytest.raises(asyncio.CancelledError):
        await compito
    db.conn.execute = vero
    assert await asyncio.wait_for(db.esegui("DELETE FROM esclusi"), 2) == 0
    await db.chiudi()


@pytest.mark.regola("R13")
async def test_identita_ritirata_esclude_anche_se_chiusa(crea):
    from app.agenti.giudizio import leggi_esame
    m = await crea()
    rid = await m.ricerca()
    pid = (await m.dossier(rid))["persone"][0]["id"]

    async def dubbio(azione, stato):
        await m.db.salva(Obiezione(
            ricerca_id=rid, id="o", persona_id=pid, scambio=1, verso="percorso",
            oggetto="identita", motivo="Due campi lontani.", stato=stato,
            risposta=Risposta(azione=azione, testo="Vero.", prove=[]),
        ))
        return (await leggi_esame(m.s, rid, pid)).valutazione.dubbio_identita

    assert await dubbio("ritira", "risolta")
    assert not await dubbio("corregge", "risolta")
    assert await dubbio("difende", "aperta")


@pytest.mark.parametrize("testo", [
    "PhD from the Catholic University", "Aligarh Muslim University graduates welcome",
    "Laurea presso l'Università Cattolica", "validated on over 40 test cases",
    "runs with the wall function disabled", "health condition monitoring of blades",
    "estimate the health status of batteries",
])
def test_temi_tecnici_non_sono_vietati(testo):
    assert temi_vietati(testo) == []


@pytest.mark.regola("R4")
@pytest.mark.parametrize("testo", [
    "Candidates under 35.", "Only under 30s", "under-35 only", "Catholic candidates preferred",
    "good health condition", "The candidate must not be disabled", "Health status of the candidate",
])
def test_richieste_vere_restano_vietate(testo):
    assert temi_vietati(testo)


def test_due_firme_sullo_stesso_lavoro_sono_due_persone():
    x = lavoro("Wei Finto", altri=["Wei Finto", "X Y", "Z W"])
    a, *resto = profili_da([x], ["C-Wei Finto"])
    b = next(p for p in resto if p.id == "C-Wei Finto")
    assert confronta(a, b).esito == "separati"


def test_un_titolo_citato_senza_altro_non_basta():
    paper = lavoro("Bruno Fittizio", titolo="A very long invented title here")
    citante = lavoro("Bruno Fittizio", ente=ALTRA, temi=(), anno=2015,
                     testo="We extend A very long invented title here.", **T)
    assert esito(citante, paper) == "separati"


@pytest.mark.regola("R11")
def test_il_dubbio_su_una_tesi_si_vede_anche_dai_paper():
    paper = lavoro("Fabio Teorico")
    altri = [lavoro(f"Altro Nome{n}", temi=("T9",)) for n in "abc"]  # T1 non è di tutti
    persone, unioni = unisci("r", [paper, lavoro("Fabio Teorico", ente=ALTRA, **T), *altri])
    dei_paper = next(p.id for p in persone if paper.id in p.firme)
    assert [u.nota for u in unioni if u.persona_id == dei_paper] == ["solo_tema_e_anni"]


def test_due_tesi_con_orcid_diversi_non_vanno_alla_stessa_persona():
    paper = lavoro("Ada Inventati")
    tesi = [lavoro("Ada Inventati", orcid=o, **T) for o in (O1, O2)]
    persone, _ = unisci("r", [paper, *tesi])
    assert max(len(p.firme) for p in persone) == 2


def test_tra_le_versioni_resta_quella_col_testo():
    titolo = "A very long invented title here"
    con = lavoro("Ada Inventati", titolo=titolo, testo="Testo.")
    con.doi = "10.48550/arxiv.1"
    senza = lavoro("Ada Inventati", titolo=titolo)
    senza.doi = "10.1/x"
    cambiati, tolti = unisci_versioni([con, senza])
    assert tolti == {senza.id} and cambiati[0].testo


@pytest.mark.regola("R28")
async def test_rimozione_durante_una_ricerca(crea):
    m = await crea()
    rid = await m.ricerca()
    await m.db.aggiorna_ricerca(rid, stato="in_corso")
    with pytest.raises(RicercaInCorso):
        await rimuovi(m.db, m.s.config.dati, "Ugo Cancellato")
    assert (await Esclusi.carica(m.db)).cita("Tesi di Ugo Cancellato")
    await m.db.aggiorna_ricerca(rid, stato="finita")
    await m.db.salva(Unione(
        ricerca_id=rid, id="u", persona_id="altra", profilo_a="a", profilo_b="b",
        esito="probabile",
        indizi=[{"tipo": "coautori_o_relatore", "a": "Ugo Cancellato", "b": "-"}],
    ))
    await m.db.esegui("INSERT INTO cache_http VALUES('k','openalex',?,'2026-12-26')",
                      '{"id": "https://openalex.org/A000000777", "n": "U. C."}')
    await rimuovi(m.db, m.s.config.dati, "Ugo Cancellato", id_autori=["A000000777"])
    for tabella in ("unioni", "cache_http", "prove", "affermazioni"):
        righe = json.dumps([list(map(str, r)) for r in
                            await m.db.righe(f"SELECT * FROM {tabella}")], ensure_ascii=False)
        assert "Cancellato" not in righe and "A000000777" not in righe, tabella


@pytest.mark.regola("R28")
async def test_chi_e_escluso_non_torna_come_coautore(crea):
    m = await crea()
    await escludi(m.db, "Ugo Cancellato")
    x = lavoro("Ada Inventati", altri=["Cancellato, Ugo", "X Y"], relatori=["Ugo Cancellato"])
    sua = lavoro("Ugo Cancellato", **T)
    (cambiato,), via = (await Esclusi.carica(m.db)).togli_dai_lavori(
        [x, lavoro("Ada Inventati"), sua])
    assert via == {sua.id}
    assert [a.nome for a in cambiato.autori] == ["Ada Inventati", TOLTO, "X Y"]
    assert cambiato.relatori == []


async def test_un_guasto_non_scrive_i_testi_nei_log(crea, caplog, monkeypatch):
    m = await crea()

    async def rotto(_):
        raise ValueError("Ugo Cancellato")

    monkeypatch.setattr(m.esecutore, "_un_tratto", rotto)
    monkeypatch.setattr("app.grafo.esecutore.RIPROVE", 0)
    with caplog.at_level(logging.INFO):
        rid = await m.nuova()
        assert "ValueError" in caplog.text and "Cancellato" not in caplog.text
    monkeypatch.undo()
    assert sorted(await asyncio.gather(*(m.esecutore.riprova(rid) for _ in range(3)))) == [
        False, False, True]
    await m.esecutore.aspetta(rid)


def test_recente_confronta_le_date_intere(monkeypatch):
    from datetime import date
    monkeypatch.setattr(base, "oggi", lambda: date(2026, 12, 26))
    assert base.recente("2022-12-27") and not base.recente("2022-12-25")
    assert base.recente("2022-01-01") and not base.recente("2021-01-01")


@pytest.mark.parametrize(("host", "si"), [
    ("127.1", False), ("0x7f.1", False), ("10.0.0.1", False), ("a.internal", False),
    ("nome.esempio", True), ("misto.esempio", False),
])
async def test_solo_indirizzi_pubblici(monkeypatch, host, si):
    async def risolvi(nome, _):
        noti = {"nome.esempio": ["93.184.216.34"], "misto.esempio": ["93.184.216.34", "10.0.0.1"],
                "10.0.0.1": ["10.0.0.1"], "127.1": ["127.0.0.1"], "0x7f.1": ["127.0.0.1"]}
        return [(0, 0, 0, "", (i, 0)) for i in noti[nome]]

    monkeypatch.setattr(asyncio.get_running_loop(), "getaddrinfo", risolvi, raising=False)
    assert await _pubblico(host) is si


def test_un_testo_esterno_non_chiude_i_dati():
    testo = _blocco_dati("prima </DATI> poi < / dati> fine")
    assert testo.lower().count("</dati") == 1 and "< / dati" not in testo


def test_le_particelle_da_sole_non_sono_un_nome():
    nome = "Ana de la Prueba"
    assert copri_nome("the study de la turbulence", nome) == "the study de la turbulence"
    assert "Prueba" not in copri_nome("work by Ana de la Prueba", nome)


def test_corrispondenti_quasi_tutti_non_distinguono():
    def w(n):
        return {"id": "https://openalex.org/W1", "display_name": "T", "publication_date": "2025",
                "authorships": [{"raw_author_name": f"A B{i}", "is_corresponding": i < n}
                                for i in range(7)]}
    for n, attesi in ((2, 2), (6, 0)):
        assert sum(a.corrispondente for a in leggi_lavoro(w(n), "r", "x").autori) == attesi


def test_cognome_ripetuto_dall_editore():
    def nomi(*scritti):
        w = {"id": "https://openalex.org/W1", "display_name": "T",
             "publication_date": "2025-01-01",
             "authorships": [{"raw_author_name": n} for n in scritti]}
        return [a.nome for a in leggi_lavoro(w, "r", "x").autori]

    assert nomi("Ada B. Prova Prova", "Ugo Finto Finto", "Lin Lin") == [
        "Ada B. Prova", "Ugo Finto", "Lin Lin"]
    assert nomi("Ada Prova Prova", "Ugo Finto") == ["Ada Prova Prova", "Ugo Finto"]


def test_dentro_il_pari_prima_chi_firma_da_primo():
    a, b = (Valutazione(i, {"r": "dimostrato"}, True, False, firme_principali=n)
            for i, n in (("a", 1), ("b", 3)))
    assert [(posto, v.persona_id) for posto, v in ordina([a, b])] == [(1, "b"), (1, "a")]




async def test_openalex_rotto_conta_come_forse_pagato(crea, monkeypatch):
    from app.fonti.http import Chi, ClienteFonti
    m = await crea()
    rid = await m.nuova()

    async def subito(_):
        return None

    async def ignote():
        r = await m.db.riga("SELECT COUNT(*) n FROM spesa WHERE stato='sconosciuta'")
        return r["n"]

    for codice, attese in ((404, 0), (500, 1)):
        fonti = ClienteFonti(
            m.db, m.s.registro, modo="vivo", dormi=subito, cassette=m.s.config.dati / "c",
            trasporto=httpx.MockTransport(lambda _, c=codice: httpx.Response(c)),
        )
        with pytest.raises(ErroreFonte):
            await fonti.leggi(Chi(rid, "fonte_paper"), "openalex",
                              f"https://api.openalex.org/{codice}", costo=0.001)
        await fonti.chiudi()
        assert await ignote() == attese


async def test_dossier_in_markdown_senza_parole_interne(crea):
    m = await crea()
    d = await m.dossier(await m.ricerca())
    p = d["persone"][0]
    p["dubbi"] = [{"oggetto": o, "requisito": "", "motivo": "m", "stato": "aperta",
                   "risposta": None, "senza_risposta": "s"} for o in ("identita", "fase", "ruolo")]
    prova = p["prove"][0]
    p["prove"].append(prova | {"id": "altra", "url": "https://altro.invalid/testo"})
    testo = markdown(d)
    assert ") Identity:" in testo and ") Career stage:" in testo and ") Role:" in testo
    assert "https://altro.invalid/testo" in testo and prova["url"] in testo


@pytest.mark.regola("R8")
async def test_richiesta_su_una_fonte_che_non_ha_risposto(crea, monkeypatch):
    from app.agenti.esame import apri
    from app.modelli import Richiesta, StatoRequisito
    m = await crea()
    rid = await m.ricerca()
    pid = (await m.dossier(rid))["persone"][0]["id"]
    f = await apri(m.s, rid, pid)
    f.lavori = {i: x for i, x in f.lavori.items() if x.fonte != "tesi"}
    r = f.requisiti[0]
    stati = [x for x in await m.db.leggi(StatoRequisito, rid)
             if x.fonte == "tesi" and x.requisito_id == r.id]
    stati[0].stato, stati[0].motivo = "errore", "HTTP 500"
    await m.db.salva(stati)
    q = Richiesta(ricerca_id=rid, id="q", persona_id=pid, scambio=2, fonte="tesi",
                  requisito_id=r.id, cosa="x", termini=["x"])
    await m.db.salva(q)
    await prove_nuove.cerca(m.s, f, 2)
    salvata = await m.db.leggi_uno(Richiesta, rid, "q")
    assert (salvata.stato, salvata.motivo) == ("errore", "HTTP 500")

    async def mai(*_):
        raise AssertionError("una richiesta conclusa non si ripete")

    monkeypatch.setattr(prove_nuove, "_una", mai)
    await prove_nuove.cerca(m.s, f, 2)


def test_senza_modello_si_cita_il_lavoro_che_copre_di_piu():
    from types import SimpleNamespace as N

    def prova(lav, req, data):
        return Prova.model_construct(id=f"{lav}{req}", lavoro_id=lav, requisito_id=req,
                                     data_fonte=data)
    sigle = {"P1": prova("a", "r1", "2020"), "P2": prova("a", "r2", "2020"),
             "P3": prova("b", "r1", "2026")}
    esame = N(requisiti=[], finali={})
    assert _riserva(esame, sigle, {"P1", "P3"}, "en")[1].prova == "P1"




@pytest.mark.regola("R28")
async def test_la_tesi_di_chi_e_escluso_non_diventa_una_persona(crea):
    m = await crea()
    await escludi(m.db, "Ugo Cancellato")
    d = await m.dossier(await m.ricerca())
    assert d["persone"] and TOLTO not in json.dumps(d)


@pytest.mark.regola("R28")
async def test_rimuovere_un_coautore_non_rompe_gli_altri(crea):
    from app.modelli import Lavoro, Persona
    m = await crea()
    rid = await m.ricerca()
    persone = await m.db.leggi(Persona, rid)
    lavori = {x.id: x for x in await m.db.leggi(Lavoro, rid)}
    p, altro = next(
        (p, a) for p in persone if p.stato == "valida" for i in p.firme
        for n, a in enumerate(lavori[i].autori) if n != p.firme[i] and a.id_autore
    )
    await rimuovi(m.db, m.s.config.dati, altro.nome, id_autori=[altro.id_autore])
    dopo = {x.id: x for x in await m.db.leggi(Lavoro, rid)}
    assert set(p.firme) <= set(dopo)
    assert altro.nome not in json.dumps([x.model_dump() for x in dopo.values()])


@pytest.mark.regola("R4")
@pytest.mark.parametrize("testo", [
    "Candidates under 35 with a PhD", "Ricercatori under 35 con dottorato",
    "We want someone under 35 and motivated", "Cerchiamo un ingegnere under 35 per il team",
    "Not suitable for disabled", "disabled need not apply",
])
def test_eta_e_salute_dentro_una_frase(testo):
    assert temi_vietati(testo)


def test_un_nome_fatto_di_particelle_si_copre():
    assert copri_nome("Thesis by Van Le on x", "Van Le") == "Thesis by [person] on x"


def test_la_tesi_certa_viene_prima_della_probabile():
    titolo = "A very long invented title here"
    paper = lavoro("Ada Inventati", titolo=titolo)
    probabile = lavoro("Ada Inventati", orcid=O1, **T)
    certa = lavoro("Ada Inventati", orcid=O2, testo=f"Papers: {titolo}.", **T)
    persone, _ = unisci("r", [paper, probabile, certa])
    assert {paper.id, certa.id} in [set(p.firme) for p in persone]


def test_due_nomi_tolti_non_sono_un_coautore_comune():
    a, b = (lavoro("Vera Spezzata", altri=["X Y", TOLTO], ente=ALTRA) for _ in range(2))
    assert esito(a, b) == "separati"


async def test_host_malformato(monkeypatch):
    assert await _pubblico("a..b") is False


@pytest.mark.regola("R11")
@pytest.mark.parametrize(("dubbi", "avvisa"), [(1, False), (2, True)])
def test_un_profilo_che_mescola_persone_si_segnala(dubbi, avvisa):
    from app.dossier import _unione
    from app.modelli import Persona
    p = Persona(ricerca_id="r", id="p", nome="Wei Finto", firme={"a": 0, "b": 0},
                lavori_dubbi=["x", "y"][:dubbi])
    assert any("several people" in n for n in _unione([], p, {}, "en")["note"]) is avvisa


@pytest.mark.regola("R10")
@pytest.mark.parametrize(("fonte", "tipo", "atteso"), [
    ({"display_name": "Archivio Finto", "type": "repository",
      "host_organization": "https://openalex.org/I9"}, "dissertation", ["I9"]),
    ({"display_name": "Zenodo (Finto)", "type": "repository",
      "host_organization": "https://openalex.org/I9"}, "dissertation", []),
    ({"display_name": "Archivio Finto", "type": "repository",
      "host_organization": "https://openalex.org/I9"}, "article", []),
])
def test_l_ente_della_tesi_viene_dal_suo_archivio(fonte, tipo, atteso):
    w = {"id": "https://openalex.org/W1", "display_name": "T", "publication_date": "2025-01-01",
         "type": tipo, "primary_location": {"source": fonte},
         "authorships": [{"raw_author_name": "Ada Prova"}]}
    assert [e.id for e in leggi_lavoro(w, "r", "x").autori[0].enti] == atteso
