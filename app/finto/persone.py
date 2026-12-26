"""Ventiquattro persone inventate, nel formato delle fonti vere. Nessuna esiste.

Id autore A000…, ORCID 0000-0000-…, link .invalid. Coprono i casi difficili dell'unione e
servono sia ai test sia alla modalità finta.
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

ORA = datetime.now(UTC).year

# Frasi per competenza: L = simulazione a grandi vortici, T = turbomacchine e raffreddamento,
# G = metodi di alto ordine su GPU, V = confronto con esperimenti, M = apprendimento automatico.
FRASI = {
    "L": "Wall-resolved large-eddy simulation is used to compute the turbulent boundary layer.",
    "l": "We propose a wall-modelled large-eddy simulation approach for separated flows.",
    "T": "The film cooling effectiveness of a transonic turbine blade is predicted at engine "
    "conditions.",
    "t": "Conjugate heat transfer in a gas turbine vane is resolved with fluid and solid coupled.",
    "G": "A high-order discontinuous Galerkin solver is developed and ported to GPU clusters.",
    "g": "The spectral element code reaches good strong scaling on GPU nodes.",
    "V": "Results are validated against experimental data from a linear cascade.",
    "v": "A preliminary validation against wind tunnel measurements covers a single case.",
    "M": "A neural network closure is trained on the resolved turbulent stresses.",
    "X": "The study describes the seasonal migration of coastal birds in wetlands.",
    "Y": "Soil samples were collected in vineyards and analysed for copper content.",
}
FRANCESE = (
    "La simulation aux grandes échelles permet de prédire le refroidissement par film d'une "
    "aube de turbine. Les résultats sont comparés aux mesures."
)
TEMI = {"X": "T00099", "Y": "T00098"}
UNI = {
    "prova": ("I0001", "University of Prova"), "esempio": ("I0002", "Esempio Institute"),
    "modello": ("I0003", "Modello Polytechnic"), "campione": ("I0004", "Campione Aerospace"),
    "altrove": ("I0005", "Altrove University"),
}


@dataclass
class Opera:
    codice: str
    autori: list[tuple[str, str, str]]  # nome, id autore, ente
    frasi: str
    anno: int
    tipo: str = "article"
    titolo: str = ""
    orcid: str = ""  # del protagonista
    chi: int = 0  # posto del protagonista
    corrispondente: bool = False
    extra: str = ""
    riassunto: bool = True
    francese: bool = False
    ritirato: bool = False
    fonte: str = "openalex"  # openalex | hal | theses_fr
    relatore: str = ""
    arxiv: str = ""
    testo_completo: list[str] = field(default_factory=list)
    fondi: str = ""

    @property
    def testo(self) -> str:
        if not self.riassunto:
            return ""
        frasi = FRANCESE if self.francese else " ".join(FRASI[f] for f in self.frasi)
        return " ".join(filter(None, [frasi, self.extra]))

    @property
    def nome_opera(self) -> str:
        return self.titolo or f"Invented study {self.codice} on {_TITOLI[self.frasi[0]]}"


_TITOLI = {
    "L": "large-eddy simulation of a turbulent boundary layer",
    "l": "wall-modelled large-eddy simulation",
    "T": "film cooling of a turbine blade", "t": "conjugate heat transfer in a turbine vane",
    "G": "high-order methods for GPU clusters", "g": "spectral element scaling",
    "V": "cascade flow validation", "v": "a wind tunnel comparison",
    "M": "learned turbulence closures", "X": "coastal birds", "Y": "vineyard soils",
}


def _co(n: int, ente: str = "prova") -> tuple[str, str, str]:
    """Coautori di contorno: firmano, ma non sono mai protagonisti."""
    return (f"Coautore Numero{chr(65 + n)}", f"A000099{n:03d}", ente)


def _solo(nome: str, numero: int, ente: str = "prova") -> tuple[str, str, str]:
    return (nome, f"A000{numero:06d}", ente)


def opere() -> list[Opera]:
    o: list[Opera] = []

    def paper(codice: str, nome: str, n: int, ente: str, frasi: str, anno: int, **k: Any) -> None:
        protagonista = _solo(nome, n, ente) if n else (nome, "", ente)
        altri = k.pop("altri", [_co(n % 20, ente)])
        o.append(Opera(codice, [protagonista, *altri], frasi, anno, **k))

    def tesi(codice: str, nome: str, n: int, ente: str, frasi: str, anno: int, **k: Any) -> None:
        o.append(Opera(codice, [(nome, f"A000{n:06d}" if n else "", ente)], frasi, anno,
                       tipo="dissertation", **k))

    # 1. Stesso ORCID su tesi e paper: unione certa. Copre tutto.
    paper("101", "Ada Inventati", 101, "prova", "LTV", ORA, orcid="0000-0000-0000-0101",
          arxiv="0000.00101", fondi=f"{ORA + 1}-06-30",
          testo_completo=["The solver runs on GPU nodes with a high-order discretisation written "
                          "by the first author."])
    paper("102", "Ada Inventati", 101, "prova", "Gt", ORA - 1, orcid="0000-0000-0000-0101")
    tesi("103", "Ada Inventati", 0, "prova", "LG", ORA - 2, orcid="0000-0000-0000-0101")
    # 2. La tesi elenca il paper: unione certa.
    paper("111", "Bruno Fittizio", 111, "esempio", "TV", ORA - 1,
          titolo="Invented effusion holes on a curved turbine endwall")
    tesi("112", "Bruno Fittizio", 0, "modello", "Lt", ORA - 1,
         extra="Publications by the author: Invented effusion holes on a curved turbine endwall.")
    # 3. Nome, ente e anni: probabile (tesi su HAL).
    paper("121", "Carla Immaginaria", 121, "modello", "LV", ORA)
    paper("122", "Carla Immaginaria", 121, "modello", "T", ORA - 2)
    tesi("123", "Carla Immaginaria", 0, "modello", "TL", ORA - 1, fonte="hal",
         relatore="Relatrice Finta")
    # 4. Nome, relatore e anni: probabile, con enti diversi.
    paper("131", "Dario Supposto", 131, "campione", "GL", ORA,
          altri=[("Relatore Presunto", "A000099900", "campione")])
    paper("132", "Dario Supposto", 131, "campione", "v", ORA - 1,
          altri=[("Relatore Presunto", "A000099900", "campione")])
    tesi("133", "Dario Supposto", 0, "esempio", "G", ORA - 2, fonte="hal",
         relatore="Relatore Presunto")
    # 5. Nome e solo tema: separati.
    paper("141", "Elena Ipotetica", 141, "campione", "LT", ORA)
    tesi("142", "Elena Ipotetica", 0, "altrove", "LT", ORA - 7)
    # 6. Nome e solo anni: separati.
    paper("151", "Fabio Teorico", 151, "campione", "TV", ORA - 1)
    tesi("152", "Fabio Teorico", 0, "altrove", "Y", ORA - 1)
    # 7-8. Omonime con ORCID diversi.
    paper("161", "Gina Doppia", 161, "prova", "LV", ORA, orcid="0000-0000-0000-0161")
    paper("162", "Gina Doppia", 162, "prova", "TV", ORA - 1, orcid="0000-0000-0000-0162")
    # 9-10. Due candidati per la stessa tesi.
    paper("171", "Hugo Esempi", 171, "modello", "GV", ORA)
    paper("172", "Hugo Esempi", 172, "modello", "LG", ORA - 1, altri=[_co(15, "modello")])
    tesi("173", "Hugo Esempi", 0, "modello", "GL", ORA - 1)
    # 11. Docente con una carriera molto precedente alla tesi di un omonimo.
    for n, anno in enumerate((ORA - 7, ORA - 5, ORA)):
        paper(f"18{n}", "Ivo Navigato", 181, "altrove", "LT", anno)
    tesi("184", "Ivo Navigato", 0, "campione", "LT", ORA)
    # 12. Accenti e cognome composto, scritto anche "Cognome, Nome".
    paper("191", "José Núñez-Prova", 191, "esempio", "LGV", ORA - 1)
    tesi("192", "Nunez-Prova, Jose", 0, "esempio", "L", ORA - 1, fonte="hal",
         relatore="Relatrice Finta")
    # 13. Solo l'iniziale: con ente e anni non basta.
    paper("201", "K. Modelli", 201, "prova", "TV", ORA)
    tesi("202", "Karla Modelli", 0, "prova", "T", ORA - 1)
    # 14. Autore senza id.
    paper("211", "Lia Senzacodice", 0, "campione", "LTG", ORA)
    # 15. Profilo dell'archivio con lavori che non c'entrano tra loro.
    paper("221", "Mario Miscuglio", 221, "prova", "LT", ORA)
    paper("222", "Mario Miscuglio", 221, "prova", "GV", ORA - 1)
    paper("223", "Mario Miscuglio", 221, "altrove", "X", ORA - 2, altri=[_co(16, "altrove")])
    # 16. Tesi in corso.
    tesi("231", "Nora Dottoranda", 0, "esempio", "LG", ORA - 1, fonte="theses_fr",
         relatore="Relatrice Finta")
    # 17. Riassunto mancante.
    paper("241", "Olga Silente", 241, "prova", "T", ORA, riassunto=False)
    # 18. Riassunto solo in francese.
    tesi("251", "Pia Francese", 0, "esempio", "T", ORA - 1, fonte="hal", francese=True,
         relatore="Relatore Presunto")
    # 19. Lavoro ritirato.
    paper("261", "Quinto Ritirato", 261, "prova", "LTGV", ORA, ritirato=True)
    # 20. Solo coautrice non principale.
    for n in range(3):
        o.append(Opera(f"27{n}", [_co(10), ("Rita Secondaria", "A000000271", "modello"), _co(11)],
                       "LT", ORA - n, chi=1))
    # 21. Nessun lavoro recente.
    paper("281", "Sandro Antico", 281, "prova", "LTV", ORA - 6)
    # 22. L'anno di nascita è scritto nel testo.
    paper("291", "Tina Riservata", 291, "campione", "LTV", ORA,
          extra="The first author was born in 1979 and works on turbines.")
    # 23. Persona che ha chiesto la rimozione.
    paper("301", "Ugo Cancellato", 301, "prova", "LTGV", ORA)
    # 24. Profilo spezzato in due dall'archivio, con due coautori in comune.
    comuni = [_co(12, "campione"), _co(13, "campione")]
    paper("311", "Vera Spezzata", 311, "campione", "LV", ORA, altri=comuni)
    paper("312", "Vera Spezzata", 312, "campione", "TG", ORA - 1, altri=comuni)
    # Fuori tema: non deve entrare in nessuna lista.
    paper("321", "Zeno Lontano", 321, "altrove", "XY", ORA)
    return o


def _istituzione(ente: str) -> dict[str, Any]:
    codice, nome = UNI[ente]
    return {"id": f"https://openalex.org/{codice}", "display_name": nome}


def in_openalex(x: Opera) -> dict[str, Any]:
    indice: dict[str, list[int]] = {}
    for n, parola in enumerate(x.testo.split()):
        indice.setdefault(parola, []).append(n)
    ultimo = len(x.autori) - 1
    firme = []
    for i, (nome, id_, ente) in enumerate(x.autori):
        firme.append({
            "author_position": "first" if i == 0 else "last" if i == ultimo else "middle",
            "is_corresponding": x.corrispondente and i == x.chi,
            "raw_author_name": nome,
            "raw_orcid": f"https://orcid.org/{x.orcid}" if x.orcid and i == x.chi else None,
            "author": {"id": f"https://openalex.org/{id_}" if id_ else None,
                       "display_name": nome},
            "institutions": [_istituzione(ente)],
            "raw_affiliation_strings": [f"Department of Flows, {UNI[ente][1]}"],
        })
    pagina = f"https://arxiv.org/abs/{x.arxiv}" if x.arxiv else (
        f"https://esempio.invalid/w/{x.codice}"
    )
    # Un tema per tutti i lavori del campo: è quello che l'unione deve ignorare.
    temi = [TEMI.get(f, "") for f in x.frasi if f in TEMI] or ["T00001"]
    if x.codice in ("141", "142"):
        temi.append("T00014")
    return {
        "id": f"https://openalex.org/W000{x.codice}",
        "doi": None if x.arxiv else f"https://doi.org/10.0000/invented.{x.codice}",
        "display_name": x.nome_opera, "publication_date": f"{x.anno}-01-01",
        "type": x.tipo, "language": "en", "is_retracted": x.ritirato, "authorships": firme,
        "abstract_inverted_index": indice or None,
        "primary_location": {"landing_page_url": pagina}, "locations": [],
        "awards": [{"funder_display_name": "Invented Fund", "display_name": "Flow project",
                    "end_date": x.fondi}] if x.fondi else [],
        "topics": [{"id": f"https://openalex.org/{t}"} for t in temi],
        "has_content": {"grobid_xml": False},
    }


def in_hal(x: Opera) -> dict[str, Any]:
    return {
        "halId_s": f"tel-000{x.codice}", "uri_s": f"https://esempio.invalid/tel-000{x.codice}",
        "title_s": [x.nome_opera], "abstract_s": [x.testo], "authFullName_s": [x.autori[0][0]],
        "director_s": [x.relatore] if x.relatore else [], "defenseDate_s": f"{x.anno}-03-12",
        "authorityInstitution_s": [UNI[x.autori[0][2]][1]],
        "language_s": ["fr" if x.francese else "en"],
    }


def in_theses_fr(x: Opera) -> dict[str, Any]:
    nome, cognome = x.autori[0][0].split(" ", 1)
    relatore = x.relatore.split(" ", 1)
    return {
        "id": f"s000{x.codice}", "titrePrincipal": x.nome_opera, "titreEN": x.nome_opera,
        "auteurs": [{"prenom": nome, "nom": cognome}],
        "directeurs": [{"prenom": relatore[0], "nom": relatore[1]}],
        "etabSoutenanceN": UNI[x.autori[0][2]][1],
        "datePremiereInscriptionDoctorat": f"01/10/{x.anno}",
        "resumes": {"en": x.testo},
    }
