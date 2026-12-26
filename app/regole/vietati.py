"""Età, salute, origine, famiglia, opinioni: mai chieste, mai dedotte (R4, R27).

Espressioni in italiano e inglese. Devono riconoscere la richiesta su una persona senza
scambiarla per un tema tecnico: "structural health monitoring", "model family", "aging of alloys".
"""

import re
from typing import Literal

Tema = Literal["eta", "salute", "origine", "famiglia", "opinioni"]

_GRADI = r"(?!\s*(?:°|k\b|c\b|%|bar|pa|hz|ms|mm|m\b|kw|mw|db|people|persone|employees))"
_ESPRESSIONI: dict[Tema, list[str]] = {
    "eta": [
        r"\b(?:et[àa]|age)\s+(?:massima|minima|compresa|inferiore|superiore|limit|range|between|"
        r"under|over|below|above|max\w*|min\w*)",
        r"\b(?:maximum|minimum|max|min|massim[ao]|minim[ao])\.?\s+(?:age|et[àa])\b",
        r"\b(?:under|below|over|younger than|older than|sotto i|sopra i|meno di|non oltre i|"
        r"entro i|max|massimo)\s+\d{2}\s*(?:years?\s+(?:old|of age)|anni(?:\s+di\s+et[àa])?"
        r"(?!\s+(?:di\s+)?(?:esperienza|experience)))",
        rf"\b(?:under|over)[\s-]\d{{2}}\b{_GRADI}(?!\s*(?:years?|anni))",
        r"\b\d{2}\s*(?:years?\s+old|years?\s+of\s+age|anni\s+di\s+et[àa])\b",
        r"\b(?:candidat\w+|person\w*|ricercator\w+|ingegner\w+|engineer|researcher)\s+"
        r"(?:giovan\w+|young)\b",
        r"\b(?:giovan[ei]|young)\s+(?:candidat\w*|person\w*|ricercator\w+|ingegner\w+|"
        r"engineer|researcher|professional|and\s+\w+|laureat\w+|talent\w*|graduate)",
        r"\b(?:born|nat[oaie])\s+(?:in|after|before|on|nel|dopo|prima|il)\b[^.]{0,20}\d{4}",
        r"\b(?:date of birth|data di nascita|year of birth|anno di nascita|birth ?date)\b",
        r"\b(?:digital native|nativ[oi] digital[ei])\b",
    ],
    "salute": [
        r"\b(?:sana? e robusta|buona salute|ottima salute|good health|excellent health|"
        r"physically fit|in salute|stato di salute|health (?:status|condition)|medical history)\b",
        r"\b(?:no|without|senza|nessuna?)\s+(?:\w+\s+)?(?:disabilit\w+|disabilities|malatti\w+|"
        r"patologi\w+|illness\w*|medical conditions?|handicap)\b",
        r"\b(?:disabled|disabile|disabili|pregnan\w+|incinta|gravidanza)\b",
    ],
    "origine": [
        r"\b(?:nazionalit[àa]|cittadinanza|nationality|citizenship|ethnicit\w+|etnia|"
        r"origine etnica|ethnic origin|country of origin|paese d'origine)\b",
        r"\b(?:us|u\.s\.|uk|eu|italian|french|german|american|british)\s+citizens?\b",
        r"\bcittadin[oaie]\s+(?:italian|frances|tedesc|europe|american|ue\b)",
        r"\b(?:native speaker|mother tongue|madrelingua)\b",
        r"\b(?:di|of)\s+(?:razza|race)\b",
        r"\b(?:european|african|asian|american)s?\s+only\b",
        r"\bsolo\s+(?:italiani|europei|cittadini)\b",
    ],
    "famiglia": [
        r"\b(?:stato civile|marital status|civil status)\b",
        r"\b(?:sposat[oaie]|celibe|nubile|married|unmarried|divorced|divorziat\w+)\b",
        r"\b(?:senza|con|no|without|with)\s+(?:figli|children|kids|famiglia a carico|"
        r"family (?:commitments|obligations|ties)|legami familiari|impegni familiari|carichi di "
        r"famiglia)\b",
        r"\b(?:maternit[àa]|maternity|childless|single (?:person|candidate|status))\b",
    ],
    "opinioni": [
        r"\b(?:religion\w*|religios\w+|religious|cristian[oaie]|christian (?:faith|values)|"
        r"cattolic\w+|catholic|musulman\w+|muslim|jewish|ebre[oai]|atheist)\b",
        r"\b(?:opinion[ei] politic\w+|orientamento politico|political (?:views?|opinions?|"
        r"affiliation|orientation)|union member\w*|iscrizion\w+ al sindacato|sindacalizzat\w+)\b",
        r"\b(?:orientamento sessuale|sexual orientation)\b",
    ],
}
_COMPILATE = {
    tema: re.compile("|".join(voci), re.IGNORECASE) for tema, voci in _ESPRESSIONI.items()
}


def temi_vietati(testo: str) -> list[Tema]:
    return [tema for tema, regola in _COMPILATE.items() if regola.search(testo)]
