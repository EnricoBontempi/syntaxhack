"""OpenAlex: paper e tesi, tutti i settori, dati CC0. https://help.openalex.org"""

import re
from datetime import UTC, datetime
from typing import Any, Literal

from app.fonti.http import Chi, ClienteFonti
from app.modelli import Autore, Ente, Finanziamento, Fonte, Lavoro
from app.testi import pulisci, testo_da_indice

BASE = "https://api.openalex.org"
CAMPI = (
    "id,doi,display_name,publication_date,type,language,authorships,abstract_inverted_index,"
    "primary_location,locations,awards,topics,has_content"
)
TIPI: dict[Fonte, str] = {"paper": "article|preprint|conference-paper", "tesi": "dissertation"}
ANNI = 8
MASSIMO_AUTORI = 25  # oltre, è una collaborazione: la firma non dice chi ha fatto cosa
_ARXIV = re.compile(r"arxiv\.org/(?:abs|pdf|html)/([\w.\-/]+?)(?:\.pdf)?$|10\.48550/arxiv\.(.+)$")


def primo_anno() -> int:
    return datetime.now(UTC).year - ANNI + 1


def _frase(termine: str) -> str:
    """Un termine diventa una frase tra virgolette: nessun operatore può entrare da fuori."""
    return '"' + re.sub(r"[^\w\s\-/+.]", " ", termine).strip() + '"'


def espressione(*insiemi: list[str]) -> str:
    """Almeno un termine per ogni insieme."""
    gruppi = [" OR ".join(_frase(t) for t in g if t.strip()) for g in insiemi]
    return " AND ".join(f"({g})" for g in gruppi if g)


def _filtro(fonte: Fonte, *altri: str) -> str:
    return ",".join(
        [f"publication_year:{primo_anno()}-", f"type:{TIPI[fonte]}", "is_retracted:false", *altri]
    )


def _corto(url: str | None) -> str:
    return (url or "").rstrip("/").rsplit("/", 1)[-1]


def _orcid(url: str | None) -> str:
    return _corto(url).upper()


_COMUNI = re.compile(
    r"\b(?:zenodo|hal|archives? ouvertes?|arxiv|figshare|osti|datacite|dryad|pubmed|europe pmc|"
    r"research square|ssrn|theses\.fr|dart-europe|ethos|openaire|repec|semantic scholar|"
    r"white rose|california digital|texas digital|en xarxa|hispana|irdb|grey literature|"
    r"student papers)\b", re.I
)


def _nomi(firme: list[dict[str, Any]]) -> list[str]:
    """Alcuni editori ripetono il cognome in coda a tutti: "Ada B. Prova Prova". Un caso solo
    nel lavoro è invece un doppio cognome vero, e resta."""
    scritti = [
        (a.get("raw_author_name") or (a.get("author") or {}).get("display_name") or "").split()
        for a in firme
    ]
    doppi = [len(p) >= 3 and p[-1].lower() == p[-2].lower() for p in scritti]
    return [
        " ".join(p[:-1] if doppio and sum(doppi) > 1 else p)
        for p, doppio in zip(scritti, doppi, strict=True)
    ]


def _ente_della_tesi(w: dict[str, Any]) -> list[Ente]:
    """Molte tesi non indicano l'ente, ma stanno nell'archivio dell'università che le ha date.
    Gli archivi comuni a tutti non dicono nulla su chi ci deposita."""
    for luogo in [w.get("primary_location") or {}, *(w.get("locations") or [])]:
        fonte = luogo.get("source") or {}
        ente, nome = _corto(fonte.get("host_organization")), fonte.get("display_name") or ""
        if fonte.get("type") == "repository" and ente.startswith("I") and not _COMUNI.search(nome):
            return [Ente(id=ente, nome=fonte.get("host_organization_name") or "")]
    return []


def leggi_lavoro(w: dict[str, Any], ricerca_id: str, letta: str) -> Lavoro | None:
    """Da OpenAlex al nostro formato. Senza titolo, data o autori il lavoro non serve."""
    titolo = pulisci(w.get("display_name") or "")
    firme = w.get("authorships") or []
    data = w.get("publication_date") or ""
    if not (titolo and firme and data) or w.get("is_retracted"):
        return None
    posizioni = {"first": "primo", "last": "ultimo"}
    luogo = w.get("primary_location") or {}
    arxiv = ""
    for l_ in [luogo, *(w.get("locations") or [])]:
        if trovato := _ARXIV.search((l_.get("landing_page_url") or "").lower()):
            arxiv = trovato.group(1) or trovato.group(2)
            break
    tesi = w.get("type") == "dissertation"
    ospite = _ente_della_tesi(w) if tesi else []
    # Alcuni editori segnano quasi tutti come corrispondenti: lì il segno non distingue nessuno.
    corrispondenti = sum(bool(a.get("is_corresponding")) for a in firme) <= 2
    return Lavoro(
        ricerca_id=ricerca_id,
        id=_corto(w["id"]),
        fonte="tesi" if tesi else "paper",
        tipo=w.get("type") or "",
        titolo=titolo,
        data=data,
        url=w.get("doi") or luogo.get("landing_page_url") or w["id"],
        doi=(w.get("doi") or "").removeprefix("https://doi.org/").lower(),
        testo=testo_da_indice(w.get("abstract_inverted_index")),
        lingua=w.get("language") or "",
        temi=[_corto(t.get("id")) for t in (w.get("topics") or [])[:3]],
        ha_xml=bool((w.get("has_content") or {}).get("grobid_xml")),
        arxiv=arxiv,
        autori=[
            Autore(
                nome=nome,
                id_autore=_corto((a.get("author") or {}).get("id")),
                # L'ORCID scritto sul lavoro: quello del profilo è un raggruppamento automatico.
                orcid=_orcid(a.get("raw_orcid")),
                posizione=posizioni.get(a.get("author_position") or "", "medio"),  # type: ignore[arg-type]
                corrispondente=corrispondenti and bool(a.get("is_corresponding")),
                enti=[
                    Ente(id=_corto(e.get("id")), nome=e.get("display_name") or "",
                         paese=e.get("country_code") or "")
                    for e in a.get("institutions") or []
                ] or (ospite if n == 0 else []),
                affiliazioni=[pulisci(s) for s in a.get("raw_affiliation_strings") or [] if s],
            )
            for n, (a, nome) in enumerate(zip(firme[:60], _nomi(firme), strict=False))
        ],
        finanziamenti=[
            Finanziamento(
                ente=(f.get("funder_display_name") or ""),
                titolo=(f.get("display_name") or f.get("funder_award_id") or ""),
                fine=str(f.get("end_date") or f.get("end_year") or ""),
            )
            for f in (w.get("awards") or [])[:5]
        ],
        data_lettura=letta,
    )


class OpenAlex:
    def __init__(self, fonti: ClienteFonti, prezzi: dict[str, Any]) -> None:
        self.fonti = fonti
        self._prezzi = prezzi["fonti"]

    async def _lavori(
        self, chi: Chi, parametri: dict[str, str], costo: float, limite: str = "openalex"
    ) -> list[Lavoro]:
        lettura = await self.fonti.leggi(
            chi, "openalex", f"{BASE}/works", {"select": CAMPI, **parametri}, costo=costo,
            limite=limite,
        )
        lavori = (leggi_lavoro(w, chi.ricerca_id, lettura.letta) for w in lettura.dati["results"])
        return [x for x in lavori if x is not None]

    async def cerca(
        self, chi: Chi, fonte: Fonte, contesto: list[str], termini: list[str], *,
        insieme: list[str] | None = None, ordine: Literal["rilevanza", "data"] = "rilevanza",
        quanti: int = 100,
    ) -> list[Lavoro]:
        parametri = {
            "search.title_and_abstract": espressione(contesto, termini, insieme or []),
            "filter": _filtro(fonte),
            "per_page": str(quanti),
        }
        if ordine == "data":
            parametri["sort"] = "publication_date:desc"
        if fonte == "tesi":
            parametri["corpus"] = "all"
        return await self._lavori(chi, parametri, self._prezzi["openalex_ricerca"])

    async def conta(
        self, chi: Chi, fonte: Fonte, contesto: list[str], termini: list[str]
    ) -> int:
        """Contare non è cercare: arriva solo un totale, nessuna persona."""
        parametri = {
            "search.title_and_abstract": espressione(contesto, termini),
            "filter": _filtro(fonte),
            "per_page": "1",
            "select": "id",
        }
        if fonte == "tesi":
            parametri["corpus"] = "all"
        lettura = await self.fonti.leggi(
            chi, "openalex", f"{BASE}/works", parametri, costo=self._prezzi["openalex_ricerca"]
        )
        return int(lettura.dati["meta"]["count"])

    async def cerca_significato(self, chi: Chi, testo: str) -> list[Lavoro]:
        anno = str(primo_anno())
        lavori = await self._lavori(
            chi, {"search.semantic": testo[:1500], "per_page": "50"},
            self._prezzi["openalex_ricerca"], "openalex_significato",
        )
        ammessi = TIPI["paper"].split("|")
        return [x for x in lavori if x.data >= anno and x.tipo in ammessi]

    async def lavori_di(self, chi: Chi, fonte: Fonte, autori: list[str]) -> list[Lavoro]:
        parametri = {
            "filter": _filtro(fonte, f"authorships.author.id:{'|'.join(sorted(autori))}"),
            "sort": "publication_date:desc",
            "per_page": "100",
        }
        if fonte == "tesi":
            parametri["corpus"] = "all"
        return await self._lavori(chi, parametri, self._prezzi["openalex_elenco"])

    async def cerca_firma(self, chi: Chi, nome: str) -> list[Lavoro]:
        """Paper firmati con un nome. Serve solo a trovare: attribuirli spetta all'unione."""
        firma = re.sub(r"[^\w\s\-]", " ", nome).strip()
        return await self._lavori(
            chi,
            {
                "filter": _filtro("paper", f'raw_author_name.search:"{firma}"'),
                "sort": "publication_date:desc",
                "per_page": "50",
            },
            self._prezzi["openalex_ricerca"],
        )
