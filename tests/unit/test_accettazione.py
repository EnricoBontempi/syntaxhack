"""Le misure di accettazione su una ricerca con persone inventate."""

import pytest

from app.db import Database, adesso
from app.modelli import Persona
from scripts import accettazione


@pytest.fixture
async def db(tmp_path):
    db = await Database.apri(tmp_path / "t.db")
    await db.esegui("INSERT INTO ricerche(id,creata,stato,modo,titolo,testo) "
                    "VALUES('r',?,'finita','completa','CFD','t')", adesso())
    yield db
    await db.chiudi()


async def test_copertura_dei_nomi_attesi(db, tmp_path):
    p = {"ricerca_id": "r", "profili": []}
    await db.salva([
        Persona(id="a", nome="Ada Inventati", stato="in_lista", **p),
        Persona(id="b", nome="Bruno Fittizio", stato="valida", **p),
        Persona(id="c", nome="Carla Immaginaria", stato="esclusa", **p),
    ])
    ruolo = [{"id": "r", "titolo": "CFD"}]
    assert (await accettazione.copertura(db, tmp_path, ruolo))[0] == "da fare"
    f = tmp_path / "cfd.txt"
    f.write_text("cfd\nAda Inventati\nB. Fittizio\nCarla Immaginaria\nNora Assente\nUgo Assente\n")
    assert await accettazione.copertura(db, tmp_path, ruolo) == (
        "sì", "cfd: 3 raccolti e 2 in lista su 5")
    f.write_text("CFD\nAda Inventati\nNora Assente\n")
    assert (await accettazione.copertura(db, tmp_path, ruolo))[0] == "**no**"


def test_ogni_regola_ha_un_test():
    assert [r for r, t in accettazione.regole_provate().items() if not t] == []
