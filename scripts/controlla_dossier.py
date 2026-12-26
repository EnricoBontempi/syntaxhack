"""Ogni affermazione di un dossier ha link, estratto e date, e l'estratto sta nel testo salvato.

  controlla_dossier.py [ID ...]     senza id controlla tutti i dossier (A3, A4)
"""

import json
import os
import sqlite3
import sys
from pathlib import Path

from app.agenti.base import testo_lavoro
from app.fonti.testo_completo import paragrafi_arxiv
from app.ids import impronta, json_canonico
from app.modelli import Lavoro
from app.testi import estratto_presente

CAMPI = ("etichetta", "titolo", "estratto", "url", "data_fonte", "data_lettura")


def testo_di(lavoro: Lavoro) -> str:
    """Tutto ciò che la fonte dice del lavoro: titolo, riassunto, affiliazioni, finanziamenti."""
    enti = [t for a in lavoro.autori for t in (*a.affiliazioni, *(e.nome for e in a.enti))]
    fondi = [t for f in lavoro.finanziamenti for t in (f.ente, f.titolo, f.fine)]
    return "\n".join([testo_lavoro(lavoro), *enti, *fondi])


def citate(x: object) -> set[str]:
    """Gli id delle prove usati nel dossier."""
    if isinstance(x, dict):
        return set(x["prove"] if isinstance(x.get("prove"), list) else []) | {
            i for v in x.values() for i in citate(v)
        }
    return {i for v in x for i in citate(v)} if isinstance(x, list) else set()


def controlla(
    d: dict, lavori: dict[str, Lavoro], testi_completi: dict[str, str] | None = None
) -> tuple[int, list[str]]:
    """Quante prove sono state controllate e che cosa non va."""
    male, n = [], 0
    per_url = {}
    for x in lavori.values():
        per_url.setdefault(x.titolo, []).append(x)
    for posto, p in enumerate(d["persone"], 1):
        prove = {x["id"]: x for x in p["prove"]}
        resto = {k: v for k, v in p.items() if k != "prove"}
        male += [f"persona {posto}: prova {i} mancante" for i in citate(resto) - prove.keys()]
        for r in p["requisiti"]:
            if r["esito"] in ("dimostrato", "parziale") and not r["prove"]:
                male.append(f"persona {posto}: {r['esito']} senza prova")
        for x in prove.values():
            n += 1
            dove = f"persona {posto} [{x['etichetta']}]"
            male += [f"{dove}: manca {c}" for c in CAMPI if not x.get(c)]
            if x["campo"] == "testo_completo":
                testi = [(testi_completi or {}).get(x["url"], "")]
            else:
                testi = [testo_di(y) for y in per_url.get(x["titolo"], [])]
            # Il nome di un ente può essere una sigla corta: deve essere una riga intera.
            sigla = x["campo"] == "affiliazione" and any(
                x["estratto"] in t.split("\n") for t in testi)
            if not sigla and not any(estratto_presente(x["estratto"], t) for t in testi):
                male.append(f"{dove}: estratto non ritrovato ({x['campo']})")
    return n, male


def completi(c: sqlite3.Connection, d: dict) -> dict[str, str]:
    """I testi completi letti da arXiv, ripresi dalla cache delle fonti."""
    testi = {}
    for url in {x["url"] for p in d["persone"] for x in p["prove"]
                if x["campo"] == "testo_completo"}:
        chiave = impronta(json_canonico([url, []]))
        riga = c.execute("SELECT dati FROM cache_http WHERE chiave=?", (chiave,)).fetchone()
        if riga:
            testi[url] = "\n".join(paragrafi_arxiv(json.loads(riga[0])))
    return testi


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
            d = json.loads(testo)
            n, male = controlla(d, lavori, completi(c, d))
            guasti += len(male)
            print(f"{rid}: {n} prove, {len(male)} problemi")
            for m in male:
                print("  -", m)
    return 1 if guasti else 0


if __name__ == "__main__":
    sys.exit(main())
