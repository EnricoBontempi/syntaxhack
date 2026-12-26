"""Le sigle dei prompt (L3, R2) non arrivano mai al lettore del dossier."""

import pytest

from app.agenti.base import Sigle
from app.agenti.esame import Fascicolo, sciogli_rimandi
from app.modelli import Autore, Lavoro, Persona, Requisito


def lavoro(id_, titolo):
    return Lavoro(ricerca_id="r", id=id_, fonte="paper", titolo=titolo, data="2025-01-01",
                  url="https://esempio.invalid", autori=[Autore(nome="Ada")],
                  data_lettura="2026-12-26")


@pytest.fixture
def f():
    lavori = {"W1": lavoro("W1", "Primo studio"), "W2": lavoro("W2", "Secondo studio")}
    r = Requisito(ricerca_id="r", id="q", testo="Saldatura laser", tipo="indispensabile",
                  verificabile=True, ordine=0)
    return Fascicolo(persona=Persona(ricerca_id="r", id="p", nome="Ada"), lingua="it",
                     requisiti=[r], lavori=lavori, scelti=[], prove=[],
                     sigle_r=Sigle({"R1": "q"}), sigle_l=Sigle({"L1": "W1", "L2": "W2"}))


@pytest.mark.regola("R6")
def test_sigle_verso_il_dossier(f):
    salvato = f.salvabile(" L1 e L2 mostrano R1; errore in norma L2-norm; L9 non esiste. ")
    assert salvato == ('{{W1}} e {{W2}} mostrano "Saldatura laser"; errore in norma L2-norm; '
                       "L9 non esiste.")
    visto = sciogli_rimandi({"x": [salvato, 3, None]}, {"W1": "P4"}, f.lavori)
    assert visto["x"][0].startswith('[P4] e "Secondo studio" (2025) mostrano')


def test_il_modello_rivede_le_sigle_anche_se_sono_cambiate(f):
    salvato = f.salvabile("L1 regge.")
    f.sigle_l = Sigle({"L1": "W2", "L2": "W1"})
    assert f.con_sigle({"obiezioni": [{"motivo": salvato}]}) == {
        "obiezioni": [{"motivo": "L2 regge."}]}
