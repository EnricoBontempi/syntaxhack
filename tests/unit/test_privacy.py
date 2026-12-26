"""Scadenza a 90 giorni e lista di esclusione. La rimozione dall'interfaccia sta in test_api."""

from datetime import UTC, datetime, timedelta

import pytest

from app.modelli import PeriodoEnte, Persona
from app.privacy import Esclusi, cancella_vecchi, escludi, rimuovi


@pytest.mark.regola("R28")
async def test_dopo_novanta_giorni_non_resta_nulla(crea):
    m = await crea()
    vecchia, nuova = await m.ricerca(), await m.ricerca("demo")
    data = (datetime.now(UTC) - timedelta(days=91)).isoformat(timespec="seconds")
    await m.db.esegui("UPDATE ricerche SET creata=? WHERE id=?", data, vecchia)
    assert await cancella_vecchi(m.db, m.s.config.dati) == 1
    tabelle = [r["name"] for r in await m.db.righe(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite%'")]
    for t in tabelle:
        colonne = {r["name"] for r in await m.db.righe(f"PRAGMA table_info({t})")}
        if "ricerca_id" in colonne and t != "spesa":
            assert not await m.db.riga(f"SELECT 1 FROM {t} WHERE ricerca_id=?", vecchia), t
    assert await m.db.ricerca(nuova)


@pytest.mark.regola("R28")
@pytest.mark.parametrize(("nome", "ente", "profili", "orcid", "via"), [
    ("Ugo Cancellato", "", [], "", True), ("U. Cancellato", "", [], "", True),
    ("Ugo Cancellato", "Altrove University", [], "", False),
    ("Ugo Cancellato", "University of Prova", [], "", True),
    ("Altro Nome", "", ["A000000777"], "", True),
    ("Altro Nome", "", [], "0000-0000-0000-0777", True), ("Altro Nome", "", [], "", False),
])
async def test_chi_e_escluso(crea, nome, ente, profili, orcid, via):
    m = await crea()
    await escludi(m.db, "Ugo Cancellato", id_autori=["A000000777"],
                  orcid="0000-0000-0000-0777", enti=["University of Prova"])
    p = Persona(ricerca_id="r", id="p", nome=nome, profili=profili, orcid=orcid,
                enti=[PeriodoEnte(nome=ente)] if ente else [])
    assert (await Esclusi.carica(m.db)).comprende(p) is via


@pytest.mark.regola("R28")
async def test_rimossa_anche_se_citata_da_altri_e_nei_file(crea):
    m = await crea()
    await m.ricerca()
    registrazione = m.s.config.dati / "cassette" / "openalex" / "x.json"
    registrazione.parent.mkdir(parents=True)
    registrazione.write_text('{"autore": "Cancellato, Ugo"}', "utf-8")
    await rimuovi(m.db, m.s.config.dati, "Ugo Cancellato")
    assert not registrazione.exists()
    await m.db.conn.commit()
    for f in m.s.config.dati.rglob("*"):
        if f.is_file():
            assert b"Ugo Cancellato" not in f.read_bytes() or f.name.startswith("talent.db")
    # Nel file resta solo la voce della lista di esclusione, che serve a non farla tornare.
    assert len(await m.db.righe("SELECT 1 FROM esclusi")) == 1
