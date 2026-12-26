"""La prova di un ente è la riga che nomina quell'ente."""

from types import SimpleNamespace

import pytest

from app.agenti.percorso import prova_storia
from app.modelli import Autore, Lavoro, Persona


@pytest.mark.regola("R6")
def test_chi_firma_con_piu_enti_mostra_la_riga_giusta():
    righe = ["Esempio Institute, Dept. of Flows", "Department of Tests, University of Prova"]
    x = Lavoro(ricerca_id="r", id="W1", fonte="paper", titolo="T", data="2025-01-01",
               url="https://esempio.invalid", autori=[Autore(nome="Ada", affiliazioni=righe)],
               data_lettura="2026-12-26")
    f = SimpleNamespace(persona=Persona(ricerca_id="r", id="p", nome="Ada", firme={"W1": 0}),
                        firma=lambda lavoro: lavoro.autori[0])
    assert prova_storia(f, x, "Works at the University of Prova (2025).").estratto == righe[1]
    assert prova_storia(f, x, "Works at Esempio Institute.").estratto == righe[0]
    assert prova_storia(f, x, "Role not stated.").estratto == righe[0]
