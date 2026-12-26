"""Nessuna chiamata parte se può superare un tetto."""

import asyncio
from datetime import UTC, datetime

import pytest

from app.budget.registro import Prenotazione, Registro, Rifiuto
from app.config import Config
from app.db import Database, adesso


@pytest.fixture
async def registro(tmp_path):
    db = await Database.apri(tmp_path / "t.db")
    for rid, modo in (("r1", "completa"), ("r2", "completa"), ("demo", "demo")):
        await db.esegui(
            "INSERT INTO ricerche(id,creata,stato,modo,titolo,testo) VALUES(?,?,?,?,?,?)",
            rid, adesso(), "in_corso", modo, "t", "t",
        )
    config = Config(dati=tmp_path)
    config.limiti["agenti"] = dict.fromkeys(config.limiti["agenti"], 100.0) | {"redazione": 1.0}
    config.limiti["quota_iniziale"] = {}
    yield Registro(db, config)
    await db.chiudi()


@pytest.mark.regola("R21")
async def test_cinquanta_prenotazioni_insieme_non_superano_il_tetto(registro):
    esiti = await asyncio.gather(
        *(registro.prenota("r1", "competenza", 0.5, f"k{n}") for n in range(50))
    )
    accettate = [e for e in esiti if isinstance(e, Prenotazione)]
    assert len(accettate) == 22  # 12 $ meno 1 $ tenuto per la redazione
    assert all(e == Rifiuto("tetto_ricerca") for e in esiti if isinstance(e, Rifiuto))


@pytest.mark.regola("R21")
@pytest.mark.parametrize(("dove", "motivo"), [
    (("agenti", "competenza"), "tetto_agente"), (("persona", "usd"), "tetto_persona"),
    (("ricerca", "completa", "usd"), "tetto_ricerca"), (("giorno", "usd"), "tetto_giorno"),
])
async def test_ogni_tetto_blocca_da_solo(registro, dove, motivo):
    sezione = registro.limiti
    for pezzo in dove[:-1]:
        sezione = sezione[pezzo]
    sezione[dove[-1]] = 1.3 if motivo == "tetto_ricerca" else 0.3
    primo = await registro.prenota("r1", "competenza", 0.2, "a", persona_id="p")
    secondo = await registro.prenota("r1", "competenza", 0.2, "b", persona_id="p")
    assert isinstance(primo, Prenotazione)
    assert secondo == Rifiuto(motivo)


@pytest.mark.regola("R23")
async def test_un_costo_ignoto_resta_ignoto_e_pesa(registro):
    await registro.prenota("r1", "competenza", 0.4, "a", persona_id="p")
    await registro.chiudi_sconosciuta("a")
    r = await registro.riepilogo("r1")
    assert r["speso_usd"] == 0 and r["sconosciute"] == 1
    assert r["sconosciute_massimo_usd"] == pytest.approx(0.4)
    # Pesa quanto la prenotazione: la persona non ha più spazio per altri 0,1 $.
    assert await registro.prenota("r1", "competenza", 0.1, "b", persona_id="p") == Rifiuto(
        "tetto_persona"
    )


@pytest.mark.regola("R23")
async def test_dopo_un_crash_le_voci_aperte_diventano_ignote(registro):
    await registro.prenota("r1", "competenza", 0.4, "a")
    assert await registro.chiudi_orfane() == 1
    assert (await registro.riepilogo("r1"))["sconosciute"] == 1


async def test_rilasciata_non_pesa(registro):
    await registro.prenota("r1", "competenza", 0.4, "a", persona_id="p")
    await registro.rilascia("a")
    assert isinstance(
        await registro.prenota("r1", "competenza", 0.4, "b", persona_id="p"), Prenotazione
    )


async def test_una_chiave_chiusa_non_si_paga_due_volte(registro):
    await registro.prenota("r1", "competenza", 0.4, "a")
    await registro.chiudi("a", 0.1)
    di_nuovo = await registro.prenota("r1", "competenza", 0.4, "a")
    assert isinstance(di_nuovo, Prenotazione) and di_nuovo.gia_chiusa
    assert (await registro.riepilogo("r1"))["speso_usd"] == pytest.approx(0.1)


@pytest.mark.regola("R22")
async def test_dopo_la_fermata_parte_solo_la_redazione(registro):
    await registro.db.aggiorna_ricerca("r1", fermata=1)
    assert await registro.prenota("r1", "competenza", 0.1, "a") == Rifiuto("fermata")
    assert isinstance(await registro.prenota("r1", "redazione", 0.1, "b"), Prenotazione)


async def test_la_quota_della_redazione_e_sempre_libera(registro):
    for n in range(40):
        await registro.prenota("r1", "competenza", 0.5, f"k{n}")
    assert isinstance(await registro.prenota("r1", "redazione", 0.9, "red"), Prenotazione)


async def test_la_ricerca_iniziale_non_tocca_la_quota_per_lo_scettico(registro):
    registro.limiti["quota_iniziale"] = {"fonte_paper": 0.35}
    await registro.prenota("r1", "fonte_paper", 0.3, "a")
    assert await registro.prenota("r1", "fonte_paper", 0.1, "b") == Rifiuto("tetto_agente")
    assert isinstance(await registro.prenota("r1", "fonte_paper", 0.1, "c", fase="dopo"),
                      Prenotazione)


async def test_il_costo_vero_si_scrive_anche_se_supera_la_prenotazione(registro):
    await registro.prenota("r1", "competenza", 0.1, "a")
    await registro.chiudi("a", 0.2)
    assert (await registro.riepilogo("r1"))["speso_usd"] == pytest.approx(0.2)
    assert await registro.db.riga("SELECT 1 FROM eventi WHERE tipo='superamento'")


async def test_il_giorno_cambia_a_mezzanotte_di_roma(registro):
    assert registro.giorno(datetime(2026, 12, 31, 22, 59, tzinfo=UTC)) == "2026-12-31"
    assert registro.giorno(datetime(2026, 12, 31, 23, 1, tzinfo=UTC)) == "2027-01-01"


async def test_la_demo_ha_il_suo_tetto(registro):
    esiti = [await registro.prenota("demo", "competenza", 0.5, f"d{n}") for n in range(12)]
    assert sum(isinstance(e, Prenotazione) for e in esiti) == 9  # 5 $ meno 0,5 $
