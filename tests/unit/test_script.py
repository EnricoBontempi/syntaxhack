"""Gli script che fanno da guardia: riconoscono i problemi e non danno falsi allarmi."""

import json
import subprocess
import sys

import pytest

from app.config import RADICE
from app.modelli import Lavoro
from scripts.controlla_dossier import controlla
from scripts.controlla_repo import problemi


@pytest.mark.regola("R26")
@pytest.mark.parametrize(("file", "testo"), [
    ("a.py", "k = 'sk-" + "ant-" + "a" * 30 + "'"),
    (".env.example", "ANTHROPIC_API_KEY=valore" + "vero"),
    ("fly.toml", "TEAM_PASSWORD=segretissima"),
    ("x.md", "ORCID 0000-" + "0002-1825-0097"),
    ("x.json", '"A5' + '012345678"'),
    ("data/talent.db", ""), (".env", ""), ("prova.sqlite", ""),
])
def test_controlla_repo_trova(file, testo):
    assert problemi(file, testo)


@pytest.mark.regola("R26")
def test_la_repo_e_pulita():
    for file, testo in ((".env.example", "ANTHROPIC_API_KEY=\nLLM_MODO=finto\n"),
                        ("x.py", "0000-0000-0000-0001 A000000101"),
                        ("x.md", "fly secrets set TEAM_PASSWORD=<choose one>")):
        assert problemi(file, testo) == []
    esito = subprocess.run([sys.executable, "scripts/controlla_repo.py"], cwd=RADICE,
                           capture_output=True, text=True)
    assert esito.returncode == 0, esito.stdout


@pytest.mark.regola("R6", "R14")
async def test_ogni_affermazione_del_dossier_ha_la_sua_prova(crea):
    m = await crea()
    rid = await m.ricerca()
    d = await m.dossier(rid)
    lavori = {x.id: x for x in await m.db.leggi(Lavoro, rid)}
    testi = {p["url"]: p["estratto"] for x in d["persone"] for p in x["prove"]
             if p["campo"] == "testo_completo"}
    prove, male = controlla(d, lavori, testi)
    assert prove > 10 and male == []
    # E il controllo si accorge se qualcosa manca.
    rotto = json.loads(json.dumps(d))
    rotto["persone"][0]["prove"][0]["url"] = ""
    rotto["persone"][0]["prove"][0]["estratto"] = "Frase mai scritta."
    assert len(controlla(rotto, lavori, testi)[1]) == 2


@pytest.mark.regola("R25")
def test_i_pezzi_di_lazarus_sono_quelli_dichiarati():
    readme = (RADICE / "README.md").read_text("utf-8")
    ammessi = ("app/llm/", "app/budget/", "app/fonti/http.py", "app/fonti/strumenti.py",
               "app/grafo/unioni.py", "app/ids.py")
    for f in (RADICE / "app").rglob("*.py"):
        testo = f.read_text("utf-8")
        relativo = str(f.relative_to(RADICE))
        if "Lazarus" in testo:
            assert relativo.startswith(ammessi), relativo
        assert "Scout" not in testo
    assert all(a.rstrip("/") in readme for a in ammessi if a != "app/budget/")
    assert "adapted from [Lazarus]" in readme
