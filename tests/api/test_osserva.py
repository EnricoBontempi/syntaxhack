"""L'attività si segue dal vivo e non racconta nulla che non sia successo."""

import asyncio
import json

from app.finto.vetrina import recita
from app.modelli import Turno
from app.osserva import quadro
from tests.api.test_api import aspetta, entra, nuova, scelti, sito  # noqa: F401
from tests.conftest import TESTO


async def finita(http, **altro):
    rid = await nuova(http, **altro)
    r = await aspetta(http, rid, {"da_confermare"})
    await http.post(f"/api/ricerche/{rid}/conferma", json={"requisiti": scelti(r)})
    return rid, await aspetta(http, rid, {"finita"})


async def test_agenti_archivi_e_scambi(sito):  # noqa: F811
    app, http = sito
    await entra(http)
    rid, fine = await finita(http)
    q = (await http.get(f"/api/ricerche/{rid}/attivita")).json()
    agenti = {a["id"]: a for a in q["agenti"]}
    assert all(a["stato"] == "concluso" and not a["attive"] for a in agenti.values())
    # Ogni turno mostrato è un turno registrato.
    turni = await app.state.sistema.strumenti.db.righe(
        "SELECT json_extract(dati,'$.agente') a, COUNT(*) n FROM turni WHERE ricerca_id=? "
        "AND json_extract(dati,'$.stato')='svolto' GROUP BY 1", rid)
    svolti = {t["a"]: t["n"] for t in turni}
    for a in ("requisiti", "competenza", "percorso", "scettico"):
        assert agenti[a]["svolti"] == svolti[a]
    # Con risposte finte non c'è nessuna spesa vera da mostrare.
    assert all(a["speso_usd"] is None and a["modello"] is None for a in agenti.values())
    assert {a["id"] for a in q["archivi"]} == {"openalex", "hal", "theses_fr"}
    assert all(a["riuscite"] and not a["fallite"] for a in q["archivi"])
    assert q["messaggi"] and all(m["da"] == "scettico" and m["testo"] for m in q["messaggi"])
    salvati = await app.state.sistema.strumenti.db.righe(
        "SELECT id FROM richieste WHERE ricerca_id=? UNION SELECT id FROM obiezioni "
        "WHERE ricerca_id=?", rid, rid)
    assert {m["id"] for m in q["messaggi"]} == {x["id"] for x in salvati}
    nomi = {p["id"]: p["nome"] for p in fine["persone"]}
    assert all(m["nome"] == nomi[m["persona"]] and "{{" not in json.dumps(m)
               for m in q["messaggi"])


async def test_la_demo_mostra_obiezioni_e_risposte(crea):
    m = await crea(copione=recita)
    rid = await m.ricerca()
    q = await quadro(m.s, await m.db.ricerca(rid))
    obiezioni = [x for x in q["messaggi"] if x["tipo"] == "obiezione"]
    assert {x["a"] for x in obiezioni} == {"competenza", "percorso"}
    assert all(x["risposta"] and x["risposta"]["testo"] and x["quando"] for x in obiezioni)
    assert {x["risposta"]["azione"] for x in obiezioni} == {"difende", "corregge"}
    assert all(t.stato == "svolto" for t in await m.db.leggi(Turno, rid))
    assert (await m.dossier(rid))["persone"]


async def test_registro_a_pagine(sito):  # noqa: F811
    _, http = sito
    await entra(http)
    rid, _ = await finita(http)
    trovati, prima = [], None
    while True:
        via = f"/api/ricerche/{rid}/registro?limite=150" + (f"&prima={prima}" if prima else "")
        pagina = (await http.get(via)).json()
        trovati = pagina["eventi"] + trovati
        prima = trovati[0]["id"]
        if not pagina["altri"]:
            break
    ids = [e["id"] for e in trovati]
    assert ids == sorted(set(ids)) and len(ids) > 150
    tipi = {e["tipo"] for e in trovati}
    assert {"inizio", "in_linea", "turno", "fine", "consulta", "passo"} <= tipi


    def chi(e):
        return e["agente"], e["giro"], e.get("persona")

    # Chi inizia finisce.
    inizi = {chi(e) for e in trovati if e["tipo"] == "inizio"}
    assert inizi == {chi(e) for e in trovati if e["tipo"] in ("turno", "fine")}


async def test_chi_sta_lavorando_si_vede(crea):
    """Un turno iniziato e non finito è attivo; dopo una ripresa non lo è più."""
    from app.finto.copione import rispondi

    via = asyncio.Event()

    async def lento(d):
        if d.agente == "requisiti":
            await via.wait()
        return rispondi(d)

    m = await crea(copione=lento)
    rid = await m.esecutore.nuova("Ruolo", TESTO, "demo")
    for _ in range(200):
        q = await quadro(m.s, await m.db.ricerca(rid))
        chi = next(a for a in q["agenti"] if a["id"] == "requisiti")
        if chi["stato"] == "attivo":
            break
        await asyncio.sleep(0.01)
    assert chi["stato"] == "attivo" and chi["attive"][0]["stato"] == "attivo"
    assert next(a for a in q["agenti"] if a["id"] == "scettico")["stato"] == "non_partito"
    await m.db.evento(rid, "ripresa")
    q = await quadro(m.s, await m.db.ricerca(rid))
    assert not next(a for a in q["agenti"] if a["id"] == "requisiti")["attive"]
    via.set()
    await m.esecutore.aspetta(rid)


async def test_una_fonte_guasta_si_vede(crea):
    m = await crea(guaste=("openalex",))
    rid = await m.ricerca("demo")
    q = await quadro(m.s, await m.db.ricerca(rid))
    openalex = next(a for a in q["archivi"] if a["id"] == "openalex")
    assert openalex["fallite"] and openalex["ultimo_errore"] and not openalex["riuscite"]


async def test_scheda_provvisoria(sito):  # noqa: F811
    _, http = sito
    await entra(http)
    rid, fine = await finita(http)
    for p in fine["persone"][:3]:
        r = await http.get(f"/api/ricerche/{rid}/persone/{p['id']}")
        assert r.status_code == 200, r.text
        assert r.json()["scheda"]["nome"] == p["nome"]
    assert (await http.get(f"/api/ricerche/{rid}/persone/nessuno")).status_code == 404
    fuori = (await http.get(f"/api/ricerche/{rid}/escluse")).json()["persone"]
    esclusa = next(p for p in fuori if p["stato"] == "esclusa")
    assert (await http.get(f"/api/ricerche/{rid}/persone/{esclusa['id']}")).status_code == 404


async def test_scheda_di_chi_non_e_ancora_esaminato(sito):  # noqa: F811
    app, http = sito
    await entra(http)
    rid, fine = await finita(http)
    db = app.state.sistema.strumenti.db
    pid = fine["persone"][0]["id"]
    for t in ("affermazioni", "pareri", "obiezioni", "richieste", "turni"):
        await db.esegui(f"DELETE FROM {t} WHERE ricerca_id=? AND persona_id=?", rid, pid)
    r = await http.get(f"/api/ricerche/{rid}/persone/{pid}")
    assert r.status_code == 200, r.text
    assert all(q["esito"] is None for q in r.json()["scheda"]["requisiti"])
