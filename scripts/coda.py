"""Risponde alla coda dei modelli quando non c'è una chiave API (LLM_MODO=coda).

  coda.py stato                         quante domande aspettano, per agente
  coda.py prossime --gruppo G --n N     prende N domande e scrive dove leggerle
  coda.py rispondi CHIAVE FILE.json     controlla lo schema e consegna la risposta

Ogni domanda si legge da `<dati>/coda/richieste/<chiave>.json`.
"""

import argparse
import fcntl
import json
import os
import sys
import time
from pathlib import Path

import jsonschema

RADICE = Path(__file__).resolve().parent.parent
GRUPPI = {
    "lettura": ("fonte_paper", "fonte_tesi"), "scrematura": ("scrematura",),
    "requisiti": ("requisiti",), "competenza": ("competenza",), "percorso": ("percorso",),
    "scettico": ("scettico",), "redazione": ("redazione",),
}
SCADENZA = 25 * 60  # una domanda presa e mai conclusa torna disponibile


def coda() -> Path:
    return Path(os.environ.get("DATI_DIR") or RADICE / "data") / "coda"


def aperte() -> list[tuple[Path, dict]]:
    trovate = []
    for f in sorted((coda() / "richieste").glob("*.json"), key=lambda f: f.stat().st_mtime):
        if (coda() / "risposte" / f.name).exists():
            continue
        trovate.append((f, json.loads(f.read_text("utf-8"))))
    return trovate


def stato() -> None:
    conti: dict[str, int] = {}
    for _, d in aperte():
        conti[d["agente"]] = conti.get(d["agente"], 0) + 1
    print(json.dumps(conti) if conti else "coda vuota")


def prossime(gruppo: str, n: int, attesa: float) -> None:
    """Un blocco su file evita che due lettori prendano la stessa domanda."""
    prese = coda() / "prese"
    prese.mkdir(parents=True, exist_ok=True)
    fine = time.time() + attesa
    while True:
        with open(coda() / "blocco", "w") as blocco:
            fcntl.flock(blocco, fcntl.LOCK_EX)
            mie = []
            for f, d in aperte():
                segno = prese / f.stem
                if d["agente"] not in GRUPPI[gruppo] or (
                    segno.exists() and time.time() - segno.stat().st_mtime < SCADENZA
                ):
                    continue
                segno.touch()
                mie.append((f, d))
                if len(mie) == n:
                    break
        if mie or time.time() >= fine:
            break
        time.sleep(2)
    if not mie:
        print("NIENTE")
    for f, d in mie:
        print(f"{d['chiave']}\t{d['agente']}/{d['giro']}\t{f}")


def rispondi(chiave: str, file: Path) -> int:
    richiesta = coda() / "richieste" / f"{chiave}.json"
    if not richiesta.exists():
        print("domanda inesistente o già chiusa")
        return 1
    d = json.loads(richiesta.read_text("utf-8"))
    try:
        risposta = json.loads(file.read_text("utf-8"))
        jsonschema.validate(risposta, d["schema"])
    except (ValueError, jsonschema.ValidationError) as errore:
        print("NON VALIDA:", str(errore).splitlines()[0])
        return 1
    finale = coda() / "risposte" / f"{chiave}.json"
    bozza = finale.with_suffix(".tmp")
    bozza.write_text(json.dumps(risposta, ensure_ascii=False), encoding="utf-8")
    bozza.replace(finale)
    print("consegnata")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sotto = p.add_subparsers(dest="comando", required=True)
    sotto.add_parser("stato")
    a = sotto.add_parser("prossime")
    a.add_argument("--gruppo", choices=GRUPPI, required=True)
    a.add_argument("--n", type=int, default=4)
    a.add_argument("--attesa", type=float, default=50)
    b = sotto.add_parser("rispondi")
    b.add_argument("chiave")
    b.add_argument("file", type=Path)
    x = p.parse_args()
    if x.comando == "stato":
        stato()
    elif x.comando == "prossime":
        prossime(x.gruppo, x.n, x.attesa)
    else:
        return rispondi(x.chiave, x.file)
    return 0


if __name__ == "__main__":
    sys.exit(main())
