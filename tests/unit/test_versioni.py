"""Preprint, atti e articolo dello stesso studio valgono come una prova sola."""

import pytest

from app.modelli import Autore, Lavoro
from app.unione.regole import unisci_versioni


def lavoro(id_, data, doi="", nome="Ada Inventati", titolo="A new wall model for separated flows",
           **altro):
    return Lavoro(ricerca_id="r", id=id_, fonte="paper", titolo=titolo, data=data, doi=doi,
                  url=f"https://esempio.invalid/{id_}", testo="Testo.",
                  autori=[Autore(nome=nome)], data_lettura="2026-12-26", **altro)


@pytest.mark.regola("R6")
def test_resta_la_versione_pubblicata_con_i_dati_del_preprint():
    cambiati, tolti = unisci_versioni([
        lavoro("W1", "2024-11-02", "10.48550/arxiv.0000.1", arxiv="0000.1", requisiti=["a"]),
        lavoro("W2", "2025-06-01", "10.0/pubblicato", nome="A. Inventati", requisiti=["b"]),
    ])
    assert tolti == {"W1"}
    assert (cambiati[0].id, cambiati[0].arxiv, cambiati[0].requisiti) == ("W2", "0000.1",
                                                                          ["a", "b"])


@pytest.mark.parametrize("altro", [
    dict(nome="Bruno Fittizio"),
    dict(data="2020-01-01"),
    dict(titolo="A new wall model for attached flows"),
])
def test_studi_diversi_restano_due(altro):
    dati = {"data": "2024-01-01"} | altro
    assert unisci_versioni([lavoro("W1", "2025-01-01"), lavoro("W2", **dati)]) == ([], set())


def test_un_titolo_generico_non_basta():
    due = [lavoro("W1", "2025-01-01", titolo="Preface"), lavoro("W2", "2025-01-01",
                                                               titolo="Preface")]
    assert unisci_versioni(due) == ([], set())
