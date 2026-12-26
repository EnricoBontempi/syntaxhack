"""Unione dei profili con sole regole: niente modelli, niente rete.

Certa: stesso ORCID scritto su due lavori, o un lavoro che cita l'altro come proprio.
Probabile: nome compatibile e almeno due indizi, di cui almeno uno tra "ente" e
"coautori o relatore". Tema e anni da soli non bastano mai.
"""

import re
from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from itertools import combinations
from typing import Literal

from app.ids import id_stabile
from app.modelli import Autore, Indizio, Lavoro, PeriodoEnte, Persona, Unione
from app.testi import normalizza
from app.unione.nomi import compatibili, da_mostrare, per_esteso, scomponi

TOLTO = "[removed]"  # chi è nella lista di esclusione
FORTI = {"ente", "coautori_o_relatore"}
LAVORI_PER_CHI_NON_E_PRIMO = 3
_PROPRI = re.compile(
    r"\b(?:papers?|publications?|articles?|pubblicazioni|articoli)\s*(?::|\(?[1Ii]\b)|\blist of p|"
    r"\b(?:based on|consists of|comprises|includes)\s+(?:the\s+)?(?:\w+\s+){0,3}"
    r"(?:papers|publications|articles)\b|\bappended (?:papers|articles)\b", re.I
)


@dataclass
class Profilo:
    id: str
    nome: str
    tipo: Literal["paper", "tesi"]
    lavori: dict[str, Lavoro] = field(default_factory=dict)
    firme: dict[str, int] = field(default_factory=dict)
    dubbi: list[str] = field(default_factory=list)

    def firma(self, lavoro: Lavoro) -> Autore:
        return lavoro.autori[self.firme[lavoro.id]]

    @property
    def orcid(self) -> set[str]:
        return {o for x in self.lavori.values() if (o := self.firma(x).orcid)}

    @property
    def coautori(self) -> dict[str, str]:
        """Chiave (id autore o nome) -> nome, esclusa la persona stessa."""
        trovati = {}
        for x in self.lavori.values():
            for i, a in enumerate(x.autori):
                if i != self.firme[x.id] and a.nome != TOLTO:
                    trovati[a.id_autore or normalizza(a.nome)] = a.nome
        return trovati

    @property
    def temi(self) -> set[str]:
        return {t for x in self.lavori.values() for t in x.temi}


def anno(data: str) -> int:
    return int(data[:4])


def unisci_doppioni(lavori: Iterable[Lavoro]) -> list[Lavoro]:
    """La stessa tesi in due archivi diventa un lavoro solo, con relatori e testo più completi."""
    tenuti: list[Lavoro] = []
    indice: dict[str, int] = {}
    for x in sorted(lavori, key=lambda x: (not x.id.startswith("W"), x.id)):
        chiavi = [f"t:{normalizza(x.titolo)}|{x.data[:4]}"] + ([f"d:{x.doi}"] if x.doi else [])
        posto = next((indice[k] for k in chiavi if k in indice), None)
        if posto is None:
            posto = len(tenuti)
            tenuti.append(x)
        else:
            t = tenuti[posto]
            if t.id != x.id:
                tenuti[posto] = t.model_copy(
                    update={
                        "relatori": t.relatori or x.relatori,
                        "testo": t.testo or x.testo,
                        "requisiti": sorted({*t.requisiti, *x.requisiti}),
                    }
                )
            else:
                tenuti[posto] = t.model_copy(
                    update={"requisiti": sorted({*t.requisiti, *x.requisiti})}
                )
        for k in chiavi:
            indice[k] = posto
    return tenuti


def unisci_versioni(lavori: Iterable[Lavoro]) -> tuple[list[Lavoro], set[str]]:
    """Preprint, atti e articolo con lo stesso titolo e la stessa prima firma sono una prova sola.

    Resta la versione pubblicata più recente. Restituisce i lavori cambiati e gli id da togliere.
    """
    gruppi: dict[tuple[str, str], list[Lavoro]] = defaultdict(list)
    for x in lavori:
        titolo = normalizza(x.titolo)
        if len(titolo.split()) >= 5:
            gruppi[(x.fonte, titolo)].append(x)
    cambiati: list[Lavoro] = []
    tolti: set[str] = set()
    for gruppo in gruppi.values():
        resta = sorted(gruppo, key=lambda x: (not x.testo, _preprint(x), -_giorno(x), x.id))
        while resta:
            tenuto = resta.pop(0)
            uguali = [
                x for x in resta
                if abs(anno(x.data) - anno(tenuto.data)) <= 2
                and compatibili(x.autori[0].nome, tenuto.autori[0].nome)
            ]
            if not uguali:
                continue
            resta = [x for x in resta if x not in uguali]
            tolti |= {x.id for x in uguali}
            cambiati.append(tenuto.model_copy(update={
                "arxiv": tenuto.arxiv or next((x.arxiv for x in uguali if x.arxiv), ""),
                "relatori": tenuto.relatori or next((x.relatori for x in uguali if x.relatori), []),
                "requisiti": sorted({r for x in (tenuto, *uguali) for r in x.requisiti}),
            }))
    return cambiati, tolti


def _preprint(x: Lavoro) -> bool:
    return not x.doi or any(s in x.doi for s in ("arxiv", "essoar", "preprint", "ssrn", "/rs."))


def _giorno(x: Lavoro) -> int:
    return int((x.data + "-01-01")[:10].replace("-", ""))


def _gruppo_piu_grande(p: Profilo) -> None:
    """Un profilo OpenAlex è un raggruppamento automatico: si tengono solo i lavori collegati
    da un coautore, un ente o l'ORCID; gli altri non fanno da prova."""
    nodi: dict[str, set[str]] = defaultdict(set)
    for x in p.lavori.values():
        firma = p.firma(x)
        for i, a in enumerate(x.autori):
            if i != p.firme[x.id] and len(x.autori) <= 25 and a.nome != TOLTO:
                nodi[f"c:{a.id_autore or normalizza(a.nome)}"].add(x.id)
        for e in firma.enti:
            nodi[f"e:{e.id or normalizza(e.nome)}"].add(x.id)
        if firma.orcid:
            nodi[f"o:{firma.orcid}"].add(x.id)
    capo = {i: i for i in p.lavori}

    def radice(i: str) -> str:
        while capo[i] != i:
            i = capo[i]
        return i

    for legati in nodi.values():
        primo, *altri = sorted(legati)
        for altro in altri:
            capo[radice(altro)] = radice(primo)
    gruppi: dict[str, list[str]] = defaultdict(list)
    for i in p.lavori:
        gruppi[radice(i)].append(i)
    if len(gruppi) > 1:
        tenuto = max(
            gruppi.values(),
            key=lambda g: (len(g), max(p.lavori[i].data for i in g), sorted(g)),
        )
        p.dubbi = sorted(set(p.lavori) - set(tenuto))
        p.lavori = {i: p.lavori[i] for i in tenuto}
        p.firme = {i: p.firme[i] for i in tenuto}


def profili_da(lavori: Iterable[Lavoro], forzati: Iterable[str] = ()) -> list[Profilo]:
    """Paper: primo autore, autore corrispondente, chi firma almeno 3 lavori, e i `forzati`
    (autori di tesi). Ogni tesi è un profilo a sé: la unisce solo una regola."""
    paper: dict[str, Profilo] = {}
    tesi: list[Profilo] = []
    principali: set[str] = set(forzati)
    for x in sorted(lavori, key=lambda x: x.id):
        if x.fonte == "tesi":
            if x.autori[0].nome == TOLTO:
                continue
            nome = da_mostrare([x.autori[0].nome])
            tesi.append(Profilo(f"tesi:{x.id}", nome, "tesi", {x.id: x}, {x.id: 0}))
            continue
        for i, a in enumerate(x.autori):
            if len(scomponi(a.nome).altri) == 0:
                continue  # una parola sola non è un nome utilizzabile
            enti = "|".join(sorted(normalizza(e.nome) for e in a.enti))
            chiave = a.id_autore or f"nome:{normalizza(a.nome)}|{enti}"
            p = paper.setdefault(chiave, Profilo(chiave, da_mostrare([a.nome]), "paper"))
            if x.id not in p.firme:
                p.lavori[x.id], p.firme[x.id] = x, i
            p.nome = da_mostrare([p.nome, a.nome])
            if a.posizione == "primo" or a.corrispondente:
                principali.add(chiave)
    tenuti = [
        p
        for k, p in sorted(paper.items())
        if k in principali or len(p.lavori) >= LAVORI_PER_CHI_NON_E_PRIMO
    ]
    for p in tenuti:
        _gruppo_piu_grande(p)
    return tenuti + tesi


def tema_comune_a_tutti(lavori: Iterable[Lavoro]) -> str:
    conta = Counter(t for x in lavori for t in x.temi)
    return conta.most_common(1)[0][0] if conta else ""


def _enti_vicini(a: Profilo, b: Profilo) -> Indizio | None:
    """Stesso ente; tra tesi e paper, da 5 anni prima a 1 anno dopo la tesi."""
    for x in sorted(a.lavori.values(), key=lambda x: x.id):
        for y in sorted(b.lavori.values(), key=lambda y: y.id):
            if a.tipo == "tesi" and not -5 <= anno(y.data) - anno(x.data) <= (
                6 if x.in_corso else 1
            ):
                continue
            fx, fy = a.firma(x), b.firma(y)
            scritte = " | ".join(normalizza(s) for s in fy.affiliazioni)
            for ex in fx.enti:
                nome = normalizza(ex.nome)
                for ey in fy.enti:
                    if (ex.id and ex.id == ey.id) or (nome and nome == normalizza(ey.nome)):
                        return Indizio(tipo="ente", a=ex.nome, b=ey.nome)
                if len(nome.split()) >= 2 and nome in scritte:
                    return Indizio(tipo="ente", a=ex.nome, b=ex.nome)
    return None


def _coautori(a: Profilo, b: Profilo) -> Indizio | None:
    ca, cb = a.coautori, b.coautori
    for x in a.lavori.values():
        for relatore in x.relatori:
            for nome in cb.values():
                if compatibili(relatore, nome):
                    return Indizio(tipo="coautori_o_relatore", a=relatore, b=nome)
    comuni = sorted(set(ca) & set(cb))
    if len(comuni) >= 2:
        nomi = ", ".join(ca[k] for k in comuni[:3])
        return Indizio(tipo="coautori_o_relatore", a=nomi, b=nomi)
    return None


def _anni(a: Profilo, b: Profilo) -> Indizio | None:
    if a.tipo != "tesi":
        return None
    tesi = min(anno(x.data) for x in a.lavori.values())
    anni = sorted(anno(y.data) for y in b.lavori.values())
    if anni[0] >= tesi - 6 and any(-4 <= y - tesi <= 3 for y in anni):
        return Indizio(tipo="anni", a=str(tesi), b=f"{anni[0]}-{anni[-1]}")
    return None


def _citato(a: Profilo, b: Profilo) -> Indizio | None:
    """Un lavoro che riporta il titolo dell'altro come proprio: vale solo dentro una tesi."""
    for tesi, altro in ((a, b), (b, a)):
        if tesi.tipo != "tesi":
            continue
        for x in tesi.lavori.values():
            testo = f" {normalizza(x.testo)} "
            for y in altro.lavori.values():
                titolo = normalizza(y.titolo)
                if len(titolo.split()) >= 5 and f" {titolo} " in testo:
                    return Indizio(tipo="lavoro_citato", a=x.titolo, b=y.titolo)
    return None


@dataclass(frozen=True)
class Confronto:
    esito: Literal["certa", "probabile", "separati"]
    indizi: list[Indizio]
    segnalata: bool = False
    nota: str = ""


def confronta(a: Profilo, b: Profilo, tema_escluso: str = "") -> Confronto:
    """`a` è la tesi, se ce n'è una."""
    if not compatibili(a.nome, b.nome):
        return Confronto("separati", [])
    if any(b.firme.get(i, n) != n for i, n in a.firme.items()):
        return Confronto("separati", [])  # due firme dello stesso lavoro sono due persone
    if comuni := sorted(a.orcid & b.orcid):
        return Confronto("certa", [Indizio(tipo="orcid", a=comuni[0], b=comuni[0])])
    if a.orcid and b.orcid:
        return Confronto("separati", [], True, "orcid_diversi")
    indizi = [i for i in (_enti_vicini(a, b), _coautori(a, b)) if i]
    if citato := _citato(a, b):
        # Il titolo e un nome compatibile non bastano: potrebbe essere la tesi di un collega.
        # Serve che la tesi lo dica proprio ("papers", "based on") o un indizio forte.
        come_proprio = any(_PROPRI.search(x.testo) for p in (a, b) if p.tipo == "tesi"
                           for x in p.lavori.values())
        if (indizi or come_proprio) and per_esteso(a.nome, b.nome):
            return Confronto("certa", [citato])
        indizi.append(citato)
    if temi := sorted((a.temi & b.temi) - {tema_escluso}):
        indizi.append(Indizio(tipo="tema", a=temi[0], b=temi[0]))
    if anni := _anni(a, b):
        indizi.append(anni)
    tipi = {i.tipo for i in indizi}
    if len(indizi) < 2:
        return Confronto("separati", indizi)
    if not tipi & FORTI:
        return Confronto("separati", indizi, True, "solo_tema_e_anni")
    # Più prudenti del minimo: con le sole iniziali, o tra due profili di paper dello stesso
    # ente, gli omonimi sono frequenti. Serve anche una persona in comune.
    if "coautori_o_relatore" not in tipi and (
        a.tipo == b.tipo == "paper" or (not citato and not per_esteso(a.nome, b.nome))
    ):
        return Confronto("separati", indizi, True, "omonimia_possibile")
    return Confronto("probabile", indizi)


def _fondi(gruppo: list[Profilo]) -> Profilo:
    capo = max(gruppo, key=lambda p: (len(p.lavori), p.id))
    unito = Profilo(capo.id, da_mostrare([p.nome for p in gruppo]), capo.tipo)
    for p in gruppo:
        unito.lavori |= p.lavori
        unito.firme |= p.firme
        unito.dubbi = sorted({*unito.dubbi, *p.dubbi} - set(unito.lavori))
    return unito


def _enti_nel_tempo(p: Profilo) -> list[PeriodoEnte]:
    periodi: dict[str, PeriodoEnte] = {}
    for x in sorted(p.lavori.values(), key=lambda x: x.data):
        for e in p.firma(x).enti:
            chiave = e.id or normalizza(e.nome)
            if chiave in periodi:
                periodi[chiave].al = x.data
            else:
                periodi[chiave] = PeriodoEnte(
                    id=e.id, nome=e.nome, paese=e.paese, dal=x.data, al=x.data
                )
    return sorted(periodi.values(), key=lambda e: e.al, reverse=True)


def unisci(
    ricerca_id: str, lavori: list[Lavoro], forzati: Iterable[str] = ()
) -> tuple[list[Persona], list[Unione]]:
    """Dai lavori alle persone. Nel dubbio non si unisce, e il dubbio si segnala."""
    escluso = tema_comune_a_tutti(lavori)
    profili = profili_da(lavori, forzati)
    paper = [p for p in profili if p.tipo == "paper"]
    tesi = [p for p in profili if p.tipo == "tesi"]
    per_cognome: dict[str, list[Profilo]] = defaultdict(list)
    for p in paper:
        per_cognome[scomponi(p.nome).cognome].append(p)

    # 1. Profili di paper spezzati. Tutte le coppie del gruppo devono essere d'accordo.
    gruppi: list[list[Profilo]] = []
    esiti: list[tuple[Profilo, Profilo, Confronto]] = []
    for omonimi in per_cognome.values():
        confronti = {
            frozenset((a.id, b.id)): confronta(a, b, escluso) for a, b in combinations(omonimi, 2)
        }
        locali: list[list[Profilo]] = []
        for p in sorted(omonimi, key=lambda p: (-len(p.lavori), p.id)):
            casa = next(
                (
                    g
                    for g in locali
                    if all(confronti[frozenset((p.id, q.id))].esito != "separati" for q in g)
                ),
                None,
            )
            if casa is None:
                locali.append([p])
            else:
                casa.append(p)
        for a, b in combinations(omonimi, 2):
            c = confronti[frozenset((a.id, b.id))]
            insieme = any(a in g and b in g for g in locali)
            if insieme or c.segnalata or c.esito != "separati":
                esiti.append((a, b, c if insieme else Confronto("separati", c.indizi, True,
                                                               c.nota or "gruppo_discorde")))
        gruppi.extend(locali)

    uniti = [(_fondi(g), g) for g in gruppi]
    uniti_per_cognome: dict[str, list[int]] = defaultdict(list)
    for n, (u, _) in enumerate(uniti):
        uniti_per_cognome[scomponi(u.nome).cognome].append(n)

    # 2. Ogni tesi con al massimo una persona.
    aggiunte: dict[int, list[tuple[Profilo, Confronto]]] = defaultdict(list)
    sole: list[tuple[Profilo, list[tuple[Profilo, Confronto]]]] = []
    confronti_tesi = [
        (t, [(n, confronta(t, uniti[n][0], escluso))
             for n in uniti_per_cognome[scomponi(t.nome).cognome]])
        for t in tesi
    ]
    # Prima le certe: una probabile non deve occupare il posto di chi ha una prova migliore.
    confronti_tesi.sort(key=lambda x: all(c.esito != "certa" for _, c in x[1]))
    for t, prove in confronti_tesi:
        certe = [x for x in prove if x[1].esito == "certa"]
        probabili = [x for x in prove if x[1].esito == "probabile"]
        scelta = certe[0] if len(certe) == 1 else None
        if not certe and len(probabili) == 1:
            scelta = probabili[0]
        if scelta and any(
            t.orcid and altra.orcid and not t.orcid & altra.orcid
            for altra, _ in aggiunte[scelta[0]]
        ):
            n, c = scelta
            sole.append((t, [(uniti[n][0], Confronto("separati", c.indizi, True,
                                                     "orcid_diversi"))]))
            continue
        if scelta:
            aggiunte[scelta[0]].append((t, scelta[1]))
            continue
        dubbi = certe + probabili
        note = [
            (uniti[n][0], Confronto("separati", c.indizi, True, "piu_candidati"))
            for n, c in dubbi
        ] + [(uniti[n][0], c) for n, c in prove if c.segnalata]
        sole.append((t, note))

    persone: list[Persona] = []
    unioni: list[Unione] = []

    def registra(pid: str, a: Profilo, b: Profilo, c: Confronto) -> None:
        unioni.append(
            Unione(
                ricerca_id=ricerca_id,
                id=id_stabile("uni", pid, a.id, b.id),
                persona_id=pid,
                profilo_a=a.id,
                profilo_b=b.id,
                esito=c.esito,
                indizi=c.indizi,
                segnalata=c.segnalata,
                nota=c.nota,
            )
        )

    def crea(unito: Profilo, profili_: list[str]) -> str:
        pid = id_stabile("per", ricerca_id, sorted(profili_))
        orcid = sorted(unito.orcid)
        persone.append(
            Persona(
                ricerca_id=ricerca_id,
                id=pid,
                nome=unito.nome,
                profili=sorted(profili_),
                firme=dict(sorted(unito.firme.items())),
                lavori_dubbi=unito.dubbi,
                orcid=orcid[0] if orcid else "",
                enti=_enti_nel_tempo(unito),
                ultimo_lavoro=max(x.data for x in unito.lavori.values()),
            )
        )
        return pid

    di_chi: dict[str, str] = {}
    for n, (u, gruppo) in enumerate(uniti):
        nuove = [t for t, _ in aggiunte[n]]
        completo = _fondi([u, *nuove]) if nuove else u
        pid = crea(completo, [*(p.id for p in gruppo), *(t.id for t in nuove)])
        for p in gruppo:
            di_chi[p.id] = pid
        for t, c in aggiunte[n]:
            registra(pid, t, u, c)
    for a, b, c in esiti:
        registra(di_chi[a.id], a, b, c)
        if c.esito == "separati":
            registra(di_chi[b.id], b, a, c)
    for t, note in sole:
        pid = crea(t, [t.id])
        for altro, c in note:
            registra(pid, t, altro, c)
            registra(di_chi[altro.id], altro, t, c)  # il dubbio si vede da entrambe le parti
    return persone, unioni
