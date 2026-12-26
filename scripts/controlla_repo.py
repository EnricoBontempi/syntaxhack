"""Niente chiavi, dati o persone reali in Git (R26). Esce con 1 se trova un problema."""

import re
import subprocess
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
CHIAVI = re.compile(
    r"sk-ant-[A-Za-z0-9_\-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|FlyV1 [A-Za-z0-9_\-]{20,}"
    r"|fo1_[A-Za-z0-9_\-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|AKIA[0-9A-Z]{16}"
)
# Un segreto con un valore vero accanto al nome della variabile.
ASSEGNATE = re.compile(
    r"^\s*(?:export\s+)?(?:ANTHROPIC_API_KEY|OPENALEX_API_KEY|DEMO_PASSWORD|TEAM_PASSWORD|"
    r"SEGRETO_COOKIE|FLY_API_TOKEN)=(?!\s*$|[\"']?[<$.]|\"\"|'')(\S+)",
    re.M,
)
ORCID = re.compile(r"\b\d{4}-\d{4}-\d{4}-\d{3}[\dXx]\b")
AUTORE = re.compile(r"\bA5\d{9}\b")  # gli id inventati iniziano con A000
VIETATI = ("data/", "dossiers/", "runs/", "cache/")
FINTI = {"finta", "finto", "esempio"}


def problemi(file: str, testo: str) -> list[str]:
    trovati = []
    if file.startswith(VIETATI) or Path(file).name == ".env" or file.endswith((".db", ".sqlite")):
        trovati.append("file di dati o di segreti")
    if CHIAVI.search(testo):
        trovati.append("sembra una chiave")
    if any(m.group(1).strip("\"'") not in FINTI for m in ASSEGNATE.finditer(testo)):
        trovati.append("un segreto ha un valore")
    if any(not o.startswith("0000-0000-") for o in ORCID.findall(testo)):
        trovati.append("un ORCID non inventato")
    if AUTORE.search(testo):
        trovati.append("un id autore OpenAlex reale")
    return trovati


def main() -> int:
    file = subprocess.run(
        ["git", "ls-files", "-z"], cwd=RADICE, capture_output=True, text=True, check=True
    ).stdout.split("\0")
    male = 0
    for f in filter(None, file):
        percorso = RADICE / f
        if not percorso.is_file():
            continue
        for p in problemi(f, percorso.read_text("utf-8", errors="ignore")):
            print(f"{f}: {p}")
            male += 1
    print("controlla_repo: " + (f"{male} problemi" if male else "tutto a posto"))
    return 1 if male else 0


if __name__ == "__main__":
    sys.exit(main())
