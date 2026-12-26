"""Ogni affermazione di un dossier ha link, estratto e date, e l'estratto sta nel testo salvato.

  controlla_dossier.py [ID ...]     senza id controlla tutti i dossier (A3, A4)
"""

import json
import os
import re
import sqlite3
import sys
from pathlib import Path

from app.agenti.base import testo_lavoro
from app.modelli import Lavoro
from app.testi import estratto_presente

CITATA = re.compile(r"\[([PT]\d+)\]")


def controlla(d: dict, lavori: dict[str, Lavoro]) -> tuple[int, list[str]]:
    """Quante prove sono state controllate e che cosa non va."""
    male, n = [], 0
    for posto, p in enumerate(d["persone"], 1):
        prove = {x["sigla"]: x for x in p["prove"]}
        corpo = json.dumps({k: v for k, v in p.items() if k != "prove"}, ensure_ascii=False)
        male += [f"persona {posto}: [{s}] non esiste" for s in set(CITATA.findall(corpo))
                 if s not in prove]
        for r in p["requisiti"]:
            if r["esito"] in ("dimostrato", "parziale") and not r["prove"]:
                male.append(f"persona {posto}: {r['esito']} senza prova")
        for sigla, x in prove.items():
            n += 1
            for campo in ("url", "data", "data_lettura", "estratti"):
                if not x.get(campo):
                    male.append(f"persona {posto} [{sigla}]: manca {campo}")
            lavoro = lavori.get(x["lavoro_id"])
            for e in x.get("estratti") or []:
                if lavoro is None or not estratto_presente(e["estratto"], testo_lavoro(lavoro)):
                    male.append(f"persona {posto} [{sigla}]: estratto non ritrovato")
    return n, male


def main() -> int:
    dati = Path(os.environ.get("DATI_DIR") or "data") / "talent.db"
    with sqlite3.connect(f"file:{dati}?mode=ro", uri=True) as c:
        dossier = c.execute("SELECT ricerca_id, dati FROM dossier").fetchall()
        guasti = 0
        for rid, testo in dossier:
            if sys.argv[1:] and rid not in sys.argv[1:]:
                continue
            lavori = {
                i: Lavoro.model_validate_json(x)
                for i, x in c.execute("SELECT id, dati FROM lavori WHERE ricerca_id=?", (rid,))
            }
            n, male = controlla(json.loads(testo), lavori)
            guasti += len(male)
            print(f"{rid}: {n} prove, {len(male)} problemi")
            for m in male:
                print("  -", m)
    return 1 if guasti else 0


if __name__ == "__main__":
    sys.exit(main())
