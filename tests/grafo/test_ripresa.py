"""Processo ucciso a metà e ripreso in un altro: nessuna risposta si paga due volte."""

import json
import sqlite3
import subprocess
import sys

import pytest

from app.config import RADICE


def lancia(cartella, quando, volte=1):
    return subprocess.run(
        [sys.executable, "-m", "tests.grafo.processo", str(cartella), quando, str(volte)],
        cwd=RADICE, capture_output=True, text=True, timeout=60,
    )


def dossier(cartella):
    with sqlite3.connect(cartella / "talent.db") as c:
        return json.loads(c.execute("SELECT dati FROM dossier").fetchone()[0])


PUNTI = [
    ("requisiti", 1), ("fonte_paper/lettura", 1), ("scrematura", 2), ("competenza/1", 3),
    ("percorso/1", 7), ("scettico/1", 1), ("scettico/1", 5), ("scettico/2", 1),
    ("scettico/2", 2), ("redazione", 4),
]


@pytest.mark.regola("R24", "R22")
@pytest.mark.parametrize(("quando", "volte"), PUNTI)
def test_ucciso_e_ripreso(tmp_path, quando, volte):
    morto = lancia(tmp_path, quando, volte)
    assert morto.returncode == 9, morto.stderr[-2000:]
    vivo = lancia(tmp_path, "mai")
    assert vivo.stdout.strip() == "finita", vivo.stderr[-2000:]
    chiavi = (tmp_path / "chiamate.txt").read_text().split()
    # Le chiamate concluse e salvate prima del kill non si ripetono. Quelle in volo in quel
    # momento non hanno una risposta salvata: si rifanno, e il loro primo costo resta "ignoto".
    with sqlite3.connect(tmp_path / "talent.db") as c:
        chiuse = [r[0].rsplit("#", 1)[0] for r in c.execute(
            "SELECT chiave FROM spesa WHERE stato='chiusa' AND voce='modello'")]
        ignote = c.execute("SELECT COUNT(*) FROM spesa WHERE stato='sconosciuta' "
                           "AND voce='modello'").fetchone()[0]
        checkpoint = sqlite3.connect(tmp_path / "checkpoints.db").execute(
            "SELECT COUNT(*) FROM checkpoints").fetchone()[0]
    assert len(chiuse) == len(set(chiuse)), "una risposta è stata pagata due volte"
    assert len(chiavi) - len(set(chiavi)) <= ignote
    assert ignote >= 1
    assert checkpoint == 0
    assert dossier(tmp_path)["persone"]


@pytest.mark.regola("R26", "R28")
def test_nessun_nome_nei_checkpoint(tmp_path):
    lancia(tmp_path, "scettico/1", 3)
    grezzo = b"".join(f.read_bytes() for f in tmp_path.glob("checkpoints.db*"))
    assert len(grezzo) > 10_000
    for nome in ("Inventati", "Fittizio", "Immaginaria", "Spezzata", "turbulent"):
        assert nome.encode() not in grezzo
