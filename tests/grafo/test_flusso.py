"""Il percorso intero, dalla job description al dossier."""

import asyncio
import json

import pytest

from app.agenti import base
from app.finto.copione import rispondi
from app.modelli import (
    Affermazione,
    Lavoro,
    Obiezione,
    Parere,
    Persona,
    Prova,
    Requisito,
    Richiesta,
    StatoRequisito,
    Turno,
)
from app.testi import estratto_presente, normalizza


@pytest.mark.regola("R1")
async def test_prima_della_conferma_nessuna_persona(crea):
    m = await crea()
    rid = await m.nuova()
    assert await m.stato(rid) == "da_confermare"
    assert await m.db.leggi(Lavoro, rid) == []
    # Prima della conferma si contano i lavori, non si leggono: nessun nome arriva.
    assert all(r.url.params.get("per_page") == "1" for r in m.fonti.richieste)


@pytest.mark.regola("R24", "R13")
async def test_dalla_job_description_al_dossier(crea):
    m = await crea()
    rid = await m.ricerca()
    assert await m.stato(rid) == "finita"
    d = await m.dossier(rid)
    assert 5 <= len(d["persone"]) <= 10
    for p in d["persone"]:
        ind = [r for r in p["requisiti"] if r["tipo"] == "indispensabile"]
        assert sum(r["esito"] == "dimostrato" for r in ind) * 2 >= len(ind)


@pytest.mark.regola("R6", "R7")
async def test_ogni_affermazione_ha_prove_complete_e_vere(crea):
    m = await crea()
    rid = await m.ricerca()
    lavori = {x.id: x for x in await m.db.leggi(Lavoro, rid)}
    prove = {p.id: p for p in await m.db.leggi(Prova, rid)}
    affermazioni = await m.db.leggi(Affermazione, rid)
    assert affermazioni
    for a in affermazioni:
        assert a.prove or a.esito == "non_trovato"
        assert all(i in prove for i in a.prove)
    for p in prove.values():
        assert p.url and p.data_fonte and p.data_lettura
        if p.campo == "riassunto":
            assert estratto_presente(p.estratto, base.testo_lavoro(lavori[p.lavoro_id]))
    d = await m.dossier(rid)
    for persona in d["persone"]:
        mostrate = {p["id"] for p in persona["prove"]}
        for r in persona["requisiti"]:
            assert r["esito"] in ("dimostrato", "parziale", "non_trovato", None)
            assert set(r["prove"]) <= mostrate
            assert bool(r["prove"]) == (r["esito"] in ("dimostrato", "parziale"))
    testo = json.dumps(d)
    assert "score" not in testo and "punteggio" not in testo


@pytest.mark.regola("R12")
async def test_ogni_escluso_ha_un_motivo(crea):
    m = await crea()
    rid = await m.ricerca()
    persone = await m.db.leggi(Persona, rid)
    assert {p.stato for p in persone} >= {"esclusa", "valida"}
    for p in persone:
        assert p.stato != "raccolta"
        if p.stato in ("esclusa", "non_valida"):
            assert p.motivo.strip()


@pytest.mark.regola("R15")
async def test_le_due_fonti_partono_insieme(crea):
    in_volo, massimo = set(), []

    async def lento(d):
        if d.agente in ("fonte_paper", "fonte_tesi"):
            in_volo.add(d.agente)
            await asyncio.sleep(0.05)
            massimo.append(len(in_volo))
            in_volo.discard(d.agente)
        return rispondi(d)

    m = await crea(lento)
    rid = await m.ricerca()
    assert max(massimo) == 2
    stati = await m.db.leggi(StatoRequisito, rid)
    assert {s.fonte for s in stati} == {"paper", "tesi"}


@pytest.mark.regola("R16")
async def test_competenza_e_percorso_non_si_vedono(crea):
    def marcato(d):
        r = rispondi(d)
        if d.agente == "competenza" and d.giro == "1":
            for e in r["esiti"]:
                e["motivo"] = "SEGNO-COMPETENZA"
        if d.agente == "percorso" and d.giro == "1":
            r["ruolo"] = "SEGNO-PERCORSO"
        return r

    m = await crea(marcato)
    await m.ricerca()
    assert m.chiamate("competenza") and m.chiamate("percorso")
    assert not any("SEGNO-PERCORSO" in d.testo_completo for d in m.chiamate("competenza"))
    assert not any("SEGNO-COMPETENZA" in d.testo_completo for d in m.chiamate("percorso"))
    # Lo scettico invece li vede entrambi.
    assert all("SEGNO-PERCORSO" in d.testo_completo and "SEGNO-COMPETENZA" in d.testo_completo
               for d in m.chiamate("scettico") if d.giro == "1")


@pytest.mark.regola("R17")
async def test_lo_scettico_si_esprime_su_tutto(crea):
    m = await crea()
    rid = await m.ricerca()
    indispensabili = {r.id for r in await m.db.leggi(Requisito, rid)
                      if r.tipo == "indispensabile" and r.verificabile}
    pareri = await m.db.leggi(Parere, rid)
    esaminate = {p.id for p in await m.db.leggi(Persona, rid)
                 if p.stato in ("valida", "non_valida")}
    assert esaminate
    for pid in esaminate:
        assert {p.oggetto for p in pareri if p.persona_id == pid and p.giro == 1} == (
            indispensabili | {"identita"}
        )


@pytest.mark.regola("R27")
async def test_nessun_nome_nei_prompt_e_nei_checkpoint(crea, tmp_path):
    m = await crea()
    rid = await m.nuova()
    await m.conferma(rid)
    nomi = [normalizza(p.nome) for p in await m.db.leggi(Persona, rid)]
    protagonisti = [n for n in nomi if not n.startswith("coautore")]
    assert len(protagonisti) > 15
    for d in m.modelli.chiamate:
        testo = normalizza(d.dati + d.compito)
        for n in protagonisti:
            if len(n.split()) > 1:
                assert f" {n} " not in f" {testo} ", (d.agente, n)


@pytest.mark.regola("R20")
async def test_ogni_turno_e_registrato(crea):
    m = await crea()
    rid = await m.ricerca()
    turni = await m.db.leggi(Turno, rid)
    per_agente = {t.agente for t in turni}
    assert per_agente == {"requisiti", "fonte_paper", "fonte_tesi", "scrematura", "competenza",
                          "percorso", "scettico", "redazione"}
    assert len({t.id for t in turni}) == len(turni)


@pytest.mark.regola("R14")
async def test_secondo_gruppo_solo_con_meno_di_cinque_validi(crea):
    m = await crea()
    rid = await m.ricerca()
    primo = [d for d in m.chiamate("competenza") if d.giro == "1"]
    assert len(primo) == 10  # ne bastavano: niente secondo gruppo

    def severo(d):
        r = rispondi(d)
        if d.agente == "competenza" and d.giro == "1":
            for e in r["esiti"][1:]:
                e.update(esito="non_trovato", prove=[])
        if d.agente == "competenza" and d.giro != "1":
            r["revisioni"] = []
        return r

    altro = await crea(severo, cartella="severo")
    rid = await altro.ricerca()
    assert len({d.persona_id for d in altro.chiamate("competenza")}) == 20
    d = await altro.dossier(rid)
    assert d["persone"] == [] and "No one meets the threshold" in " ".join(d["limiti"])
    assert await altro.stato(rid) == "finita"


@pytest.mark.regola("R18", "R19", "R8")
async def test_scambi_mai_piu_di_due_e_disaccordo_prudente(crea):
    def testardo(d):
        """Lo scettico contesta sempre il primo requisito; competenza difende sempre."""
        r = rispondi(d)
        if d.agente == "scettico":
            compito = json.loads(d.compito.split("\n\nLa risposta")[0])
            primo = compito["requisiti"][0]["id"]
            dati = json.loads(d.dati.removeprefix("<dati>\n").removesuffix("\n</dati>"))
            esito = next(e["esito"] for e in dati["esiti_attuali"] if e["requisito"] == primo)
            r["richieste"] = []
            for c in r["chiusure"]:
                c["risolta"] = False
            if esito == "dimostrato":
                for p in r["pareri"]:
                    if p["oggetto"] == primo:
                        p["valore"] = "contesto"
                r["obiezioni"] = [] if compito["ultimo_scambio"] else [
                    {"oggetto": primo, "motivo": "Too generic.", "esito_proposto": "parziale"}
                ]
        if d.agente == "competenza" and d.giro.startswith("dopo"):
            prime = {e["requisito"]: e for e in json.loads(d.compito)["esiti_attuali"]}
            for x, o in zip(r["risposte"], json.loads(d.compito)["obiezioni"], strict=True):
                x.update(azione="difende", esito=prime[o["requisito"]]["esito"])
        return r

    m = await crea(testardo)
    rid = await m.ricerca()
    obiezioni = await m.db.leggi(Obiezione, rid)
    assert {o.scambio for o in obiezioni} == {1, 2}
    giri = {d.giro for d in m.chiamate("scettico")}
    assert giri == {"1", "2", "3"}
    d = await m.dossier(rid)
    abbassati = [r for p in d["persone"] for r in p["requisiti"] if r["abbassato"]]
    assert abbassati and all(r["esito"] == "parziale" for r in abbassati)
    assert all(any(x["stato"] == "aperta" and x["risposta"] for x in p["dubbi"])
               for p in d["persone"] if any(r["abbassato"] for r in p["requisiti"]))


async def test_la_prova_nuova_alza_l_esito(crea):
    """Il testo completo su arXiv mostra ciò che il riassunto non dice."""
    from app.finto.persone import ORA, Opera

    solo = [Opera("901", [("Anna Unica", "A000000901", "prova")], "LT", ORA, arxiv="0000.00901",
                  testo_completo=["The authors ported the discontinuous Galerkin code to GPU "
                                  "clusters."])]
    m = await crea(opere=solo)
    rid = await m.ricerca()
    richieste = await m.db.leggi(Richiesta, rid)
    assert {q.stato for q in richieste} == {"trovato", "non_trovato"}
    prove = [p for p in await m.db.leggi(Prova, rid) if p.campo == "testo_completo"]
    assert prove and prove[0].url.startswith("https://arxiv.org/html/")
    a = [a for a in await m.db.leggi(Affermazione, rid) if set(a.prove) & {p.id for p in prove}]
    assert [x.esito for x in a if x.tipo == "esito"] == ["dimostrato"]


@pytest.mark.regola("R3")
async def test_il_settore_viene_dalla_job_description(crea):
    from app.config import RADICE

    codice = "\n".join(
        f.read_text("utf-8").lower() for f in (RADICE / "app").rglob("*")
        if f.suffix in (".py", ".md") and "finto" not in f.parts and "__pycache__" not in f.parts
    )
    for parola in ("turbolen", "turbulen", "plasma", "navier", "tokamak", "fluidodinamic"):
        assert parola not in codice, parola
