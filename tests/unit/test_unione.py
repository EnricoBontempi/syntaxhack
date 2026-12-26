"""Trenta coppie inventate con l'esito atteso: chi si unisce, chi no, e perché."""

import pytest

from app.modelli import Autore, Ente, Lavoro
from app.unione.nomi import compatibili, da_mostrare, per_esteso
from app.unione.regole import confronta, profili_da, unisci

UNI, ALTRA = Ente(id="I1", nome="University of Prova"), Ente(id="I2", nome="Esempio Institute")
_n = 0


def lavoro(nome, *, fonte="paper", anno=2025, ente=UNI, orcid="", altri=(), relatori=(),
           temi=("T1",), testo="", titolo="", id_autore="", corr=False, i=0, in_corso=False):
    global _n
    _n += 1
    autore = Autore(nome=nome, id_autore=id_autore or (f"A{_n}" if fonte == "paper" else ""),
                    orcid=orcid, posizione="primo", corrispondente=corr,
                    enti=[ente] if ente else [])
    coautori = [Autore(nome=n, id_autore=f"C-{n}", posizione="medio", enti=[UNI]) for n in altri]
    return Lavoro(
        ricerca_id="r", id=f"W{_n:04d}", fonte=fonte, titolo=titolo or f"Invented work number {_n}",
        data=f"{anno}-01-01", url="https://esempio.invalid", testo=testo, temi=list(temi),
        relatori=list(relatori), in_corso=in_corso, autori=[autore, *coautori],
        data_lettura="2026-12-26",
    )


def esito(a: Lavoro, b: Lavoro, tema_escluso="") -> str:
    """Esito del confronto tra i profili di due lavori (la tesi, se c'è, per prima)."""
    a, b = (a, b) if a.fonte == "tesi" else (b, a)
    pa, pb = profili_da([a])[0], profili_da([b])[0]
    return confronta(pa, pb, tema_escluso).esito


O1, O2 = "0000-0000-0000-0001", "0000-0000-0000-0002"
T = {"fonte": "tesi"}
COPPIE = [
    ("stesso orcid", lavoro("Ada Inventati", orcid=O1, **T), lavoro("A. Inventati", orcid=O1),
     "certa"),
    ("orcid diversi, tutto il resto uguale",
     lavoro("Ada Inventati", orcid=O1, altri=["X Y", "Z W"], **T),
     lavoro("Ada Inventati", orcid=O2, altri=["X Y", "Z W"]), "separati"),
    ("la tesi elenca il paper",
     lavoro("Bruno Fittizio", ente=ALTRA, testo="Papers: A very long invented title here.", **T),
     lavoro("Bruno Fittizio", titolo="A very long invented title here"), "certa"),
    ("titolo citato troppo corto", lavoro("Bruno Fittizio", ente=ALTRA, testo="Flow past.",
                                          temi=(), **T),
     lavoro("Bruno Fittizio", titolo="Flow past", temi=()), "separati"),
    ("la tesi elenca il paper di un altro nome",
     lavoro("Bruno Fittizio", testo="A very long invented title here", **T),
     lavoro("Carla Altra", titolo="A very long invented title here"), "separati"),
    ("nome, ente e anni", lavoro("Carla Immaginaria", temi=(), **T),
     lavoro("Carla Immaginaria", temi=()), "probabile"),
    ("nome, relatore e anni", lavoro("Dario Supposto", ente=ALTRA, relatori=["Rita Guida"],
                                     temi=(), **T),
     lavoro("Dario Supposto", altri=["R. Guida"], temi=()), "probabile"),
    ("nome, ente e tema", lavoro("Carla Immaginaria", anno=2020, **T),
     lavoro("Carla Immaginaria", anno=2021), "probabile"),
    ("nome e solo ente", lavoro("Carla Immaginaria", anno=2020, temi=(), ente=UNI, **T),
     lavoro("Carla Immaginaria", anno=2013, temi=()), "separati"),
    ("nome e solo tema", lavoro("Elena Ipotetica", anno=2016, ente=ALTRA, **T),
     lavoro("Elena Ipotetica"), "separati"),
    ("nome e solo anni", lavoro("Fabio Teorico", ente=ALTRA, temi=(), **T),
     lavoro("Fabio Teorico", temi=()), "separati"),
    ("nome, tema e anni: non bastano", lavoro("Fabio Teorico", ente=ALTRA, **T),
     lavoro("Fabio Teorico"), "separati"),
    ("nome e solo relatore", lavoro("Dario Supposto", anno=2018, ente=ALTRA, temi=(),
                                    relatori=["Rita Guida"], **T),
     lavoro("Dario Supposto", altri=["Rita Guida"], temi=()), "separati"),
    ("solo il nome", lavoro("Gina Doppia", anno=2016, ente=ALTRA, temi=(), **T),
     lavoro("Gina Doppia", temi=()), "separati"),
    ("cognome diverso", lavoro("Ada Inventati", **T), lavoro("Ada Inventato"), "separati"),
    ("nome diverso", lavoro("Ada Inventati", **T), lavoro("Aldo Inventati"), "separati"),
    ("iniziale con ente e anni: serve anche una persona", lavoro("Karla Modelli", **T),
     lavoro("K. Modelli"), "separati"),
    ("iniziale con ente, relatore e anni",
     lavoro("Karla Modelli", relatori=["Rita Guida"], **T),
     lavoro("K. Modelli", altri=["Rita Guida"]), "probabile"),
    ("iniziale sbagliata", lavoro("Karla Modelli", relatori=["Rita Guida"], **T),
     lavoro("L. Modelli", altri=["Rita Guida"]), "separati"),
    ("accenti", lavoro("José Núñez", **T), lavoro("Jose Nunez"), "probabile"),
    ("cognome, nome", lavoro("Prova, Lucia", **T), lavoro("Lucia Prova"), "probabile"),
    # Due cognomi uguali per esteso più l'iniziale: non è una semplice iniziale.
    ("cognome composto", lavoro("José Núñez-Prova", **T), lavoro("J. Nunez Prova"), "probabile"),
    ("secondo nome in più", lavoro("Lucia Maria Prova", **T), lavoro("Lucia Prova"), "probabile"),
    ("trattino nel nome", lavoro("Xiao-Ming Finto", **T), lavoro("Xiaoming Finto"), "probabile"),
    ("docente con lavori di vent'anni prima", lavoro("Ivo Navigato", ente=UNI, **T),
     lavoro("Ivo Navigato", anno=2005), "separati"),
    ("due paper, stesso ente e tema: possibile omonimia", lavoro("Wei Finto"),
     lavoro("Wei Finto"), "separati"),
    ("due paper con due coautori in comune", lavoro("Vera Spezzata", altri=["X Y", "Z W"]),
     lavoro("Vera Spezzata", altri=["X Y", "Z W"]), "probabile"),
    ("due paper con un solo coautore", lavoro("Vera Spezzata", altri=["X Y"], ente=ALTRA),
     lavoro("Vera Spezzata", altri=["X Y"]), "separati"),
    ("due paper con lo stesso orcid", lavoro("Vera Spezzata", orcid=O1, ente=ALTRA),
     lavoro("Vera Spezzata", orcid=O1), "certa"),
    ("tesi in corso con paper successivi",
     lavoro("Nora Dottoranda", anno=2024, in_corso=True, temi=(), **T),
     lavoro("Nora Dottoranda", anno=2026, temi=()), "probabile"),
]


@pytest.mark.regola("R10")
@pytest.mark.parametrize(("caso", "a", "b", "atteso"), COPPIE, ids=[c[0] for c in COPPIE])
def test_coppie(caso, a, b, atteso):
    assert esito(a, b) == atteso


def test_sono_trenta():
    assert len(COPPIE) == 30


@pytest.mark.regola("R10")
def test_il_tema_comune_a_tutti_non_e_un_indizio():
    # Stesso ente e stesso tema, anni lontani: il tema decide, quindi deve essere specifico.
    a, b = lavoro("Carla Immaginaria", anno=2020, **T), lavoro("Carla Immaginaria", anno=2015)
    assert esito(a, b) == "probabile"
    assert esito(a, b, tema_escluso="T1") == "separati"


@pytest.mark.regola("R11")
def test_due_candidati_per_la_stessa_tesi_restano_separati_e_segnalati():
    lavori = [lavoro("Hugo Esempi", temi=(), **T), lavoro("Hugo Esempi", temi=()),
              lavoro("Hugo Esempi", temi=())]
    persone, unioni = unisci("r", lavori)
    assert len(persone) == 3
    assert unioni and all(u.esito == "separati" and u.segnalata for u in unioni)


def test_un_profilo_misto_perde_i_lavori_scollegati():
    comune = {"id_autore": "A7"}
    lavori = [lavoro("Mario Miscuglio", altri=["X Y"], **comune),
              lavoro("Mario Miscuglio", altri=["X Y"], **comune),
              lavoro("Mario Miscuglio", ente=Ente(id="I9", nome="Altrove"), **comune)]
    persone, _ = unisci("r", lavori)
    mario = next(p for p in persone if p.nome == "Mario Miscuglio")
    assert set(mario.firme) == {lavori[0].id, lavori[1].id}
    assert mario.lavori_dubbi == [lavori[2].id]


def test_l_unione_non_dipende_dall_ordine():
    lavori = [c[i] for c in COPPIE for i in (1, 2)]
    prima = unisci("r", lavori)
    dopo = unisci("r", lavori[::-1])
    assert {p.id for p in prima[0]} == {p.id for p in dopo[0]}
    assert {(u.id, u.esito) for u in prima[1]} == {(u.id, u.esito) for u in dopo[1]}


def test_nomi():
    assert compatibili("Ada B. Inventati", "Inventati, Ada")
    assert not compatibili("Ada Inventati", "Inventati")
    assert per_esteso("Ada Inventati", "Ada B. Inventati")
    assert not per_esteso("A. Inventati", "Ada Inventati")
    assert da_mostrare(["Nunez-Prova, Jose", "José Núñez-Prova"]) == "José Núñez-Prova"
    assert da_mostrare(["Inventati, A.", "Ada Inventati"]) == "Ada Inventati"
