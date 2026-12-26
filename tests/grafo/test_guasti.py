"""Fonti spente, budget finiti, fermate: gli stati devono dire la verità."""

import asyncio

import pytest

from app.finto.copione import rispondi
from app.modelli import Affermazione, Persona, StatoRequisito, Turno


@pytest.mark.regola("R8", "R9")
@pytest.mark.parametrize(("guasta", "fonte", "altra"), [
    ("openalex_paper", "paper", "tesi"), (None, "tesi", "paper"),
])
async def test_una_fonte_spenta(crea, guasta, fonte, altra):
    guaste = (guasta,) if guasta else ("openalex_tesi", "hal", "theses_fr")
    m = await crea(guaste=guaste)
    rid = await m.ricerca()
    assert await m.stato(rid) == "finita"
    stati = {(s.requisito_id, s.fonte): s.stato for s in await m.db.leggi(StatoRequisito, rid)}
    assert {v for (_, f), v in stati.items() if f == fonte} == {"errore"}
    assert "errore" not in {v for (_, f), v in stati.items() if f == altra}
    d = await m.dossier(rid)
    assert any("was not consulted" in x for x in d["limiti"])
    for p in d["persone"]:
        for r in p["requisiti"]:
            if r.get("verificabile", True):
                assert r["fonti"][fonte] in ("errore", "trovato")


@pytest.mark.regola("R9")
async def test_un_archivio_solo_spento_riduce_la_copertura(crea):
    m = await crea(guaste=("hal", "theses_fr"))
    rid = await m.ricerca()
    limiti = " ".join((await m.dossier(rid))["limiti"])
    assert "Reduced thesis coverage: HAL, theses.fr" in limiti
    assert "was not consulted" not in limiti


@pytest.mark.regola("R8")
async def test_tutte_spente_nessun_candidato(crea):
    m = await crea()
    rid = await m.nuova()
    m.fonti.guaste |= {"openalex", "hal", "theses_fr"}
    await m.conferma(rid)
    assert await m.stato(rid) == "senza_fonti"
    assert await m.db.leggi(Persona, rid) == []
    assert not await m.db.riga("SELECT 1 FROM dossier WHERE ricerca_id=?", rid)


@pytest.mark.regola("R21", "R22")
@pytest.mark.parametrize("agente", [
    "requisiti", "fonte_paper", "fonte_tesi", "scrematura", "competenza", "percorso", "scettico",
    "redazione",
])
async def test_budget_esaurito_per_ogni_agente(crea, agente):
    m = await crea(**{f"agenti__{agente}": 0.0})
    rid = await m.nuova()
    if agente == "requisiti":
        assert await m.stato(rid) == "non_partita"
        return
    await m.conferma(rid)
    assert await m.stato(rid) == "finita"
    assert m.chiamate(agente) == [] or agente.startswith("fonte")
    d = await m.dossier(rid)
    turni = [t for t in await m.db.leggi(Turno, rid) if t.agente == agente]
    assert all(t.stato == "non_svolto" and t.motivo == "tetto_agente" for t in turni)
    if agente in ("competenza", "percorso", "scettico"):
        assert turni and d["persone"] == []
        assert any("not fully examined" in x and "agent budget used up" in x
                   for x in d["limiti"])
    if agente in ("scrematura", "redazione"):
        assert d["persone"]  # si va avanti, con l'ordine del codice o con le frasi di riserva
        assert all(p["perche_lei"] and p["da_citare"] for p in d["persone"])
    if agente.startswith("fonte"):
        stati = {s.stato for s in await m.db.leggi(StatoRequisito, rid)
                 if s.fonte == agente.removeprefix("fonte_")}
        assert "non_trovato" not in stati
    r = await m.s.registro.riepilogo(rid)
    assert r["per_agente"].get(agente, 0) == 0


@pytest.mark.regola("R21")
async def test_tetto_della_ricerca_dossier_parziale(crea):
    m = await crea(ricerca__completa__usd=1.6)
    rid = await m.ricerca()
    d = await m.dossier(rid)
    r = await m.s.registro.riepilogo(rid)
    assert r["speso_usd"] <= 1.6
    assert await m.stato(rid) == "finita"
    if any(p.stato != "valida" for p in await m.db.leggi(Persona, rid) if p.stato == "in_lista"):
        assert any("search cap" in x or "examined" in x for x in d["limiti"])


@pytest.mark.regola("R22")
async def test_fermata_a_meta(crea):
    m = None
    viste = 0

    async def copione(d):
        nonlocal viste
        if d.agente == "scettico" and d.giro == "1":
            viste += 1
            if viste == 3:
                await m.esecutore.ferma(rid)
        return rispondi(d)

    m = await crea(copione)
    rid = await m.nuova()
    await m.conferma(rid)
    assert await m.stato(rid) == "finita"
    d = await m.dossier(rid)
    assert any("Partial dossier: search stopped by the user" in x for x in d["limiti"])
    turni = await m.db.leggi(Turno, rid)
    assert any(t.motivo == "fermata" for t in turni)
    for p in d["persone"]:
        assert p["requisiti"]


@pytest.mark.regola("R17", "R14", "R22")
async def test_scettico_senza_risposta_valida_la_persona_non_entra(crea):
    vittima = []

    def copione(d):
        r = rispondi(d)
        if d.agente == "scettico" and d.giro == "1":
            vittima.append(d.persona_id)
            if d.persona_id == vittima[0]:
                r["pareri"] = r["pareri"][1:]  # manca un parere, anche alla riprova
        return r

    m = await crea(copione)
    rid = await m.ricerca()
    p = await m.db.leggi_uno(Persona, rid, vittima[0])
    assert p.stato == "non_valida" and "invalid model answer" in p.motivo
    assert vittima[0] not in {x["id"] for x in (await m.dossier(rid))["persone"]}


@pytest.mark.regola("R13")
async def test_un_dubbio_di_identita_aperto_esclude(crea):
    def copione(d):
        r = rispondi(d)
        if d.agente == "scettico":
            for p in r["pareri"]:
                if p["oggetto"] == "identita":
                    p.update(valore="contesto", motivo="Two unrelated fields.")
            if d.giro == "1":
                r["obiezioni"] = [{"oggetto": "identita", "motivo": "Two unrelated fields.",
                                   "esito_proposto": None}]
            for c in r["chiusure"]:
                c["risolta"] = False
            if d.giro != "1":
                r["obiezioni"] = r["richieste"] = []
        return r

    m = await crea(copione)
    rid = await m.ricerca()
    d = await m.dossier(rid)
    assert d["persone"] == []
    assert any("may belong to different people" in x["motivo"] for x in d["escluse_dopo_esame"])


async def test_estratto_inventato_scartato(crea):
    def copione(d):
        r = rispondi(d)
        if d.agente == "fonte_paper":
            for e in r["estratti"]:
                e["estratto"] = "This sentence is not in any abstract at all."
        if d.agente == "competenza" and d.giro == "1":
            r["esiti"][0]["prove"] = [{"lavoro": "L1", "estratto": "Nor is this sentence."}]
            r["esiti"][0]["esito"] = "dimostrato"
        return r

    m = await crea(copione)
    rid = await m.ricerca()
    ricerca = await m.db.ricerca(rid)
    assert ricerca["dati"]["lettura_paper"]["estratti"] == 0
    assert ricerca["dati"]["lettura_paper"]["scartati"] > 0
    assert await m.db.leggi(Affermazione, rid) == [
        a for a in await m.db.leggi(Affermazione, rid) if a.agente != "competenza"
    ]


async def test_un_guasto_nostro_si_riprende(crea, monkeypatch):
    from app.agenti import scrematura

    vera, volte = scrematura.crea_lista, []

    async def rotta(*a):
        volte.append(1)
        if len(volte) <= 3:
            raise RuntimeError("guasto finto")
        return await vera(*a)

    monkeypatch.setattr(scrematura, "crea_lista", rotta)
    vero = asyncio.sleep
    monkeypatch.setattr("app.grafo.esecutore.asyncio.sleep", lambda s: vero(0))
    m = await crea()
    rid = await m.nuova()
    await m.conferma(rid)
    assert await m.stato(rid) == "guasta"
    prima = len(m.modelli.chiamate)
    assert await m.esecutore.riprova(rid)
    await m.esecutore.aspetta(rid)
    assert await m.stato(rid) == "finita"
    assert len([d for d in m.modelli.chiamate[prima:] if d.agente == "fonte_paper"
                and d.giro.startswith("lettura-") and d.persona_id is None]) == 0
